#!/usr/bin/env python3
"""단일 위임 대응표의 로컬 회귀 검사. 네트워크 및 실제 위임을 사용하지 않는다."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).with_name("route_mode.py")
def saved_mapping():
    return {
        "version": 2,
        "tiers": {"light": "탐색", "standard": "구현", "top": "설계"},
        "efforts": {provider: ["low", "medium", "high", "max"] for provider in ("anthropic", "openai")},
        "providers": {
            "anthropic": {"top": {"model": "test-anthropic", "effort": "medium"}},
            "openai": {"standard": {"model": "test-openai", "effort": "low"}},
        },
        "overrides": {},
    }


class RouteModeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.path = self.root / "routes.json"
        self.env = {**os.environ, "ROUTE_MODE_CONFIG": str(self.path), "HOME": str(self.root),
                    "CLAUDE_CONFIG_DIR": "", "CODEX_HOME": ""}
        subprocess.run(["git", "-c", "init.templateDir=", "init", "-q"], cwd=self.root,
                       env={**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull},
                       check=True)

    def run_cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(SCRIPT), *args],
                                capture_output=True, text=True, env=self.env, cwd=self.root)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def test_unconfigured_status_is_read_only(self):
        result = self.run_cli()
        self.assertIn("not configured", result.stdout)
        self.assertIn("provider: openai", result.stdout)
        self.assertIn("| 티어 |", result.stdout)
        self.assertNotIn("active:", result.stdout)
        self.assertFalse(self.path.exists())
        self.assertEqual(json.loads(self.run_cli("effective").stdout)["providers"], {})
        self.assertIn("skip: no configured Codex tiers", self.run_cli("codex-profiles", "--apply", "--create-missing").stdout)
        self.assertFalse(self.path.exists())

    def test_status_compares_profile_files_without_changing_them(self):
        mapping = saved_mapping()
        mapping["providers"]["anthropic"].update(
            {tier: {"model": f"claude-{tier}", "effort": "low"} for tier in ("light", "standard")})
        mapping["providers"]["openai"].update(
            {tier: {"model": f"gpt-{tier}", "effort": "high"} for tier in ("light", "top")})
        self.path.write_text(json.dumps(mapping))
        claude, codex = self.root / ".claude/agents", self.root / ".codex/agents"
        claude.mkdir(parents=True)
        codex.mkdir(parents=True)
        (claude / "tier-light.md").write_text('---\nname: tier-light\nmodel: "claude-light" # 메모\neffort: low\n---\nmodel: body\n')
        (claude / "tier-standard.md").write_text("---\nmodel: claude-old\n---\neffort: low\n")
        (claude / "tier-visual.md").write_text("---\nmodel: claude-visual\neffort: max\n---\n")
        (codex / "tier-light.toml").write_text('model = "gpt-light"\nmodel_reasoning_effort = "high"\nsecret = "hidden"\n')
        (codex / "tier-standard.toml").write_text("model = [\n")
        (codex / "tier-top.toml").symlink_to(codex / "tier-light.toml")
        before = {path: path.read_bytes() for path in self.root.rglob("tier-*")}
        output = self.run_cli("status").stdout
        self.assertIn(f"profile files ({claude}): light 일치; standard 다름(프로필 claude-old / 미지정, 대응표 claude-standard / low); "
                      "top 파일 없음; visual 다름(프로필 claude-visual / max, 대응표 미설정)\n", output)
        self.assertIn(f"profile files ({codex}): light 일치; standard 확인 못함(TOMLDecodeError); "
                      "top 확인 못함(심볼릭 링크 경로는 사용할 수 없습니다)\n", output)
        self.assertNotIn("hidden", output)
        self.assertEqual(before, {path: path.read_bytes() for path in self.root.rglob("tier-*")})
        for text in ('model: "claude-light', 'model: "claude-light x"', "model: claude-light x", "model: claude-light#v2",
                     "model: claude-light\n  -x", "model: claude-light\n\n  x", 'model: "claude-light"x', "model: claude-light\nmodel: other"):
            (claude / "tier-light.md").write_text(f"---\n{text}\neffort: low\n---\n")
            with self.subTest(text=text):
                self.assertIn("agents): light 확인 못함(", self.run_cli("status", "--provider", "anthropic").stdout)
        (codex / "tier-light.toml").write_text("a = " + "[" * 5000 + "]" * 5000)
        self.assertIn("light 확인 못함(", self.run_cli("status", "--provider", "openai").stdout)
        self.env["CODEX_HOME"] = "~no-such-user-zz/x"
        self.assertIn("profile files: 확인 못함(CODEX_HOME", self.run_cli("status", "--provider", "openai").stdout)
        self.env["CODEX_HOME"] = str(self.root / "other")
        self.assertIn(f"profile files ({self.root}/other/agents): light 파일 없음; standard 파일 없음; top 파일 없음\n",
                      self.run_cli("status", "--provider", "openai").stdout)

    def test_apply_repairs_a_mismatched_override_but_never_saves_one(self):
        mapping = saved_mapping()
        mapping["overrides"]["openai.standard"] = {"model": "test-openai", "effort": "high"}
        self.path.write_text(json.dumps(mapping))
        original = self.path.read_bytes()
        status = self.run_cli("status", ok=False)
        self.assertEqual(status.returncode, 1)
        self.assertIn("openai.standard (providers test-openai / low, overrides test-openai / high)", status.stdout)
        change = ("apply", "--set", "anthropic.top=claude-new:medium")
        refused = self.run_cli(*change, ok=False)
        self.assertEqual(refused.returncode, 1)
        self.assertIn("--set openai.standard=", refused.stderr)
        self.assertEqual(self.path.read_bytes(), original)
        self.run_cli(*change, "--set", "openai.standard=test-openai:high")
        saved = json.loads(self.path.read_text())
        self.assertEqual(saved["providers"]["openai"]["standard"], {"model": "test-openai", "effort": "high"})
        self.assertEqual(saved["providers"]["anthropic"]["top"]["model"], "claude-new")
        self.assertEqual(self.run_cli("validate").stdout.splitlines()[-1], "OK")
        saved["overrides"].update({"openai.visual": {"model": "gone", "effort": "low"}, "old.max": 1})
        self.path.write_text(json.dumps(saved))
        self.assertIn("openai.visual (providers 없음, overrides gone / low)", self.run_cli("status", ok=False).stdout)
        self.assertEqual(self.run_cli("apply", "--unset", "openai.visual", ok=False).returncode, 1)
        self.run_cli("apply", "--unset", "openai.visual", "--unset", "old.max")
        repaired = json.loads(self.path.read_text())
        self.assertEqual(set(repaired["overrides"]), {"anthropic.top", "openai.standard"})
        self.assertEqual(repaired["providers"], saved["providers"])

    def test_status_reads_saved_mapping_and_rejects_hard_link(self):
        mapping = saved_mapping()
        override = {"model": "gpt-6-luna", "effort": "high"}
        mapping["providers"]["openai"]["standard"] = override
        mapping["overrides"]["openai.standard"] = override
        self.path.write_text(json.dumps(mapping), encoding="utf-8")
        original = self.path.read_bytes()

        status = self.run_cli("status")
        self.assertIn("saved single mapping", status.stdout)
        self.assertIn("gpt-6-luna / high", status.stdout)
        self.assertEqual(self.path.read_bytes(), original)

        os.link(self.path, self.root / "linked-routes.json")
        denied = self.run_cli("status", ok=False)
        self.assertEqual(denied.returncode, 1)
        self.assertIn("사용자 소유 일반 파일", denied.stderr)
        self.assertNotIn("saved single mapping", denied.stdout)
        self.assertEqual(self.path.read_bytes(), original)

    def test_removed_derive_and_mode_commands(self):
        for command in ("derive", "use", "add", "list", "update"):
            result = self.run_cli(command, ok=False)
            self.assertNotEqual(result.returncode, 0, command)
        self.assertFalse(self.path.exists())

    def legacy(self):
        defaults = saved_mapping()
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
        self.assertEqual(data["providers"], original["modes"]["economy"]["providers"])
        self.assertEqual(json.loads(self.run_cli("effective").stdout), data)
        self.assertEqual(json.loads(source.read_text(encoding="utf-8")), original)
        self.assertTrue(list((self.root / "backups").glob("legacy-modes-*.json")))
        self.assertIn("OK", self.run_cli("validate").stdout)

    def test_apply_creates_only_saved_cells_and_unset_removes_a_cell(self):
        self.run_cli("apply", "--set", "openai.standard=gpt-6.2-sol:low")
        self.run_cli("apply", "--set", "anthropic.top=sonnet:high")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(len(data["overrides"]), 2)
        self.assertEqual(data["providers"]["openai"]["standard"]["effort"], "low")
        self.run_cli("apply", "--unset", "openai.standard")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertNotIn("openai.standard", data["overrides"])
        self.assertNotIn("openai", data["providers"])
        self.assertIn("anthropic.top", data["overrides"])
        self.assertEqual(json.loads(self.run_cli("effective").stdout), data)

    def test_apply_rejects_unknown_effort_without_saving(self):
        result = self.run_cli("apply", "--set", "openai.standard=gpt-6.2-sol:hgih", ok=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.path.exists())

    def test_apply_preserves_changes_made_since_loading_the_table(self):
        from route_mode import edit, main

        self.path.write_text(json.dumps(saved_mapping()), encoding="utf-8")
        concurrent = saved_mapping()
        concurrent["providers"]["openai"]["top"] = {"model": "other", "effort": "high"}

        def concurrent_edit(*args):
            self.path.write_text(json.dumps(concurrent), encoding="utf-8")
            return edit(*args)

        with patch("route_mode.edit", side_effect=concurrent_edit):
            with self.assertRaisesRegex(ValueError, "조회 이후"):
                main(["--config", str(self.path), "apply", "--set", "openai.standard=new:high"])
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), concurrent)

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

    def test_local_policy_is_read_only_when_absent_and_only_applies_at_delegation(self):
        local = self.root / ".tigerkit" / "route.json"
        status = self.run_cli("status")
        self.assertIn(f"local policy path: {local} (worktree)", status.stdout)
        self.assertIn("requested local policy: inherit (absent)", status.stdout)
        self.assertIn("host support: unverified", status.stdout)
        self.assertFalse(local.exists())
        self.assertEqual(self.run_cli("resolve", "--tier", "standard").stdout.strip(), "standard")
        self.assertEqual(self.run_cli("resolve", "--tier", "standard", "--delegation").stdout.strip(), "standard")
        self.assertFalse(local.exists())

    def test_each_local_policy_and_clear_preserve_user_mapping(self):
        local = self.root / ".tigerkit" / "route.json"
        self.run_cli("apply", "--set", "openai.standard=gpt-6.2-sol:low")
        user_before = self.path.read_bytes()
        expected = {"inherit": "inherit", "light": "light", "standard": "standard", "top": "top", "visual": "visual"}
        for policy, effective in expected.items():
            with self.subTest(policy=policy):
                self.run_cli(policy)
                self.assertEqual(json.loads(local.read_text(encoding="utf-8")),
                                 {"version": 1, "policy": policy})
                status = self.run_cli("status").stdout
                self.assertIn(f"requested local policy: {policy}", status)
                self.assertIn(f"effective local policy: {'session model/effort (unverified)' if policy == 'inherit' else policy}", status)
                self.assertIn("host support: unverified", status)
                self.assertEqual(self.run_cli("resolve", "--tier", "light").stdout.strip(), "light")
                self.assertEqual(self.run_cli("resolve", "--tier", "light", "--delegation").stdout.strip(), effective)
                self.assertEqual(self.path.read_bytes(), user_before)
        self.run_cli("clear")
        self.assertFalse(local.exists())
        self.assertEqual(self.path.read_bytes(), user_before)

    def test_reset_and_clear_touch_disjoint_settings_and_preserve_legacy(self):
        local = self.root / ".tigerkit" / "route.json"
        self.run_cli("apply", "--set", "openai.standard=gpt-6.2-sol:low")
        user_before = self.path.read_bytes()
        legacy, original = self.legacy()
        self.run_cli("top")
        local_before = local.read_bytes()
        self.run_cli("reset")
        self.assertFalse(self.path.exists())
        self.assertEqual(local.read_bytes(), local_before)
        self.assertEqual(json.loads(legacy.read_text(encoding="utf-8")), original)
        backups = list((self.root / "backups").glob("*/*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), user_before)
        self.run_cli("clear")
        self.assertFalse(local.exists())
        self.assertEqual(json.loads(legacy.read_text(encoding="utf-8")), original)

    def test_rule_refuses_guidance_overlap_without_writes(self):
        from route_mode import BEGIN, END, OLD_BEGIN, OLD_END

        path = self.root / "AGENTS.md"
        shared = ("<!-- TIGERKIT_USER_GUIDANCE_BEGIN -->",
                  "<!-- TIGERKIT_USER_GUIDANCE_END -->")
        legacy = ("<!-- MTGVIM_SHARED_AGENT_BASE_START -->",
                  "<!-- MTGVIM_SHARED_AGENT_BASE_END -->")
        fluent = ("<!-- MTGVIM_FLUENT_KOREAN_START -->",
                  "<!-- MTGVIM_FLUENT_KOREAN_END -->")
        for rb, re in [(BEGIN, END), (OLD_BEGIN, OLD_END)]:
            for sb, se in [shared, legacy, fluent]:
                for markers in [(rb, sb, se, re), (sb, rb, re, se), (rb, sb, re, se)]:
                    original = ("\n".join(("personal", *markers, ""))).encode()
                    path.write_bytes(original)
                    for action in ("status", "on", "off", "migrate"):
                        with self.subTest(markers=markers, action=action):
                            result = self.run_cli("rule", action, "--file", str(path), ok=False)
                            self.assertNotEqual(result.returncode, 0)
                            self.assertIn("겹칩니다", result.stderr)
                            self.assertEqual(path.read_bytes(), original)
                            self.assertFalse((self.root / "applied").exists())
                            self.assertFalse((self.root / "backups").exists())

    def test_rule_preserves_adjacent_guidance_when_updated_or_removed(self):
        from route_mode import BEGIN, END, OLD_BEGIN, OLD_END

        path = self.root / "AGENTS.md"
        shared = b"<!-- TIGERKIT_USER_GUIDANCE_BEGIN -->\r\nPersonal\r\n<!-- TIGERKIT_USER_GUIDANCE_END -->\r\n"
        old_rule = f"{OLD_BEGIN}\r\nold rule\r\n{OLD_END}\r\n".encode()
        path.write_bytes(shared + old_rule + b"After\r\n")
        self.run_cli("rule", "migrate", "--file", str(path))
        self.assertEqual(path.read_bytes(), shared + f"{BEGIN}\r\nold rule\r\n{END}\r\n".encode() + b"After\r\n")
        self.run_cli("rule", "on", "--file", str(path))
        self.assertTrue(path.read_bytes().startswith(shared))
        self.run_cli("rule", "off", "--file", str(path))
        self.assertEqual(path.read_bytes(), shared + b"After\r\n")
        original = shared + b"Without final newline"
        path.write_bytes(original)
        self.run_cli("rule", "on", "--file", str(path))
        self.run_cli("rule", "off", "--file", str(path))
        self.assertEqual(path.read_bytes(), original)

    def test_rule_refuses_markers_in_fenced_examples(self):
        from route_mode import OLD_BEGIN, OLD_END

        path = self.root / "AGENTS.md"
        for fence, false_close in (("````", "```"), ("~~~", "~~~\u00a0"), ("~~~", "code\v~~~")):
            original = (f"{fence}markdown\n{false_close}\n{OLD_BEGIN}\nexample\n"
                        f"{OLD_END}\n{fence}\n").encode()
            path.write_bytes(original)
            for action in ("on", "off", "migrate"):
                with self.subTest(fence=fence, action=action):
                    result = self.run_cli("rule", action, "--file", str(path), ok=False)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("코드 블록", result.stderr)
                    self.assertEqual(path.read_bytes(), original)
                    self.assertFalse((self.root / "applied").exists())
                    self.assertFalse((self.root / "backups").exists())
        original = b"~~~markdown\nexample\n"
        path.write_bytes(original)
        result = self.run_cli("rule", "on", "--file", str(path), ok=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("코드 블록", result.stderr)
        self.assertEqual(path.read_bytes(), original)
        self.assertFalse((self.root / "applied").exists())

        for prelude in ("- item\n\n  ~~~\n  example\n", "<div>\n~~~\n</div>\n\n",
                        "- item\n\n  ~~~\n  example\noutside\n  ", "<script>\n\n~~~\n</script>\n\n"):
            original = f"{prelude}~~~\n{OLD_BEGIN}\nexample\n{OLD_END}\n~~~\n".encode()
            path.write_bytes(original)
            for action in ("on", "off", "migrate"):
                with self.subTest(prelude=prelude, action=action):
                    result = self.run_cli("rule", action, "--file", str(path), ok=False)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(path.read_bytes(), original)
                    self.assertFalse((self.root / "applied").exists())

    def test_rule_allows_fence_text_inside_an_html_comment(self):
        path = self.root / "AGENTS.md"
        original = b"<!--\n~~~\n-->\n"
        path.write_bytes(original)
        self.run_cli("rule", "on", "--file", str(path))
        self.run_cli("rule", "off", "--file", str(path))
        self.assertEqual(path.read_bytes(), original)

    def test_codex_profiles_reject_partial_guidance_before_creating_profile(self):
        target, _ = self.setup_codex_profile()
        target.unlink()
        guide = target.parent.parent / "AGENTS.md"
        guide.write_text("<!-- TIGERKIT_USER_GUIDANCE_BEGIN -->\nPersonal\n", encoding="utf-8")
        for args in ((), ("--apply",)):
            result = self.run_cli("codex-profiles", "--create-missing", "--tier", "standard",
                                  *args, ok=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("관리 마커", result.stderr)
            self.assertFalse(target.exists())

    def test_rule_off_restores_file_ending_in_cr_from_earlier_install(self):
        from route_mode import rule_block

        path = self.root / "AGENTS.md"
        original = b"Personal\r"
        path.write_bytes(original + b"\n" + rule_block().encode())
        journal = self.root / "applied" / "codex.json"
        journal.parent.mkdir()
        journal.write_text(json.dumps({"rule": [{
            "file": str(path), "action": "on",
            "before_sha256": hashlib.sha256(original).hexdigest(),
        }]}), encoding="utf-8")
        self.run_cli("rule", "off", "--host", "codex", "--file", str(path))
        self.assertEqual(path.read_bytes(), original)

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
            b" [other]\r\nmodel = 'gpt-6-luna'\r\n"
            b'model_reasoning_effort = "max"\r\nkey = 7\r\n'
        )
        target.write_bytes(original)
        target.chmod(0o640)
        self.run_cli("apply", "--set", "openai.standard=gpt-6.2-sol:low",
                     "--set", "openai.top=gpt-test-top:medium")
        self.env.update(HOME=str(self.root), CODEX_HOME=str(codex),
                        PATH=str(self.root) + os.pathsep + self.env["PATH"])
        self.env.update(TEST_TOP_MODEL="gpt-test-top", TEST_TOP_EFFORT="medium")
        fake = self.root / "codex"
        fake.write_text(f"#!{sys.executable}\n" + """
