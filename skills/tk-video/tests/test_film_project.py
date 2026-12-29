from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "references/video/scripts/make_film_project.py"
# The first line the retired ExplainRoo branch wrote; a hand-made timing.js has none.
MARK = "// Made by make_film_project.py from the timeline. Run it again instead of editing.\n"


class RetiredExplainRooProject(unittest.TestCase):
    def test_folder_with_timing_js_fails_and_keeps_every_file(self):
        for head in (MARK, ""):
            with self.subTest(head=head), tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "film"
                film.mkdir()
                before = {"timing.js": head + "export const scenes = {};\n", "video.json": '{"title": "t", "fps": 30}',
                          "script.md": "# t\n"}
                for name, text in before.items():
                    (film / name).write_text(text, encoding="utf-8")
                timeline = Path(tmp) / "timeline.json"
                timeline.write_text('{"fps": 30, "scenes": [{"id": "intro", "min_s": 2}]}', encoding="utf-8")
                run = subprocess.run([sys.executable, "-B", str(SCRIPT), str(film), "--timeline", str(timeline)],
                                     capture_output=True, text=True, timeout=60)
                self.assertEqual(run.returncode, 1, run.stdout)
                self.assertIn("지원을 끝낸 ExplainRoo 프로젝트", run.stderr)
                self.assertEqual({path.name: path.read_text(encoding="utf-8") for path in film.iterdir()}, before)


if __name__ == "__main__":
    unittest.main()
