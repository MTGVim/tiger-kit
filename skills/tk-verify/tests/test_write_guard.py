"""write-guard.mjs against a stand-in playwright-cli that runs the snippet and then sends requests through its route."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "references/browser/scripts/write-guard.mjs"
CLI = """#!/usr/bin/env node
const fs = require('fs');
const args = process.argv.slice(2);
if (args[0] === 'list') {
  console.log(JSON.stringify({ browsers: [{ name: 's', status: 'open', attached: false }, { name: 'mine', status: 'open', attached: true }] }));
} else {
  let handler, unrouted = false;
  const context = {
    serviceWorkers: () => [], route: async (_, added) => { handler = added; }, unroute: async () => { unrouted = true; },
  };
  const page = { context: () => context };
  const send = (method, url, seen, type = 'fetch') => {
    const step = name => async () => { await null; seen.push(unrouted ? 'sent' : name); };
    return handler({
      request: () => ({ method: () => method, url: () => url, resourceType: () => type }),
      fallback: step('sent'), abort: step('aborted'), fulfill: async ({ status, body }) => { seen.push(`${status} ${body}`); },
    });
  };
  (async () => {
    const code = args.at(-1), result = await eval(`(${code})`)(page);
    if (process.env.REMOVE && handler) {
      const seen = [];
      const waiting = send('POST', 'http://a/api/slow', seen);
      await eval(`(${process.env.REMOVE})`)(page);
      await waiting;
      fs.writeFileSync(process.env.SEEN, JSON.stringify(seen));
    } else if (handler) {
      const seen = [];
      for (const [method, path, type] of JSON.parse(process.env.REQUESTS)) await send(method, 'http://a' + path, seen, type);
      fs.writeFileSync(process.env.SEEN, JSON.stringify([seen, context.__tigerkitWriteGuard.counts]));
    } else fs.appendFileSync(process.env.SEEN + '.code', code + '\\n---\\n');
    console.log(JSON.stringify(result) ?? '');
  })();
}
"""
RULES = ("--allow", "POST /api/login", "--mock", '{"method":"POST","path":"/api/save","status":201,"body":{"id":1}}',
         "--mock", '{"method":"POST","path":"/api/slow","delay_ms":60000}')


@unittest.skipUnless(shutil.which("node"), "node is required")
class WriteGuard(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        (self.folder / "playwright-cli").write_text(CLI)
        (self.folder / "playwright-cli").chmod(0o755)

    def run_tool(self, *args, code=0, **env):
        done = subprocess.run(["node", str(SCRIPT), *args], capture_output=True, text=True, timeout=30, env={
            **os.environ, "PATH": f"{self.folder}:{os.environ['PATH']}", "SEEN": str(self.folder / "seen"), "REQUESTS": "[]", **env})
        self.assertEqual(done.returncode, code, done.stderr)
        return done

    def test_only_reads_and_exact_rules_pass(self):
        requests = [["GET", "/api/save"], ["POST", "/api/login?next=1"], ["POST", "/api/login/2"], ["PUT", "/api/login"],
                    ["DELETE", "/x"], ["POST", "/api/save"], ["POST", "/api/slow", "ping"]]
        self.run_tool("install", "--session", "s", *RULES, REQUESTS=json.dumps(requests))
        seen, counts = json.loads((self.folder / "seen").read_text())
        self.assertEqual(seen, ["sent", "sent", "aborted", "aborted", "aborted", '201 {"id":1}', "200 "])
        self.assertEqual(counts["denied"], {"POST http://a/api/login/2": 1, "PUT http://a/api/login": 1, "DELETE http://a/x": 1})
        self.assertEqual(counts["allowed"], {"POST http://a/api/login": 1})

    def test_remove_aborts_held_requests_before_unrouting(self):
        self.run_tool("remove", "--session", "s")
        code = (self.folder / "seen.code").read_text().split("\n---\n")[0]
        self.run_tool("install", "--session", "s", *RULES, REMOVE=code)
        self.assertEqual(json.loads((self.folder / "seen").read_text()), ["aborted"])

    def test_bad_rules_and_foreign_sessions_are_refused(self):
        for rest in (["--session", "other"], ["--session", "mine"], ["--session", "s", "--allow", "POST /a?b=1"],
                     ["--session", "s", "--mock", '{"method":"POST","path":"/a","dealy_ms":1}'], []):
            self.run_tool("install", *rest, code=2)
        self.assertFalse((self.folder / "seen").exists())


if __name__ == "__main__":
    unittest.main()
