"""comfyui_image.wait() against a pretend server and clock."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import comfyui_image as comfy

SERVER = {"name": "test", "url": "http://127.0.0.1:1"}
START = 1000.0  # a real monotonic clock is not at zero


class Setup(unittest.TestCase):
    def test_first_use_points_to_setup_before_model_selection(self):
        with self.assertRaisesRegex(comfy.Fail, "/tk-image setup") as failure:
            comfy.run_generate(mock.Mock(model=None), {"servers": []}, {})
        self.assertEqual(failure.exception.code, 3)

    def test_unreachable_server_reports_cause_and_recovery(self):
        with mock.patch.object(comfy, "server_status", return_value={"reachable": False, "reason": "offline"}):
            with self.assertRaisesRegex(comfy.Fail, "offline.*setup") as failure:
                comfy.choose_server({"servers": [SERVER]}, {})
        self.assertEqual(failure.exception.code, 3)


class Wait(unittest.TestCase):
    def wait(self, answer, limit=600):
        """answer(second, path) stands in for the server. Returns wait()'s result or failure, and the seconds it took."""
        clock = [START]

        def sleep(seconds):
            clock[0] += seconds

        with mock.patch.object(comfy, "call", lambda server, path, *a, **k: answer(clock[0] - START, path)), \
                mock.patch.object(comfy.time, "monotonic", lambda: clock[0]), \
                mock.patch.object(comfy.time, "sleep", sleep):
            try:
                return comfy.wait(SERVER, "job", limit), clock[0] - START
            except comfy.Fail as error:
                return error, clock[0] - START

    def test_a_job_lost_in_a_restart_ends_the_wait_early(self):
        def answer(second, path):
            if second < 5 and path == "/api/jobs/job":
                return {"status": "in_progress"}
            if 5 <= second < 20:
                raise comfy.Unreachable("down")
            if path == "/api/jobs/job":
                raise comfy.Rejected(404, "")
            return {}
        error, took = self.wait(answer)
        self.assertIn("다시 시작", str(error))
        self.assertTrue(error.settled)
        self.assertLess(took, 60)

    def test_a_server_error_is_not_a_lost_job(self):
        def failing(until):
            def answer(second, path):
                if path == "/history/job":
                    return {"job": "entry"} if second >= 120 else {}
                if 5 <= second < until:
                    raise comfy.Rejected(500, "")
                return {"status": "in_progress"}
            return answer
        self.assertEqual(self.wait(failing(50))[0][0], "entry")
        error, _ = self.wait(failing(200))
        self.assertEqual(error.code, 4)
        self.assertIn("작업 ID: job", str(error))

    def test_a_running_job_keeps_its_time_limit_and_its_result(self):
        def running(second, path):
            return {"status": "in_progress"} if path == "/api/jobs/job" else {}
        error, took = self.wait(running, limit=100)
        self.assertIn("100초", str(error))
        self.assertFalse(error.settled)

        def finishing(second, path):  # out of the queue a moment before it is in the history
            if path == "/history/job":
                return {"job": "entry"} if second >= 50 else {}
            if second >= 45:
                raise comfy.Rejected(404, "")
            return {"status": "pending" if second < 10 else "in_progress"}
        (entry, seconds), _ = self.wait(finishing)
        self.assertEqual((entry, seconds), ("entry", 40))


if __name__ == "__main__":
    unittest.main()
