from contextlib import nullcontext, redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
import json
import os
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "retro_state.py"


class RetroStateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def invoke(self, command, *args, cwd=None, check=True):
        return subprocess.run(
            [sys.executable, "-I", "-B", str(SCRIPT), command, "--cwd", str(cwd or self.root), *args],
            check=check, capture_output=True, text=True, env={**os.environ, "TZ": "UTC"},
        )

    def test_prepare_uses_kst_in_run_name_and_template_on_git_and_non_git(self):
        for is_git in (False, True):
            with self.subTest(is_git=is_git):
                project = self.root / str(is_git)
                project.mkdir()
                cwd = project
                if is_git:
                    subprocess.run(["git", "init", "-q", str(project)], check=True)
                    cwd = project / "nested"
                    cwd.mkdir()
                response = json.loads(self.invoke("prepare", "--session", "abcdef12", "--upstream", cwd=cwd).stdout)
                run = Path(response["run"])
                self.assertEqual(run.parent, project / ".tigerkit" / "retro")
                self.assertTrue((run / "upstream").is_dir())
                self.assertFalse((run / "user-local.md").exists())
                template = Path(response["template"]).read_text()
                self.assertTrue(template.startswith("# 회고 · <주제> · 세션 abcdef12\n"))
                stamp = re.match(r"^(\d{4}-\d{2}-\d{2})-(\d{2})(\d{2})(\d{2})-", run.name)
                day, hour, minute, seconds = stamp.groups()
                kst = timezone(timedelta(hours=9))
                created = datetime.strptime(run.name[:17], "%Y-%m-%d-%H%M%S").replace(tzinfo=kst)
                self.assertLess(abs(datetime.now(kst) - created), timedelta(minutes=2))
                self.assertIn(f"- 작성: {day} {hour}:{minute}:{seconds} (KST)", template)
                self.assertIn(f"- 갱신: {day} {hour}:{minute}:{seconds} (KST)", template)
                self.assertEqual(re.findall(r"^## (.+)$", template, re.M),
                                 ["세션이 수렴한 결과", "변경 기록", "소유권", "결함과 해결방안"])
                self.assertIn("| 호출 스킬 | 소유 저장소 | 확인 근거·미확인 |", template)

    def source_run(self, name, repository, rows):
        run = self.root / "sources" / name
        upstream = run / "upstream"
        upstream.mkdir(parents=True, exist_ok=True)
        report = upstream / f"{repository}.md"
        report.write_text("# 원본\n\n| # | 대상 | 이슈 | 해결방안 |\n| --- | --- | --- | --- |\n" + rows,
                          encoding="utf-8")
        return run, report

    def test_merge_only_selected_upstream_groups_and_keeps_original_rows(self):
        first, first_file = self.source_run("2026-12-10-131715-dda138cd", "TigerKit",
                                            "| 4 | 대상 | 문제 \\| 재현 | 조치 A |\n")
        second, second_file = self.source_run("2026-12-10-133849-f784d73c", "TigerKit",
                                              "| 8 | 대상 | 문제 \\| 재현 | 조치 B |\n")
        _, third_file = self.source_run(second.name, "OtherRepo", "| 6 | 별도 | 이슈 | 조치 C |\n")
        _, unrelated = self.source_run("2026-12-10-140118-2790d33b", "TigerKit",
                                       "| 1 | 읽지않음 | 공개 전제 없음 | - |\n")
        (first / "user-local.md").write_text("LOCAL-ONLY", encoding="utf-8")
        originals = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in
                     (first_file, second_file, third_file, unrelated, first / "user-local.md")}
        source_directories = (first, first_file.parent, second, second_file.parent)
        prior_directories = {path: path.stat().st_mtime_ns for path in source_directories}
        result = json.loads(self.invoke("merge", "--session", "merge123", "--runs", str(first), str(second)).stdout)
        run = Path(result["run"])
        self.assertNotIn(run, (first, second))
        output = run / "upstream"
        self.assertEqual({file.name for file in output.iterdir()}, {"TigerKit.md", "OtherRepo.md"})
        merged = (output / "TigerKit.md").read_text()
        self.assertIn("| 2 | 대상 | 문제 \\| 재현 | 조치 A | `dda138cd:#4` | #3 |", merged)
        self.assertIn("| 3 | 대상 | 문제 \\| 재현 | 조치 B | `f784d73c:#8` | #2 |", merged)
        other = (output / "OtherRepo.md").read_text()
        self.assertIn("| 1 | 별도 | 이슈 | 조치 C | `f784d73c:#6` | - |", other)
        self.assertIn("2026-12-10 13:17:15", merged)
        self.assertIn("2026-12-10 13:38:49", merged)
        self.assertNotIn("LOCAL-ONLY", merged)
        self.assertNotIn("읽지않음", merged)
        for path, data in originals.items():
            self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), data)
        for path, mtime in prior_directories.items():
            self.assertEqual(path.stat().st_mtime_ns, mtime)

    def test_merge_names_the_sources_whose_patch_stays_behind(self):
        first, report = self.source_run("2026-12-10-131715-dda138cd", "TigerKit", "| 1 | 대상 | 문제 | 조치 |\n")
        report.write_text(report.read_text(encoding="utf-8") + "\n## 패치\n\n`````diff\n+PATCHBODY\n`````\n",
                          encoding="utf-8")
        second, _ = self.source_run("2026-12-10-133849-f784d73c", "TigerKit", "| 1 | 다른 대상 | 문제 | 조치 |\n")
        result = json.loads(self.invoke("merge", "--session", "merge123", "--runs", str(first), str(second)).stdout)
        merged = Path(result["files"][0]).read_text(encoding="utf-8")
        self.assertRegex(merged, r"`dda138cd` .*\| 원본 파일에 있음 \|\n.*`f784d73c` .*\| - \|")
        self.assertNotIn("PATCHBODY", merged)

    def test_merge_accepts_findings_rows_without_a_trailing_pipe(self):
        run, _ = self.source_run("2026-12-10-131715-dda138cd", "TigerKit",
                                 "| 7 | 첫 대상 | 문제 | 조치 A |\n"
                                 "| 8 | 둘째 대상 | 문제 | 조치 B\n"
                                 "| 9 | 셋째 대상 | 문제 | 조치 C |\n")
        result = json.loads(self.invoke("merge", "--session", "merge123", "--runs", str(run)).stdout)
        merged = Path(result["files"][0]).read_text(encoding="utf-8")
        for number, target, letter in ((7, "첫", "A"), (8, "둘째", "B"), (9, "셋째", "C")):
            self.assertIn(f"| {number - 6} | {target} 대상 | 문제 | 조치 {letter} | `dda138cd:#{number}` |", merged)

    def test_merge_ignores_tables_inside_a_longer_fenced_example(self):
        run, report = self.source_run("2026-12-10-131715-dda138cd", "TigerKit",
                                      "| 8 | 실제 대상 | 실제 문제 | 실제 조치 |\n")
        content = ("````markdown\n```text\n"
                   "| # | 대상 | 이슈 | 해결방안 |\n| --- | --- | --- | --- |\n"
                   "| 7 | 예시 대상 | 예시 문제 | 예시 조치 |\n"
                   "```\n````\n\n")
        report.write_text(content + report.read_text(encoding="utf-8"), encoding="utf-8")
        result = json.loads(self.invoke("merge", "--session", "merge123", "--runs", str(run)).stdout)
        merged = Path(result["files"][0]).read_text(encoding="utf-8")
        self.assertNotIn("예시 대상", merged)
        self.assertIn("| 1 | 실제 대상 | 실제 문제 | 실제 조치 | `dda138cd:#8` |", merged)

    def test_merge_rejects_symlink_reports_before_creating_output(self):
        run, report = self.source_run("2026-12-10-131715-dda138cd", "TigerKit",
                                      "| 1 | 대상 | 문제 | 조치 |\n")
        original = self.root / "elsewhere.md"
        report.rename(original)
        report.symlink_to(original)
        result = self.invoke("merge", "--session", "merge123", "--runs", str(run), check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unsafe file", result.stderr)
        self.assertFalse((self.root / ".tigerkit" / "retro").exists())

    def test_merge_rejects_source_changes_even_after_a_writer_releases_its_lock(self):
        base = self.root
        for mutation in ("earlier file", "later file", "unlocked file", "new file", "symlink directory"):
            with self.subTest(mutation=mutation):
                self.root = base / mutation
                first, first_report = self.source_run("2026-12-10-131715-dda138cd", "TigerKit",
                                                      "| 1 | 원본 A | 문제 | 조치 |\n")
                second, second_report = self.source_run("2026-12-10-131716-f784d73c", "TigerKit",
                                                        "| 2 | 원본 B | 문제 | 조치 |\n")
                with patch.object(sys, "path", sys.path.copy()):
                    loaded = runpy.run_path(str(SCRIPT))
                read_sources = loaded["upstream_reports"].__globals__
                read_report = read_sources["report_contents"]

                def read_then_write(path, *args):
                    result = read_report(path, *args)
                    if path != first_report:
                        return result
                    target = first_report if mutation == "earlier file" else second_report
                    run = target.parent.parent
                    writer = loaded["exclusive"](run / loaded["WRITER_LOCK"]) if mutation in (
                        "earlier file", "later file",
                    ) else nullcontext()
                    with writer:
                        if mutation == "new file":
                            target.with_name("NewRepo.md").write_bytes(target.read_bytes())
                        elif mutation == "symlink directory":
                            directory = target.parent
                            moved = run / "renamed-upstream"
                            directory.rename(moved)
                            directory.symlink_to(moved, target_is_directory=True)
                        else:
                            original = target.stat()
                            target.write_text(target.read_text(encoding="utf-8").replace("원본", "신규"), encoding="utf-8")
                            os.utime(target, ns=(original.st_atime_ns, original.st_mtime_ns))
                    return result

                args = [str(SCRIPT), "merge", "--cwd", str(self.root), "--session", "merge123",
                        "--runs", str(first), str(second)]
                stderr = StringIO()
                with (patch.dict(read_sources, {"report_contents": read_then_write}),
                      patch.object(sys, "argv", args), redirect_stderr(stderr)):
                    with self.assertRaises(SystemExit) as caught:
                        loaded["main"]()
                self.assertEqual(caught.exception.code, 1)
                self.assertIn("Source retrospective changed during collection", stderr.getvalue())
                self.assertFalse((self.root / ".tigerkit" / "retro").exists())

    def test_merge_rejects_a_symlink_upstream_directory(self):
        run, report = self.source_run("2026-12-10-131715-dda138cd", "TigerKit",
                                      "| 1 | 대상 | 문제 | 조치 |\n")
        original = self.root / "original"
        report.parent.rename(original)
        report.parent.symlink_to(original, target_is_directory=True)
        result = self.invoke("merge", "--session", "merge123", "--runs", str(run), check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unsafe directory", result.stderr)
        self.assertFalse((self.root / ".tigerkit" / "retro").exists())

    def test_prepare_without_session_creates_only_root(self):
        response = json.loads(self.invoke("prepare").stdout)
        root = self.root / ".tigerkit" / "retro"
        self.assertEqual(response, {"root": str(root), "removed": []})
        self.assertEqual(list(root.iterdir()), [])

    def test_legacy_cleanup_preview_keeps_files_and_ignores_current_runs(self):
        base = self.root / ".tigerkit" / "retro"
        legacy = base / "project"
        legacy.mkdir(parents=True, mode=0o700)
        base.chmod(0o700)
        old = legacy / "2000-01-01-000000-abcd1234"
        old.mkdir(mode=0o700)
        report = old / "user-local.md"
        report.write_text("preserve preview data", encoding="utf-8")
        report.chmod(0o600)
        os.utime(report, (1, 1))
        os.utime(old, (1, 1))
        current = legacy / "2000-01-01-000000-wxyz6789"
        current.mkdir(mode=0o700)
        output = StringIO()
        with patch.object(Path, "home", return_value=self.root), \
             patch.object(sys, "argv", [str(SCRIPT), "cleanup-plan"]), \
             patch.object(sys, "path", sys.path.copy()), redirect_stdout(output):
            runpy.run_path(str(SCRIPT), run_name="__main__")
        self.assertEqual(json.loads(output.getvalue()), {"candidates": [str(old)]})
        self.assertEqual(report.read_text(encoding="utf-8"), "preserve preview data")
        self.assertTrue(current.is_dir())


if __name__ == "__main__":
    unittest.main()
