#!/usr/bin/env python3
from __future__ import annotations

import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


PACKAGE = Path(__file__).resolve().parents[1]
SCRIPT = PACKAGE / "scripts" / "install_user_guidance.py"
BODY = (PACKAGE / "references/TK.md").read_text(encoding="utf-8").rstrip("\n")
BEGIN = "<!-- TIGERKIT_USER_GUIDANCE_BEGIN -->"
END = "<!-- TIGERKIT_USER_GUIDANCE_END -->"
PROFILE_VARS = ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "HERMES_HOME", "HERMES_DATA_DIR_SUFFIX")
sys.path.insert(0, str(SCRIPT.parent))
import install_user_guidance as installer
import sync


def run_installer(home: Path, *args: str, check=True, **overrides) -> subprocess.CompletedProcess[str]:
    env = {key: value for key, value in os.environ.items() if key not in PROFILE_VARS}
    env.update(HOME=str(home), **overrides)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=PACKAGE,
        env=env,
        check=check,
        capture_output=True,
        text=True,
    )


class UserGuidanceInstallTests(unittest.TestCase):
    def test_scoped_sync_only_applies_guidance_to_requested_host(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp).resolve()
            profile = state / ".claude"
            profile.mkdir()
            with (
                patch.object(sync, "STATE", state),
                patch.object(sync, "HOME", state),
                patch.dict(os.environ, {name: "" for name in PROFILE_VARS}),
                patch.object(sync, "bootstrap_sync", return_value="a" * 40),
                patch.object(sync, "global_lock_path", return_value=state / ".skill-lock.json"),
                patch.object(sync, "read_global_lock", return_value={"skills": {}}),
                patch.object(sync, "tigerkit_plan", return_value=({}, {}, {})) as plan,
                patch.object(sync, "guidance", return_value="updated") as guidance,
                patch.object(sync, "pending_dependencies", return_value=([], [])) as dependencies,
                patch.object(sync.shutil, "which", return_value=None),
                patch.object(sys, "argv", ["sync.py", "--agent", "codex"]),
            ):
                self.assertEqual(sync.main(), 0)
            self.assertEqual(plan.call_args.args[-1], {"codex": sync.HOSTS["codex"]})
            self.assertEqual(dependencies.call_args.args[1], {"codex": sync.HOSTS["codex"]})
            guidance.assert_called_once_with("codex")
            history = [json.loads(line) for line in (state / "sync-history.jsonl").read_text().splitlines()]
            excluded = next(row for row in history if row["stage"] == "user-guidance:claude-code")
            self.assertEqual(excluded["status"], "skipped")
            self.assertIn("--apply --agent claude-code", excluded["detail"])
            self.assertEqual(list(profile.iterdir()), [])

    def test_modified_manifest_helper_is_rejected_before_execution(self) -> None:
        import skill_dependencies

        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp).resolve()
            helper, marker = package / "skill_manifest.py", package / "unexpected"
            helper.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
            with patch.object(skill_dependencies, "MANIFEST_HELPER", helper):
                with self.assertRaisesRegex(ValueError, "differs from this tk-sync release"):
                    skill_dependencies.load_manifest_helper()
            self.assertFalse(marker.exists())

    def test_only_matching_npm_cli_is_offered_an_update(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            package = root / "@openartifactsai/cli"
            cli = package / "scripts/open-artifacts.mjs"
            cli.parent.mkdir(parents=True)
            cli.touch()
            package.joinpath("package.json").write_text(json.dumps({
                "name": "@openartifactsai/cli", "version": "0.25.2",
            }))
            launcher = root / "open-artifacts"
            launcher.symlink_to(cli)

            def query(argv, **kwargs):
                value = str(root) if argv[1:3] == ["root", "-g"] else json.dumps(latest)
                return subprocess.CompletedProcess(argv, 0, stdout=value)

            with (
                patch.object(sync.shutil, "which", return_value="/abs/npm"),
                patch.object(sync.subprocess, "run", side_effect=query) as command,
            ):
                for latest in ("0.26.2", ["0.26.2"]):
                    with self.subTest(latest=latest):
                        command.reset_mock()
                        candidate, reason = sync.open_artifacts_cli_update(str(launcher), "0.25.2")
                        self.assertEqual((candidate["current"], candidate["latest"], reason),
                                         ("0.25.2", "0.26.2", ""))
                        self.assertEqual(candidate["npm_root"], str(root))
                        self.assertEqual([call.args[0][1] for call in command.call_args_list], ["root", "view"])
                for latest in ([], ["0.26.1", "0.26.2"], ["0.26.2-beta.1"]):
                    with self.subTest(latest=latest):
                        with self.assertRaisesRegex(ValueError, "최신 안정판 버전 하나"):
                            sync.open_artifacts_cli_update(str(launcher), "0.25.2")
                command.reset_mock()
                candidate, reason = sync.open_artifacts_cli_update(str(root / "other-cli"), "0.25.2")
                self.assertIsNone(candidate)
                self.assertIn("실행 파일과 달라", reason)
                command.assert_called_once()

    def test_npm_lookup_timeout_identifies_the_command(self) -> None:
        with (
            patch.object(sync.shutil, "which", return_value="/abs/npm"),
            patch.object(sync.subprocess, "run", side_effect=subprocess.TimeoutExpired(["npm", "root"], 8)),
        ):
            with self.assertRaisesRegex(ValueError, "npm root 명령이 8초"):
                sync.open_artifacts_cli_update("/abs/open-artifacts", "0.25.2")

    def test_daemon_version_difference_reports_state_without_restart_advice(self) -> None:
        daemon = {"running": True, "version": "0.25.3", "sessions": [], "adapters": [{}]}
        runtime = {"selected": {"version": "0.25.3"}}
        results = [subprocess.CompletedProcess([], 0, stdout=json.dumps(row)) for row in (daemon, runtime)]
        with patch.object(sync.subprocess, "run", side_effect=results) as command:
            detail = sync.open_artifacts_daemon_check("/abs/open-artifacts", "0.25.2")
        self.assertIn("데몬 0.25.3 실행 중, CLI 0.25.2, 다음 시작 0.25.3", detail)
        self.assertIn("등록 세션 0개, 연결 어댑터 1개", detail)
        self.assertEqual([call.args[0][1:3] for call in command.call_args_list],
                         [["daemon", "status"], ["runtime", "status"]])

    def test_global_inventory_resolves_commit_hash_for_root_skill(self) -> None:
        from skill_dependencies import git_tree_hash

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            name, source, commit = "root-skill", "example/root-skill", "a" * 40
            package = root / name
            package.mkdir()
            (package / "SKILL.md").write_text("verified root skill")
            tree = git_tree_hash(package)
            entry = {"source": source, "sourceType": "github", "skillPath": "SKILL.md",
                     "commit": commit, "skillFolderHash": commit}
            row = {"name": name, "scope": "global", "path": str(package), "agents": ["Codex"]}
            self.addCleanup(sync.github_commit_tree.cache_clear)
            with (
                patch.object(sync, "HOSTS", {"codex": root}),
                patch.object(sync, "run", return_value=json.dumps([row])),
                patch("urllib.request.urlopen", return_value=io.BytesIO(json.dumps(
                    {"sha": commit, "tree": {"sha": tree}}).encode())) as remote,
            ):
                self.assertEqual(sync.installed_global_skills({name: entry}), ({name: {"codex"}}, {name}, []))
                self.assertEqual(remote.call_args.args[0], f"https://api.github.com/repos/{source}/git/commits/{commit}")
                (package / "SKILL.md").write_text("modified root skill")
                installed, _, unresolved = sync.installed_global_skills({name: entry})
                self.assertFalse(installed)
                self.assertIn("GitHub 트리 해시", unresolved[0]["reason"])
                remote.assert_called_once()

                sync.github_commit_tree.cache_clear()
                remote.side_effect = OSError("offline")
                installed, _, unresolved = sync.installed_global_skills({name: entry})
                self.assertFalse(installed)
                self.assertIn("루트 트리를 확인할 수 없어요", unresolved[0]["reason"])

    def test_scoped_plan_preserves_proof_for_independent_old_copy(self) -> None:
        from skill_dependencies import git_tree_hash

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            codex = root / "codex"
            claude = root / "claude"
            staged = root / "source"
            name = "tk-writing"
            for path, contents in ((codex, "old"), (claude, "old"), (staged, "new")):
                (path / name).mkdir(parents=True)
                (path / name / "SKILL.md").write_text(contents)
            entry = {"sourceType": "github", "source": sync.REPO,
                     "skillFolderHash": git_tree_hash(codex / name)}
            with patch.object(sync, "HOSTS", {"codex": codex, "claude-code": claude}):
                for lock_entry in (entry, {**entry, "skillFolderHash": "b" * 40, "commit": "b" * 40}):
                    with (
                        self.subTest(commit="commit" in lock_entry),
                        patch("sync.github_commit_tree", return_value=entry["skillFolderHash"]) as remote,
                    ):
                        with self.assertRaisesRegex(ValueError, "independent copy relies on the current global lock"):
                            sync.tigerkit_plan({name: []}, {name: lock_entry}, staged, False, {"codex": codex})
                        _, changes, _ = sync.tigerkit_plan({name: []}, {name: lock_entry}, staged, False)
                        self.assertIn(name, changes["codex"])
                        self.assertIn(name, changes["claude-code"])
                        self.assertEqual(remote.called, "commit" in lock_entry)

    def test_sync_verifies_known_shared_packages_and_rejects_foreign_aliases(self) -> None:
        from skill_dependencies import check_installed, git_tree_hash

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            codex, claude, staged, foreign = (root / name for name in ("codex", "claude", "staged", "foreign"))
            name, consumer = "tk-writing", "tk-rewrite"
            graph = {name: [], consumer: [name]}
            for collection, package in ((codex, name), (staged, name), (claude, consumer),
                                        (staged, consumer), (foreign, name)):
                target = collection / package
                target.mkdir(parents=True)
                (target / "SKILL.md").write_text(f"---\nname: {package}\ndescription: example\n---\n")
                (target / "dependencies.json").write_text(json.dumps({"version": 1, "requires": graph[package]}))
            alias = claude / name
            alias.symlink_to(Path("..") / "codex" / name)
            entries = {package: {"sourceType": "github", "source": sync.REPO}
                       for package in graph}
            hosts = {"claude-code": claude, "codex": codex}
            with patch.object(sync, "HOSTS", hosts):
                selections, changes, _ = sync.tigerkit_plan(graph, entries, staged, False)
                self.assertEqual(selections["claude-code"], [consumer, name])
                self.assertFalse(changes["claude-code"])
                self.assertEqual(check_installed(claude, [consumer], package_root=lambda item:
                    sync.shared_skill_root(claude, item) or claude)["closure"], [consumer, name])

                (codex / name / "SKILL.md").write_text("old")
                entries[name]["skillFolderHash"] = git_tree_hash(codex / name)
                _, changes, _ = sync.tigerkit_plan(graph, entries, staged, False)
                self.assertIn(name, changes["codex"])
                self.assertNotIn(name, changes["claude-code"])
                with self.assertRaisesRegex(ValueError, "requires sync of its owning host"):
                    sync.tigerkit_plan(graph, entries, staged, False, {"claude-code": claude})

                alias.unlink()
                (foreign / "subdir").mkdir()
                (codex / "jump").symlink_to(foreign / "subdir")
                alias.symlink_to(Path("..") / "codex/jump/.." / name)
                self.assertEqual(alias.resolve(), foreign / name)
                with self.assertRaisesRegex(ValueError, "symlink boundary"):
                    sync.tigerkit_plan(graph, entries, staged, False)

                alias.unlink()
                alias.symlink_to(foreign / name)
                with self.assertRaisesRegex(ValueError, "symlink boundary"):
                    sync.tigerkit_plan(graph, entries, staged, False)

    def test_sync_replaces_previous_package_with_generated_python_cache(self) -> None:
        from skill_dependencies import fingerprint

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            installed, source = root / "skills/tk-example", root / "source/tk-example"
            for package, content in ((installed, "old"), (source, "new")):
                package.mkdir(parents=True)
                (package / "helper.py").write_text(content)
            before = fingerprint(installed)
            cache = installed / "__pycache__"
            cache.mkdir()
            (cache / "helper.cpython-312.pyc").write_bytes(b"generated")
            sync.replace_tigerkit_copy(source, installed, before, fingerprint(source))
            self.assertEqual((installed / "helper.py").read_text(), "new")
            self.assertFalse(list(root.glob(".tigerkit-sync-*")))

    def test_sync_extension_reports_skip_and_preserves_failures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            script = root / "example"
            script.write_text("#!/bin/sh\nprintf 'skip: tool unavailable\\n'\n")
            script.chmod(0o755)
            with patch.object(sync, "HOME", root):
                self.assertEqual(sync.run_sync_extension(script), "skip: sync.d step reported no work")
                script.write_text("#!/bin/sh\nexit 7\n")
                with self.assertRaises(subprocess.CalledProcessError) as result:
                    sync.run_sync_extension(script)
                self.assertEqual(result.exception.returncode, 7)

    def test_all_skips_unconfigured_hosts(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            checked = run_installer(home, "--check", "--agent", "all")
            self.assertIn("skipped (claude-code not configured):", checked.stdout)
            self.assertIn("skipped (codex not configured):", checked.stdout)
            self.assertIn("skipped (hermes-agent not configured):", checked.stdout)
            self.assertNotIn("would create:", checked.stdout)
            self.assertNotIn("would update:", checked.stdout)

            applied = run_installer(home, "--apply", "--agent", "all")
            self.assertIn("skipped (claude-code not configured):", applied.stdout)
            self.assertIn("skipped (codex not configured):", applied.stdout)
            self.assertFalse((home / ".claude").exists())
            self.assertFalse((home / ".codex").exists())

    def test_existing_codex_directory_creates_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            (home / ".codex").mkdir()

            checked = run_installer(home, "--check", "--agent", "codex")
            self.assertIn("would create:", checked.stdout)
            target = home / ".codex" / "AGENTS.md"
            self.assertFalse(target.exists())

            applied = run_installer(home, "--apply", "--agent", "codex")
            self.assertIn("created:", applied.stdout)
            self.assertTrue(target.is_file())
            self.assertEqual(target.read_text(encoding="utf-8"), f"{BEGIN}\n{BODY}\n{END}\n")

    def test_claude_migrates_inline_to_relative_import_and_backs_up_once(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            profile = home / "alternate claude"
            profile.mkdir()
            target = profile / "CLAUDE.md"
            before = b"User rules\r\n\r\n@RTK.md\r\n\r\n"
            after = b"\r\n<!-- TIGERKIT_ROUTE_MODE_BEGIN -->\r\nCustom route\r\n<!-- TIGERKIT_ROUTE_MODE_END -->"
            original = (before + b"<!-- MTGVIM_SHARED_AGENT_BASE_START -->\r\nOld rules\r\n"
                        b"<!-- MTGVIM_SHARED_AGENT_BASE_END -->" + after)
            target.write_bytes(original)
            payload = profile / "TK.md"
            env = {"CLAUDE_CONFIG_DIR": str(profile)}
            run_installer(home, "--check", "--agent", "claude-code", **env)
            self.assertEqual(list(profile.iterdir()), [target])
            run_installer(home, "--apply", "--agent", "claude-code", **env)
            self.assertEqual(target.read_bytes(), before + f"{BEGIN}\r\n@TK.md\r\n{END}".encode() + after)
            self.assertIn(BODY, payload.read_text(encoding="utf-8"))
            backup, = profile.glob("CLAUDE.md.bak-*")
            self.assertEqual(backup.read_bytes(), original)
            stats = [p.stat().st_mtime_ns for p in (target, payload, backup)]
            run_installer(home, "--apply", "--agent", "claude-code", **env)
            self.assertEqual([p.stat().st_mtime_ns for p in (target, payload, backup)], stats)
            self.assertEqual(len(list(profile.glob("*.bak-*"))), 1)
            self.assertFalse((home / ".claude").exists())

    def test_codex_preserves_active_override_and_inactive_base(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            profile = home / "codex-profile"
            profile.mkdir()
            base = profile / "AGENTS.md"
            base.write_text("Base rules\n", encoding="utf-8")
            override = profile / "AGENTS.override.md"
            custom = "Profile rules\n\n<!-- rtk:begin -->\nRTK rules\n<!-- rtk:end -->\n\n\n"
            override.write_text(custom, encoding="utf-8")
            env = {"CODEX_HOME": str(profile)}
            run_installer(home, "--apply", "--agent", "codex", **env)
            self.assertEqual(base.read_text(encoding="utf-8"), "Base rules\n")
            self.assertEqual(override.read_text(encoding="utf-8"), custom + f"{BEGIN}\n{BODY}\n{END}\n")
            backup, = profile.glob("AGENTS.override.md.bak-*")
            self.assertEqual(backup.read_text(encoding="utf-8"), custom)
            self.assertFalse((home / ".codex").exists())

    def test_codex_empty_override_keeps_fallback_active(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            profile = home / ".codex"
            profile.mkdir()
            override = profile / "AGENTS.override.md"
            override.write_bytes(b" \n\t\n")
            run_installer(home, "--apply", "--agent", "codex")
            self.assertEqual(override.read_bytes(), b" \n\t\n")
            self.assertTrue((profile / "AGENTS.md").is_file())

    def test_legacy_marker_cleanup_preserves_route_without_opt_in(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            profile = home / ".codex"
            profile.mkdir()
            target = profile / "AGENTS.md"
            route = "<!-- route-mode:begin -->\nCustom route\n<!-- route-mode:end -->\n"
            original = ("User rules\n<!-- MTGVIM_FLUENT_KOREAN_START -->\nOld Korean rules\n"
                        "<!-- MTGVIM_FLUENT_KOREAN_END -->\n" + route)
            target.write_text(original, encoding="utf-8")
            result = run_installer(home, "--apply", "--agent", "codex")
            self.assertIn("route-mode marker migration available", result.stdout)
            self.assertIn(route, target.read_text(encoding="utf-8"))
            self.assertNotIn("Old Korean rules", target.read_text(encoding="utf-8"))
            backup, = profile.glob("AGENTS.md.bak-*")
            self.assertEqual(backup.read_text(encoding="utf-8"), original)
            run_installer(home, "--apply", "--agent", "codex", "--migrate-route-mode")
            self.assertIn("<!-- TIGERKIT_ROUTE_MODE_BEGIN -->\nCustom route\n<!-- TIGERKIT_ROUTE_MODE_END -->",
                          target.read_text(encoding="utf-8"))

    def test_claude_refreshes_only_changed_payload_and_preserves_user_mentions(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            profile = home / ".claude"
            profile.mkdir()
            target = profile / "CLAUDE.md"
            target.write_text(f"Keep the literal `@TK.md`.\n\n{BEGIN}\n@TK.md\n{END}\n", encoding="utf-8")
            before = target.stat().st_mtime_ns
            payload = profile / "TK.md"
            previous = f"{BEGIN}\nEarlier rules\n{END}\n"
            payload.write_text(previous, encoding="utf-8")
            run_installer(home, "--apply", "--agent", "claude-code")
            self.assertEqual(payload.read_text(encoding="utf-8"), f"{BEGIN}\n{BODY}\n{END}\n")
            self.assertEqual(target.stat().st_mtime_ns, before)
            backup, = profile.glob("TK.md.bak-*")
            self.assertEqual(backup.read_text(encoding="utf-8"), previous)
            self.assertEqual(list(profile.glob("CLAUDE.md.bak-*")), [])

    def test_hermes_leaves_identity_and_legacy_guidance_in_all_profiles(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            default = home / ".hermes"
            profile = default / "profiles" / "work"
            profile.mkdir(parents=True)
            active = default / "active_profile"
            active.write_text("work\n", encoding="utf-8")
            identity = f"Hermes identity\n{BEGIN}\nLegacy rules\n{END}\n".encode()
            for directory in (default, profile):
                (directory / "SOUL.md").write_bytes(identity)
            before = sorted(default.rglob("*"))
            for env in ({}, {"HERMES_HOME": str(profile)}):
                result = run_installer(home, "--apply", "--agent", "hermes-agent", **env)
                self.assertIn("unverified (hermes-agent):", result.stdout)
                self.assertEqual(sorted(default.rglob("*")), before)
                self.assertEqual(active.read_text(encoding="utf-8"), "work\n")
                for directory in (default, profile):
                    self.assertEqual((directory / "SOUL.md").read_bytes(), identity)

    def test_unsafe_claude_payload_or_markers_refuse_all_writes(self) -> None:
        for case in ("unowned", "symlink", "duplicate", "embedded", "fenced", "end fenced", "unmanaged import"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                home = Path(temp).resolve()
                profile = home / ".claude"
                profile.mkdir()
                target = profile / "CLAUDE.md"
                payload = profile / "TK.md"
                original = "User rules\n"
                if case == "unowned":
                    payload.write_text("Personal TK.md", encoding="utf-8")
                elif case == "symlink":
                    payload.symlink_to(home / "missing")
                elif case == "duplicate":
                    original = (f"{BEGIN}\n{END}\n") * 2
                elif case == "embedded":
                    original = f"example: {BEGIN}\n{END}\n"
                elif case == "fenced":
                    original = f"```md\n{BEGIN}\nsample\n{END}\n```\n"
                elif case == "end fenced":
                    original = f"{BEGIN}\n```md\nsample\n{END}\n```\n"
                else:
                    original = "User rules\n\n@TK.md\n"
                target.write_text(original, encoding="utf-8")
                before = sorted(profile.iterdir())
                result = run_installer(home, "--apply", "--agent", "claude-code", check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(target.read_text(encoding="utf-8"), original)
                self.assertEqual(sorted(profile.iterdir()), before)

    def test_unsafe_profile_override_does_not_fall_back_or_follow_links(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            (home / ".codex").mkdir()
            (home / "link").symlink_to(home / ".codex", target_is_directory=True)
            for override in ("relative", str(home / "missing"), str(home / "link"), str(home / "link/child")):
                with self.subTest(override=override):
                    result = run_installer(home, "--apply", "--agent", "codex", check=False, CODEX_HOME=override)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(list((home / ".codex").iterdir()), [])

    def test_codex_does_not_follow_dangling_override_or_hard_link(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            profile = home / ".codex"
            profile.mkdir()
            override = profile / "AGENTS.override.md"
            override.symlink_to(home / "missing")
            result = run_installer(home, "--apply", "--agent", "codex", check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((profile / "AGENTS.md").exists())
            override.unlink()
            user_file = home / "my-notes.md"
            user_file.write_text("User notes", encoding="utf-8")
            os.link(user_file, override)
            result = run_installer(home, "--apply", "--agent", "codex", check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(user_file.read_text(encoding="utf-8"), "User notes")

    def test_claude_retry_after_reference_replace_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            profile = home / ".claude"
            profile.mkdir()
            target = profile / "CLAUDE.md"
            original = b"User instructions\n"
            target.write_bytes(original)
            target.chmod(0o640)
            payload = profile / "TK.md"
            with patch.dict(os.environ, {"HOME": str(home), "CLAUDE_CONFIG_DIR": str(profile)}, clear=True), \
                    patch.object(sys, "argv", [str(SCRIPT), "--apply", "--agent", "claude-code"]), \
                    patch.object(Path, "replace", side_effect=OSError("simulated replacement failure")):
                with self.assertRaisesRegex(OSError, "simulated replacement failure"):
                    installer.main()
            self.assertEqual(target.read_bytes(), original)
            self.assertIn(BODY, payload.read_text(encoding="utf-8"))
            backup, = profile.glob("CLAUDE.md.bak-*")
            self.assertEqual(backup.read_bytes(), original)
            self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
            self.assertEqual(list(profile.glob(".user-guidance-*")), [])
            previous_payload = payload.stat().st_mtime_ns
            run_installer(home, "--apply", "--agent", "claude-code")
            self.assertEqual(payload.stat().st_mtime_ns, previous_payload)
            self.assertEqual(target.stat().st_mode & 0o777, 0o640)
            self.assertEqual(target.read_bytes(), original + f"\n{BEGIN}\n@TK.md\n{END}\n".encode())

    def test_sync_guidance_reports_check_success_unsafe_target_and_hermes_gap(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            profile = home / ".codex"
            profile.mkdir()
            target = profile / "AGENTS.md"
            with patch.object(sync, "HOME", home), patch.dict(os.environ, {"HOME": str(home)}, clear=True):
                self.assertIn("would create:", sync.guidance("codex", apply=False))
                self.assertFalse(target.exists())
                self.assertIn("created:", sync.guidance("codex"))
                self.assertIn("unchanged:", sync.guidance("codex"))
                self.assertTrue(sync.guidance("hermes-agent").startswith("skip:"))
                (home / ".hermes").mkdir()
                self.assertTrue(sync.guidance("hermes-agent").startswith("warning: unverified"))
                target.write_text(BEGIN, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "unbalanced"):
                    sync.guidance("codex")
                self.assertEqual(target.read_text(encoding="utf-8"), BEGIN)


if __name__ == "__main__":
    unittest.main()
