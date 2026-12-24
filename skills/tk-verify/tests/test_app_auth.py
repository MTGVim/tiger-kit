"""app_auth.py with self-made JWTs and a stand-in playwright-cli; no value may reach any output."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "references/browser/scripts/app_auth.py"
# Repeats what it was given to load, as the real command does when it cannot parse the file.
CLI = """#!/bin/sh
stat -f %Lp "$3" > "$CLI_LOG" 2>/dev/null || stat -c %a "$3" > "$CLI_LOG"
cat "$3" >> "$CLI_LOG"
cat "$3"
exit "${CLI_EXIT:-0}"
"""


def jwt(seconds):
    parts = ({"alg": "none"}, {"exp": int(time.time()) + seconds, "sub": "fake"})
    return ".".join([base64.urlsafe_b64encode(json.dumps(part).encode()).decode().rstrip("=") for part in parts] + ["FAKE"])


class AppAuth(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.repo = self.folder / "repo"
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        (self.folder / "playwright-cli").write_text(CLI)
        (self.folder / "playwright-cli").chmod(0o755)
        self.directory = self.repo / ".tigerkit/secret-input/tk-browser-verify-test"

    def run_tool(self, command, *rest, code=0, env=None):
        done = subprocess.run(
            [sys.executable, str(SCRIPT), command, "--repo", str(self.repo), "--run-id", "test", *rest],
            capture_output=True, text=True,
            env={**os.environ, "PATH": f"{self.folder}:{os.environ['PATH']}", "CLI_LOG": str(self.folder / "log"), **(env or {})})
        self.assertEqual(done.returncode, code, done.stderr)
        for secret in getattr(self, "secrets", []):
            self.assertNotIn(secret, done.stdout + done.stderr)
        self.assertNotIn("Traceback", done.stderr)
        return done

    def save(self, value, field="token", code=0):
        self.secrets = [*getattr(self, "secrets", []), value]
        host = self.folder / "host"
        host.write_text(value + "\n")
        return self.run_tool("save", "--field", f"{field}={host}", code=code)

    def load(self, **kwargs):
        return self.run_tool("load", "--session", "s", "--origin", "http://localhost:3000",
                             "--cookie", "access=token", "--local-storage", "auth=token", **kwargs)

    def test_save_keeps_other_fields_and_reports_minutes_only(self):
        self.save("opaque-value", "session")
        token = jwt(3630)
        self.assertEqual(json.loads(self.save(token).stdout)["fields"], {"token": {"state": "valid", "minutes_left": 60}})
        path = self.directory / "input.json"
        self.assertEqual((path.stat().st_mode & 0o777, self.directory.stat().st_mode & 0o777), (0o600, 0o700))
        self.assertEqual(json.loads(path.read_text()), {"session": "opaque-value", "token": token})
        found = json.loads(self.run_tool("status", "--field", "session", "--field", "token").stdout)["fields"]
        self.assertEqual([entry["state"] for entry in found.values()], ["unknown", "valid"])

    def test_expired_token_is_not_saved_or_loaded(self):
        good = jwt(600)
        self.save(good)
        self.save(jwt(-60), code=1)
        path = self.directory / "input.json"
        self.assertEqual(json.loads(path.read_text())["token"], good)
        path.write_text(json.dumps({"token": jwt(-60)}))
        self.run_tool("status", code=1)
        self.load(code=1)
        self.assertFalse((self.folder / "log").exists())

    def test_state_file_is_private_and_gone_after_success_and_failure(self):
        token = jwt(600)
        self.save(token)
        for exit_code in ("0", "1"):
            self.load(code=int(exit_code), env={"CLI_EXIT": exit_code})
            mode, document = (self.folder / "log").read_text().split("\n", 1)
            self.assertEqual(mode, "600")
            self.assertEqual(json.loads(document)["cookies"][0]["value"], token)
            self.assertEqual([entry.name for entry in self.directory.iterdir()], ["input.json"])

    def test_mistyped_values_and_broken_input_stay_hidden(self):
        token = jwt(600)
        self.save(token)
        self.run_tool("save", "--field", f"token={token}", code=1)
        self.run_tool("save", "--field", token, code=1)
        self.run_tool("status", token, code=2)
        self.run_tool("status", "--field", token, code=1)
        (self.directory / "input.json").write_text(f'{{"token": {token}')
        self.run_tool("status", code=1)


if __name__ == "__main__":
    unittest.main()
