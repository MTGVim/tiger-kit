#!/usr/bin/env python3
"""단일 위임 대응표의 로컬 회귀 검사. 네트워크 및 실제 위임을 사용하지 않는다."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).with_name("route_mode.py")
DEFAULTS = SCRIPT.parent.parent / "references" / "route-defaults.json"


class RouteModeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.path = self.root / "routes.json"
        self.env = {**os.environ, "ROUTE_MODE_CONFIG": str(self.path)}

    def run_cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(SCRIPT), *args],
                                capture_output=True, text=True, env=self.env)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def test_default_status_is_read_only_and_has_one_mapping(self):
        result = self.run_cli()
        self.assertIn("bundled defaults", result.stdout)
        self.assertIn("provider: openai", result.stdout)
        self.assertIn("| 티어 |", result.stdout)
        self.assertNotIn("active:", result.stdout)
        self.assertFalse(self.path.exists())

    def test_removed_derive_and_mode_commands(self):
        for command in ("derive", "use", "add", "list", "update"):
            result = self.run_cli(command, ok=False)
            self.assertNotEqual(result.returncode, 0, command)
        self.assertFalse(self.path.exists())

    def legacy(self):
        defaults = json.loads(DEFAULTS.read_text(encoding="utf-8"))
        standard = copy.deepcopy(defaults["providers"])
        economy = copy.deepcopy(standard)
        economy["openai"]["standard"] = {"model": "gpt-6-luna", "effort": "max"}
        legacy = {
            "version": 1, "active": "economy",
            "tiers": defaults["tiers"], "efforts": defaults["efforts"],
            "modes": {
                "standard": {"providers": standard},
                "economy": {
                    "providers": economy,
                    "overrides": {"openai.standard": economy["openai"]["standard"]},
                },
                "custom": {"extends": "economy", "providers": {
                    "anthropic": {"top": {"model": "sonnet", "effort": "high"}}
                }},
            },
        }
        source = self.root / "modes.json"
        source.write_text(json.dumps(legacy), encoding="utf-8")
        return source, legacy

    def test_legacy_preview_does_not_touch_any_file(self):
        source, original = self.legacy()
        before = source.read_bytes()
        status = self.run_cli("status")
        self.assertIn("migration required", status.stdout)
        self.assertIn("economy", status.stdout)
        self.assertIn("gpt-6-luna / max", status.stdout)
        self.assertEqual(source.read_bytes(), before)
        self.assertFalse(self.path.exists())
        blocked = self.run_cli("apply", "--set", "openai.top=gpt-6.2-sol:medium", ok=False)
        self.assertNotEqual(blocked.returncode, 0)
        self.assertFalse(self.path.exists())

    def test_migrate_requires_inactive_mode_ack_and_preserves_override(self):
        source, original = self.legacy()
        preview = self.run_cli("migrate")
        self.assertIn("selected legacy mode: economy", preview.stdout)
        denied = self.run_cli("migrate", "--save", ok=False)
        self.assertNotEqual(denied.returncode, 0)
        self.assertFalse(self.path.exists())
        self.run_cli("migrate", "--save", "--accept-inactive-modes")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["version"], 2)
        self.assertNotIn("modes", data)
        self.assertNotIn("active", data)
        self.assertEqual(data["providers"]["openai"]["standard"]["model"], "gpt-6-luna")
        self.assertEqual(data["overrides"]["openai.standard"]["effort"], "max")
        self.assertEqual(json.loads(source.read_text(encoding="utf-8")), original)
        self.assertTrue(list((self.root / "backups").glob("legacy-modes-*.json")))
        self.assertIn("OK", self.run_cli("validate").stdout)

    def test_apply_updates_single_cell_and_unset_restores_bundle(self):
        self.run_cli("apply", "--set", "openai.standard=gpt-6.2-sol:low")
        self.run_cli("apply", "--set", "anthropic.top=sonnet:high")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(len(data["overrides"]), 2)
        self.assertEqual(data["providers"]["openai"]["standard"]["effort"], "low")
        self.run_cli("apply", "--unset", "openai.standard")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertNotIn("openai.standard", data["overrides"])
        self.assertEqual(data["providers"]["openai"]["standard"]["model"], "gpt-6.1-terra")
        self.assertIn("anthropic.top", data["overrides"])

    def test_unknown_alias_is_not_silently_replaced(self):
        denied = self.run_cli("apply", "--set", "openai.standard=sol:high", ok=False)
        self.assertNotEqual(denied.returncode, 0)
        self.assertFalse(self.path.exists())
        self.run_cli("apply", "--set", "openai.standard=gpt-6.2-sol:medium")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["providers"]["openai"]["standard"]["model"], "gpt-6.2-sol")

    def test_migrate_cannot_overwrite_existing_v2(self):
        self.run_cli("apply", "--set", "anthropic.top=sonnet:high")
        self.legacy()
        before = self.path.read_bytes()
        denied = self.run_cli("migrate", "--save", "--accept-inactive-modes", ok=False)
        self.assertNotEqual(denied.returncode, 0)
        self.assertEqual(before, self.path.read_bytes())


    def setup_codex_profile(self):
        from route_mode import rule_block

        codex = self.root / ".codex"
        agents = codex / "agents"
        codex.mkdir(mode=0o700)
        agents.mkdir(mode=0o700)
        (codex / "AGENTS.md").write_text(rule_block(), encoding="utf-8")
        target = agents / "tier-standard.toml"
        original = (
            b'name = "tier-standard"\r\n'
            b'description = "standard"\r\n'
            b'developer_instructions = "keep me"\r\n'
            b"model = 'gpt-6-luna' # keep this comment\r\n"
            b'model_reasoning_effort = "max"\r\n'
            b'[other]\r\nkey = 7\r\n'
        )
        target.write_bytes(original)
        target.chmod(0o640)
        self.run_cli("apply", "--set", "openai.standard=gpt-6.2-sol:low")
        self.env.update(HOME=str(self.root), CODEX_HOME=str(codex),
                        PATH=str(self.root) + os.pathsep + self.env["PATH"])
        top = json.loads(DEFAULTS.read_text(encoding="utf-8"))["providers"]["openai"]["top"]
        self.env.update(TEST_TOP_MODEL=top["model"], TEST_TOP_EFFORT=top["effort"])
        fake = self.root / "codex"
        fake.write_text(f"#!{sys.executable}\n" + """
