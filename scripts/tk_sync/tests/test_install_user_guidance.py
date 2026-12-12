#!/usr/bin/env python3
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


PACKAGE = Path(__file__).resolve().parents[3] / "skills/tk-update/scripts"
SCRIPT = PACKAGE / "install_user_guidance.py"
BODY = (PACKAGE / "TK.md").read_text(encoding="utf-8").rstrip("\n")
BEGIN = "<!-- TIGERKIT_USER_GUIDANCE_BEGIN -->"
END = "<!-- TIGERKIT_USER_GUIDANCE_END -->"
PROFILE_VARS = ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "HERMES_HOME", "HERMES_DATA_DIR_SUFFIX")
sys.path.insert(0, str(SCRIPT.parent))
import install_user_guidance as installer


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
    def test_marker_scope_uses_markdown_lines_and_ignores_fences_in_html_comments(self):
        original = "<!--\n~~~\n-->\n"
        updated = installer.updated_text(original, BODY)
        self.assertTrue(updated.startswith(original))
        self.assertIsNotNone(installer.managed_spans(updated)["user-guidance"])
        for false_close in ("~~~\u00a0", "code\v~~~"):
            text = f"~~~\n{false_close}\n{BEGIN}\nexample\n{END}\n~~~\n"
            with self.subTest(false_close=false_close):
                with self.assertRaisesRegex(ValueError, "inside fenced code"):
                    installer.managed_spans(text)

    def test_update_refuses_markers_inside_raw_html(self):
        for start, end in (("<pre>", "</pre>"), ("<div>", "</div>"),
                           ("<![CDATA[", "]]>"), ("<?example", "?>")):
            example = f"{start}\n{BEGIN}\nLiteral example\n{END}\n{end}\n"
            with self.subTest(start=start), self.assertRaisesRegex(ValueError, "inside an HTML"):
                installer.updated_text(example, BODY)
        with self.assertRaisesRegex(ValueError, "inside an HTML"):
            installer.updated_text("<pre>\nexample\n", BODY)
        for prelude in ("- item\n\n  ~~~\n  example\n", "<div>\n~~~\n</div>\n\n",
                        "- item\n\n  ~~~\n  example\noutside\n  ", "<script>\n\n~~~\n</script>\n\n"):
            text = f"{prelude}~~~\n{BEGIN}\nexample\n{END}\n~~~\n"
            with self.subTest(prelude=prelude):
                with self.assertRaisesRegex(ValueError, "inside fenced code"):
                    installer.managed_spans(text)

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

    def test_managed_update_preserves_separate_legacy_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            directory = home / ".codex"
            directory.mkdir()
            target = directory / "AGENTS.md"
            legacy = f"{installer.LEGACY_START}\nSeparate custom content\n{installer.LEGACY_END}\n"
            target.write_text(f"{legacy}\n{BEGIN}\nStale guidance\n{END}\n", encoding="utf-8")
            run_installer(home, "--apply")
            self.assertEqual(target.read_text(encoding="utf-8"), f"{legacy}\n{BEGIN}\n{BODY}\n{END}\n")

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

    def test_hermes_updates_only_selected_profile_and_preserves_identity(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            default = home / ".hermes"
            profile = default / "profiles" / "work"
            profile.mkdir(parents=True)
            active = default / "active_profile"
            active.write_text("Work\n", encoding="utf-8")
            identity = f"Hermes identity\n{BEGIN}\nLegacy rules\n{END}\n".encode()
            for directory in (default, profile):
                (directory / "SOUL.md").write_bytes(identity)
            run_installer(home, "--apply", "--agent", "hermes-agent")
            self.assertEqual((default / "SOUL.md").read_bytes(), identity)
            self.assertEqual((profile / "SOUL.md").read_text(), f"Hermes identity\n{BEGIN}\n{BODY}\n{END}\n")
            backup, = profile.glob("SOUL.md.bak-*")
            self.assertEqual(backup.read_bytes(), identity)
            self.assertEqual(active.read_text(), "Work\n")
            other = default / "profiles" / "other"
            other.mkdir()
            run_installer(home, "--apply", "--agent", "hermes-agent", HERMES_HOME=str(other))
            self.assertFalse((other / "SOUL.md").exists())
            (other / "SOUL.md").write_text("Other identity\n")
            run_installer(home, "--apply", "--agent", "hermes-agent", HERMES_HOME=str(other))
            self.assertTrue((other / "SOUL.md").read_text().startswith("Other identity\n"))
            self.assertIn(BEGIN, (other / "SOUL.md").read_text())
            self.assertEqual((default / "SOUL.md").read_bytes(), identity)
            active.write_text("Default\n")
            run_installer(home, "--apply", "--agent", "hermes-agent")
            self.assertEqual((default / "SOUL.md").read_text(), f"Hermes identity\n{BEGIN}\n{BODY}\n{END}\n")

    def test_hermes_does_not_seed_legacy_scaffold_or_revive_deleted_profiles(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            root = home / ".hermes"
            profile = root / "profiles" / "work"
            profile.mkdir(parents=True)
            target = profile / "SOUL.md"
            original = b"# Hermes Agent Persona\n\n<!-- stock scaffold -->\n"
            target.write_bytes(original)
            result = run_installer(home, "--apply", "--agent", "hermes-agent", HERMES_HOME=str(profile))
            self.assertIn("identity not initialized", result.stdout)
            self.assertEqual(target.read_bytes(), original)
            marker = profile.parent / ".deleted" / "work"
            marker.parent.mkdir()
            marker.touch()
            target.write_text("Archived identity\n")
            result = run_installer(home, "--apply", "--agent", "hermes-agent", HERMES_HOME=str(profile))
            self.assertIn("deleted Hermes profile", result.stdout)
            self.assertEqual(target.read_text(), "Archived identity\n")

    def test_hermes_leaves_old_identity_text_outside_current_block(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            profile = home / ".hermes"
            profile.mkdir()
            target = profile / "SOUL.md"
            original = f"{installer.LEGACY_START}\nMy Hermes identity\n{installer.LEGACY_END}\n"
            target.write_text(original)
            run_installer(home, "--apply", "--agent", "hermes-agent")
            self.assertTrue(target.read_text().startswith(original))
            self.assertIn(BEGIN, target.read_text())

    def test_old_launcher_can_refresh_existing_registration_but_cannot_create_one(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            profile = home / ".codex"
            profile.mkdir()
            target = profile / "AGENTS.md"
            result = run_installer(home, "--apply", "--managed-only")
            self.assertIn("TigerKit guidance not registered", result.stdout)
            self.assertFalse(target.exists())
            target.write_text(f"{BEGIN}\nOld guidance\n{END}\n")
            run_installer(home, "--apply", "--managed-only")
            self.assertEqual(target.read_text(), f"{BEGIN}\n{BODY}\n{END}\n")

    def test_hermes_skips_distribution_owned_profile(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            profile = home / ".hermes"
            profile.mkdir()
            (profile / "distribution.yaml").write_text("distribution_owned: [SOUL.md]\n")
            soul = profile / "SOUL.md"
            soul.write_bytes(b"Distribution identity\n")
            result = run_installer(home, "--apply", "--agent", "hermes-agent")
            self.assertIn("distribution", result.stdout)
            self.assertEqual(soul.read_bytes(), b"Distribution identity\n")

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


if __name__ == "__main__":
    unittest.main()
