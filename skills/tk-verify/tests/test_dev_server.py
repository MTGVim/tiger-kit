"""dev_server.py against a small server that moves to the next port when its own is taken."""
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "references/browser/scripts/dev_server.py"
SERVER = """
import http.server, sys
port = int(sys.argv[1])
while True:
    try:
        server = http.server.HTTPServer(("127.0.0.1", port), http.server.SimpleHTTPRequestHandler)
        break
    except OSError:
        print(f"Port {port} is in use, trying another one...", flush=True)
        port += 1
print(f"  Local: http://localhost:\\x1b[1m{port}\\x1b[0m/", flush=True)
server.serve_forever()
"""


class DevServer(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name).resolve() / "한글 폴더"  # lsof escapes such a path in the C locale
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        (self.repo / "server.py").write_text(SERVER)

    def run_tool(self, command, *rest):
        return subprocess.run([sys.executable, str(SCRIPT), command, "--repo", str(self.repo), "--run-id", "test", *rest],
                              capture_output=True, text=True)

    def start(self, port, *flags):
        # The shell stays the parent, as npm does.
        return self.run_tool("start", *flags, "--", "sh", "-c", f"'{sys.executable}' server.py {port}; true")

    def alive(self, pid):
        return subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True,
                              text=True).stdout.strip()[:1] not in ("", "Z")

    def test_moved_port_is_reported_and_the_other_server_survives(self):
        with socket.create_server(("127.0.0.1", 0)) as other:
            taken = other.getsockname()[1]
            self.assertEqual(self.start(taken, "--port", str(taken)).returncode, 1)
            started = self.start(taken)
            self.assertEqual(started.returncode, 0, started.stderr)
            found = json.loads(started.stdout)
            self.assertNotEqual(found["port"], taken)
            self.assertEqual(found["listener_cwd"], str(self.repo))
            self.assertNotEqual(found["listener_pid"], found["pid"])
            stopped = self.run_tool("stop")
            self.assertEqual(stopped.returncode, 0, stopped.stderr)
            self.assertFalse(self.alive(found["pid"]) or self.alive(found["listener_pid"]))
            socket.create_connection(("127.0.0.1", taken)).close()

    def test_url_of_another_server_is_not_ready(self):
        with socket.create_server(("127.0.0.1", 0)) as other:
            url = f"http://localhost:{other.getsockname()[1]}"
            started = self.run_tool("start", "--timeout", "1", "--", "sh", "-c", f"echo {url}; exec sleep 60")
        self.assertEqual(started.returncode, 1)
        self.assertFalse((self.repo / ".tigerkit/tmp/tk-browser-verify/test/dev-server.json").exists())

    def test_expected_port_wins_over_an_earlier_one(self):
        with socket.create_server(("127.0.0.1", 0)) as one, socket.create_server(("127.0.0.1", 0)) as two:
            api, web = one.getsockname()[1], two.getsockname()[1]
        started = self.run_tool("start", "--port", str(web), "--", "sh", "-c",
                                f"'{sys.executable}' server.py {api} & sleep 2; exec '{sys.executable}' server.py {web}")
        self.assertEqual(started.returncode, 0, started.stderr)
        found = json.loads(started.stdout)
        self.assertEqual((found["port"], found["other_ports"]), (web, [api]))
        self.assertEqual(self.run_tool("stop").returncode, 0)

    def test_cancelled_start_leaves_no_server(self):
        # The launcher exits first, so only the record or the cancelled start can find the server.
        (self.repo / "launch.sh").write_text(f"'{sys.executable}' -c 'import time; time.sleep(60)' & echo $! > pid\nsleep 1\n")
        start = subprocess.Popen([sys.executable, str(SCRIPT), "start", "--repo", str(self.repo), "--run-id", "test",
                                  "--", "sh", "launch.sh"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(3)
        start.terminate()
        self.assertEqual(start.wait(20), 128 + signal.SIGTERM)
        self.assertFalse(self.alive(int((self.repo / "pid").read_text())))
        self.assertEqual(list((self.repo / ".tigerkit").glob("*.lock")), [])

    def test_stop_spares_a_reused_pid(self):
        bystander = subprocess.Popen(["sleep", "60"], start_new_session=True)
        try:
            with socket.create_server(("127.0.0.1", 0)) as free:
                port = free.getsockname()[1]
            found = json.loads(self.start(port).stdout)
            path = self.repo / ".tigerkit/tmp/tk-browser-verify/test/dev-server.json"
            record = json.loads(path.read_text())
            for pid in record["processes"]:
                os.kill(int(pid), signal.SIGKILL)
            started = dict.fromkeys([str(bystander.pid)], "Thu Jan  1 00:00:00 1970")
            path.write_text(json.dumps({**record, "pid": bystander.pid, "processes": started}))
            self.assertEqual(self.run_tool("stop").returncode, 0)
            self.assertTrue(self.alive(bystander.pid))
            self.assertFalse(self.alive(found["listener_pid"]))
        finally:
            bystander.kill()
            bystander.wait()


if __name__ == "__main__":
    unittest.main()