import json
import os
import sys
for line in sys.stdin:
    request = json.loads(line)
    if "id" not in request:
        continue
    result = {}
    if request["method"] == "model/list":
        params = request["params"]
        assert params["includeHidden"]
        if "cursor" not in params:
            result = {"data": [{"model": "gpt-6.2-sol",
                       "supportedReasoningEfforts": [{"reasoningEffort": "low"}]}],
                      "nextCursor": "next"}
        elif os.getenv("TEST_PARTIAL_CATALOG"):
            print(json.dumps({"id": request["id"], "error": {"message": "private"}}), flush=True)
            continue
        else:
            result = {"data": [{"model": os.environ["TEST_TOP_MODEL"],
                       "supportedReasoningEfforts": [{"reasoningEffort": os.environ["TEST_TOP_EFFORT"]}]}],
                      "nextCursor": None}
    print(json.dumps({"id": request["id"], "result": result}), flush=True)
""", encoding="utf-8")
        fake.chmod(0o700)
        return target, original

    def test_codex_sync_preserves_profiles_and_requires_complete_catalog(self):
        target, original = self.setup_codex_profile()
        agents = target.parent
        top = agents / "tier-top.toml"
        self.assertIn("would update", self.run_cli("codex-profiles").stdout)
        self.assertIn("tier-top: would create", self.run_cli("codex-profiles", "--create-missing", ok=False).stdout)
        self.assertFalse(top.exists())
        self.assertEqual(target.read_bytes(), original)
        backups = self.root / "backups"
        before = list(backups.glob("*/*"))
        self.env["TEST_PARTIAL_CATALOG"] = "1"
        blocked = self.run_cli("codex-profiles", "--apply", ok=False)
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("unverified", blocked.stdout)
        self.assertNotIn("private", blocked.stdout + blocked.stderr)
        self.assertEqual(target.read_bytes(), original)
        self.assertEqual(list(backups.glob("*/*")), before)
        del self.env["TEST_PARTIAL_CATALOG"]

        other = agents / "tier-light.toml"
        other.write_bytes(original.replace(b"tier-standard", b"custom"))
        sync = subprocess.run(
            [sys.executable, "-B", "-c",
             "import sync; print(sync.codex_profiles(False)); print(sync.codex_profiles(True))"],
            cwd=SCRIPT.parents[3] / "scripts", env=self.env, capture_output=True, text=True,
        )
        self.assertEqual(sync.returncode, 0, sync.stderr)
        self.assertIn("skip: Codex is outside", sync.stdout)
        self.assertIn("tier-standard: updated", sync.stdout)
        self.assertIn("tier-top: created", sync.stdout)
        self.assertEqual(top.stat().st_mode & 0o777, 0o600)
        self.assertIn("user profile", sync.stdout)
        self.assertEqual(other.read_bytes(), original.replace(b"tier-standard", b"custom"))
        self.assertEqual(target.read_bytes(), original.replace(
            b"'gpt-6-luna'", b'"gpt-6.2-sol"').replace(b'"max"', b'"low"'))
        self.assertEqual(target.stat().st_mode & 0o777, 0o640)
        saved, = backups.glob("*/tier-standard.toml")
        self.assertEqual(saved.read_bytes(), original)
        self.assertEqual(saved.stat().st_mode & 0o777, 0o600)
        before = target.stat()
        self.assertIn("unchanged", self.run_cli("codex-profiles", "--apply").stdout)
        self.assertEqual(target.stat().st_ino, before.st_ino)
        self.assertEqual(list(backups.glob("*/tier-standard.toml")), [saved])
        top.unlink()
        top.symlink_to(other)
        self.assertNotEqual(self.run_cli("codex-profiles", "--apply", ok=False).returncode, 0)

    def assert_protected_profile(self, target, original):
        before = target.stat()
        for args in ((), ("--apply",)):
            with self.subTest(args=args):
                result = self.run_cli("codex-profiles", *args, ok=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("tier-standard: failed profile validation or write", result.stdout)
                self.assertEqual(target.read_bytes(), original)
                after = target.stat()
                self.assertEqual((after.st_ino, after.st_mode), (before.st_ino, before.st_mode))
                self.assertFalse((self.root / "backups").exists())
        sync = subprocess.run(
            [sys.executable, "-B", "-c", "import sync; sync.codex_profiles(True)"],
            cwd=SCRIPT.parents[3] / "scripts", env=self.env, capture_output=True, text=True,
        )
        self.assertNotEqual(sync.returncode, 0)
        self.assertIn("RuntimeError:", sync.stderr)
        self.assertIn("tier-standard: failed profile validation or write", sync.stderr)

    @unittest.skipUnless(sys.platform == "darwin", "macOS extended ACL")
    def test_codex_sync_preserves_extended_acl(self):
        target, original = self.setup_codex_profile()
        subprocess.run(["/bin/chmod", "+a", "everyone deny write", target], check=True)
        command = ["/bin/ls", "-lde", target]
        before = subprocess.check_output(command)
        self.assertIn(b"deny write", before)
        self.assert_protected_profile(target, original)
        self.assertEqual(subprocess.check_output(command), before)

    def test_codex_sync_preserves_owner_read_only_file(self):
        target, original = self.setup_codex_profile()
        target.chmod(0o400)
        self.assert_protected_profile(target, original)

    @unittest.skipUnless(sys.platform == "darwin", "macOS extended ACL")
    def test_codex_sync_rechecks_acl_before_replace(self):
        from route_mode import atomic_write

        target, original = self.setup_codex_profile()
        expected = target.stat()
        with patch("route_mode.os.fsync", side_effect=lambda _: subprocess.run(
            ["/bin/chmod", "+a", "everyone deny write", target], check=True,
        )):
            with self.assertRaisesRegex(ValueError, "ACL"):
                atomic_write(target, b"replacement", expected=expected)
        self.assertEqual(target.read_bytes(), original)
        self.assertEqual(target.stat().st_ino, expected.st_ino)
        self.assertFalse(list(target.parent.glob(".route-mode-*")))

    @unittest.skipUnless(sys.platform == "darwin", "macOS extended attributes")
    def test_codex_sync_preserves_finder_comment(self):
        target, original = self.setup_codex_profile()
        attribute = "com.apple.metadata:kMDItemFinderComment"
        subprocess.run(["/usr/bin/xattr", "-wx", attribute, "010002ff", target], check=True)
        before = target.stat()
        self.assertIn("tier-standard: updated", self.run_cli("codex-profiles", "--apply").stdout)
        self.assertNotEqual(target.read_bytes(), original)
        self.assertNotEqual(target.stat().st_ino, before.st_ino)
        self.assertEqual(target.stat().st_mode, before.st_mode)
        self.assertEqual(subprocess.check_output(["/usr/bin/xattr", "-px", attribute, target]).split(),
                         [b"01", b"00", b"02", b"FF"])

    @unittest.skipUnless(sys.platform == "darwin", "macOS extended attributes")
    def test_codex_sync_refuses_silently_omitted_xattr(self):
        import ctypes
        from route_mode import atomic_write

        target, original = self.setup_codex_profile()
        attribute = "com.apple.metadata:kMDItemFinderComment"
        subprocess.run(["/usr/bin/xattr", "-w", attribute, "keep", target], check=True)
        expected = target.stat()
        libc = ctypes.CDLL(None, use_errno=True)
        with patch("ctypes.CDLL", return_value=libc), patch.object(libc, "fcopyfile") as copy:
            copy.return_value = 0
            with self.assertRaisesRegex(ValueError, "확장 속성을 보존"):
                atomic_write(target, b"replacement", expected=expected)
            copy.assert_called_once()
        self.assertEqual(target.stat().st_ino, expected.st_ino)
        self.assertEqual(target.read_bytes(), original)
        self.assertEqual(subprocess.check_output(["/usr/bin/xattr", "-p", attribute, target]).strip(),
                         b"keep")
        self.assertFalse(list(target.parent.glob(".route-mode-*")))

if __name__ == "__main__":
    unittest.main()