import hashlib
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

    def test_recommendation_can_create_only_the_approved_profile_and_rule_without_sync(self):
        target, _ = self.setup_codex_profile()
        guide = target.parent.parent / "AGENTS.md"
        target.unlink()
        guide.unlink()
        result = self.run_cli("codex-profiles", "--create-missing", "--tier", "standard")
        self.assertIn("tier-standard: would create", result.stdout)
        self.assertFalse(target.exists())
        self.assertFalse(guide.exists())
        snapshot = self.run_cli("codex-profiles", "--snapshot", "--tier", "standard").stdout
        result = self.run_cli("codex-profiles", "--apply", "--create-missing", "--tier",
                              "standard", "--expected-state", snapshot)
        self.assertIn("tier-standard: created", result.stdout)
        self.run_cli("rule", "on", "--host", "codex", "--file", str(guide))
        self.assertIn('model = "gpt-6.2-sol"', target.read_text(encoding="utf-8"))
        self.assertIn('model_reasoning_effort = "low"', target.read_text(encoding="utf-8"))
        self.assertEqual(sorted(path.name for path in target.parent.iterdir()), ["tier-standard.toml"])
        guidance = guide.read_text(encoding="utf-8")
        self.assertIn("TIGERKIT_ROUTE_MODE_BEGIN", guidance)
        self.assertIn("해당 프로필이 없으면 현재 호스트나 사용자가 정한 기존 위임 설정을 따른다", guidance)

    def test_codex_session_default_preserves_unrelated_settings_and_backs_up(self):
        target, profile = self.setup_codex_profile()
        config = target.parents[1] / "config.toml"
        original = (b"# User settings\r\nmodel = 'gpt-6-luna' # keep comment\r\n"
                    b'[profiles.manual]\r\nmodel = "manual"\r\nmodel_reasoning_effort = "max"\r\n')
        config.write_bytes(original)
        config.chmod(0o640)
        args = ("codex-session-default", "--model", "gpt-6.2-sol", "--effort", "low")
        plan = json.loads(self.run_cli(*args).stdout)
        self.assertEqual(plan["before"], {"model": "gpt-6-luna", "model_reasoning_effort": None})
        self.assertFalse(plan["applied"])
        self.assertEqual(config.read_bytes(), original)

        self.assertNotEqual(self.run_cli(*args, "--apply", "invalid", ok=False).returncode, 0)
        mismatched = self.run_cli(*args, "--apply", plan["approval"], ok=False)
        self.assertIn("저장된 Codex top", mismatched.stderr)
        self.assertEqual(config.read_bytes(), original)
        self.run_cli("apply", "--set", "openai.top=gpt-6.2-sol:low")
        saved = json.loads(self.run_cli(*args, "--apply", plan["approval"]).stdout)
        self.assertTrue(saved["applied"])
        backup = Path(saved["backup"])
        self.assertEqual(backup.parents[1], self.root / ".config" / "route-mode" / "backups")
        self.assertEqual(backup.read_bytes(), original)
        self.assertEqual(Path(saved["backup"]).stat().st_mode & 0o777, 0o600)
        self.assertEqual(config.stat().st_mode & 0o777, 0o640)
        self.assertEqual(config.read_bytes(), b'model_reasoning_effort = "low"\r\n' + original.replace(
            b"'gpt-6-luna'", b"'gpt-6.2-sol'"))
        self.assertEqual(target.read_bytes(), profile)
        self.assertNotEqual(self.run_cli(*args, "--apply", plan["approval"], ok=False).returncode, 0)

    def test_codex_session_default_standard_requires_its_own_saved_tier_and_approval(self):
        target, _ = self.setup_codex_profile()
        self.run_cli("apply", "--set", "openai.standard=gpt-6.2-sol:low")
        args = ("codex-session-default", "--model", "gpt-6.2-sol", "--effort", "low")
        top_approval = json.loads(self.run_cli(*args).stdout)["approval"]
        standard_args = (*args, "--tier", "standard")
        plan = json.loads(self.run_cli(*standard_args).stdout)
        cross_tier = self.run_cli(*standard_args, "--apply", top_approval, ok=False)
        self.assertNotEqual(cross_tier.returncode, 0)
        config = target.parents[1] / "config.toml"
        self.assertFalse(config.exists())
        self.run_cli(*standard_args, "--apply", plan["approval"])
        self.assertEqual(config.read_bytes(), b'model = "gpt-6.2-sol"\nmodel_reasoning_effort = "low"\n')

    def test_codex_session_default_creates_only_a_verified_config(self):
        target, profile = self.setup_codex_profile()
        config = target.parents[1] / "config.toml"
        unsupported = self.run_cli("codex-session-default", "--model", "gpt-test-top",
                                   "--effort", "high", ok=False)
        self.assertNotEqual(unsupported.returncode, 0)
        self.assertFalse(config.exists())
        args = ("codex-session-default", "--model", "gpt-test-top", "--effort", "medium")
        plan = json.loads(self.run_cli(*args).stdout)
        self.assertFalse(config.exists())

        config.write_bytes(b"# other writer\n")
        self.assertNotEqual(self.run_cli(*args, "--apply", plan["approval"], ok=False).returncode, 0)
        self.assertEqual(config.read_bytes(), b"# other writer\n")
        config.unlink()
        self.run_cli(*args, "--apply", plan["approval"])
        self.assertEqual(config.read_bytes(), b'model = "gpt-test-top"\nmodel_reasoning_effort = "medium"\n')
        self.assertEqual(config.stat().st_mode & 0o777, 0o600)
        self.assertEqual(target.read_bytes(), profile)

    def test_codex_session_default_refuses_a_shared_codex_directory(self):
        target, _ = self.setup_codex_profile()
        codex = target.parents[1]
        codex.chmod(0o777)
        result = self.run_cli("codex-session-default", "--model", "gpt-test-top",
                              "--effort", "medium", ok=False)
        self.assertIn("디렉터리 쓰기 권한", result.stderr)
        self.assertFalse((codex / "config.toml").exists())

    def test_codex_profiles_preserve_unmanaged_profiles_and_require_complete_catalog(self):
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
        applied = self.run_cli("codex-profiles", "--apply", "--create-missing")
        self.assertIn("tier-standard: updated", applied.stdout)
        self.assertIn("tier-top: created", applied.stdout)
        self.assertEqual(top.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("tier-light", applied.stdout)
        self.assertEqual(other.read_bytes(), original.replace(b"tier-standard", b"custom"))
        self.assertEqual(target.read_bytes(), original.replace(
            b"model = 'gpt-6-luna' #", b"model = 'gpt-6.2-sol' #").replace(
            b'model_reasoning_effort = "max"\r\n [other]', b'model_reasoning_effort = "low"\r\n [other]'))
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

    def test_codex_profiles_reject_a_profile_different_from_the_approved_bytes(self):
        target, original = self.setup_codex_profile()
        effective = self.run_cli("effective").stdout
        expected = {"table": hashlib.sha256(effective.encode()).hexdigest(),
                    "profiles": [[str(target.with_name(f"tier-{tier}.toml")),
                                  hashlib.sha256(original).hexdigest() if tier == "standard" else None]
                                 for tier in ("light", "standard", "top")]}
        changed = original + b"\n# concurrent edit\n"
        target.write_bytes(changed)
        result = self.run_cli("codex-profiles", "--apply", "--create-missing",
                              "--expected-state", json.dumps(expected), ok=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("승인 뒤 프로필 내용 또는 대상이 바뀌었습니다", result.stderr)
        self.assertEqual(target.read_bytes(), changed)
        self.assertFalse(target.with_name("tier-light.toml").exists())

    def test_codex_profiles_use_active_override(self):
        target, original = self.setup_codex_profile()
        guide = target.parent.parent / "AGENTS.md"
        override = guide.with_name("AGENTS.override.md")
        override.write_text("user override", encoding="utf-8")
        self.assertIn("managed route rule absent", self.run_cli("codex-profiles", "--apply").stdout)
        self.assertEqual(target.read_bytes(), original)

        override.write_bytes(guide.read_bytes())
        guide.write_text("inactive user guidance", encoding="utf-8")
        self.assertIn("would update", self.run_cli("codex-profiles").stdout)

        guide.write_bytes(override.read_bytes())
        override.write_text(" \n", encoding="utf-8")
        self.assertIn("would update", self.run_cli("codex-profiles").stdout)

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

    @unittest.skipUnless(sys.platform == "darwin", "macOS extended ACL")
    def test_codex_profiles_preserve_extended_acl(self):
        target, original = self.setup_codex_profile()
        subprocess.run(["/bin/chmod", "+a", "everyone deny write", target], check=True)
        command = ["/bin/ls", "-lde", target]
        before = subprocess.check_output(command)
        self.assertIn(b"deny write", before)
        self.assert_protected_profile(target, original)
        self.assertEqual(subprocess.check_output(command), before)

    def test_codex_profiles_preserve_owner_read_only_file(self):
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
    def test_codex_sync_preserves_the_inode_if_only_provenance_cannot_be_copied(self):
        from route_mode import ProtectedProvenance, write_codex_profile

        target, original = self.setup_codex_profile()
        before = target.stat()
        attr = {b"com.apple.provenance": b"protected"}
        with (patch("route_mode.copy_profile_xattrs", side_effect=ProtectedProvenance(attr)),
              patch("route_mode.profile_xattrs", return_value=attr)):
            write_codex_profile(target, original, b"new content", before)
        self.assertEqual(target.read_bytes(), b"new content")
        self.assertEqual(target.stat().st_ino, before.st_ino)
        self.assertEqual(target.stat().st_mode, before.st_mode)

    @unittest.skipUnless(sys.platform == "darwin", "macOS extended attributes")
    def test_provenance_fallback_does_not_rollback_over_a_concurrent_edit(self):
        from route_mode import ProtectedProvenance, write_codex_profile

        target, original = self.setup_codex_profile()
        before = target.stat()
        attr = {b"com.apple.provenance": b"protected"}
        sync = os.fsync

        def save_concurrent_edit(fd):
            sync(fd)
            if os.fstat(fd).st_ino == before.st_ino:
                target.write_bytes(b"concurrent edit")

        with (patch("route_mode.copy_profile_xattrs", side_effect=ProtectedProvenance(attr)),
              patch("route_mode.profile_xattrs", return_value=attr),
              patch("route_mode.os.fsync", side_effect=save_concurrent_edit)):
            with self.assertRaisesRegex(ValueError, "저장 뒤"):
                write_codex_profile(target, original, b"new content", before)
        self.assertEqual(target.read_bytes(), b"concurrent edit")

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
