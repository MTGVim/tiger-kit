"""topic_state.py against a hand-made HOME and repository: topic listing and adopted areas."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "topic_state.py"


class Registered(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name).resolve()
        self.repo, home = root / "repo", root / "home"
        self.repo.mkdir()
        home.mkdir()
        self.env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "HOME": str(home),
                    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
        self.git("init", "-q")
        self.shas = [self.commit(*paths) for paths in (
            ["skills/tk-a/SKILL.md"], ["skills/tk-a/scripts/x.py", "README.md"], ["skills/tk-b/SKILL.md"], ["docs/guide.md"])]
        topic = Path(self.run_script("demo")["path"])
        topic.mkdir(parents=True, mode=0o700)
        for parent in topic.parents[:3]:  # repository folder, tk-improve, .tigerkit
            parent.chmod(0o700)
        files = {topic / "topic.md": "- 주제: 데모 주제\n- 대상: 저장소 전체\n",
                 # The last commit is left out: it is not an adoption. The first is listed twice.
                 topic / "ledger.md": f"- 유효 채택 SHA: {', '.join([*self.shas[:3], self.shas[0]])}\n",
                 topic.parent / "repository.commit": self.shas[0] + "\n"}
        for path, text in files.items():
            path.write_text(text, encoding="utf-8")
            path.chmod(0o600)

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                                       cwd=self.repo, env=self.env, text=True).strip()

    def commit(self, *paths):
        for name in paths:
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(name, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", paths[0])
        return self.git("rev-parse", "HEAD")

    def run_script(self, *args):
        out = subprocess.run([sys.executable, "-B", str(SCRIPT), *args], cwd=self.repo, env=self.env,
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr + out.stdout)
        return json.loads(out.stdout)

    def test_empty_topic_lists_registered_topics(self):
        # A call without a topic offers the registered topics as choices.
        result = self.run_script("")
        self.assertEqual(result["topics"], {"demo": "데모 주제"})
        self.assertFalse(result["registered"])
        self.assertIsNone(result["path"])

    def test_adopted_check_counts_adoptions_by_area(self):
        # One count per commit and area: the first two path levels of a deeper file, else the top folder or file.
        result = self.run_script("demo", "--adopted-check", "HEAD")
        self.assertEqual(result["checked"], 4)
        self.assertEqual(result["areas"], {"skills/tk-a": 2, "README.md": 1, "skills/tk-b": 1})
        self.assertEqual(list(result["areas"]), ["skills/tk-a", "README.md", "skills/tk-b"])  # most adoptions first
        self.assertNotIn("docs", result["areas"])

    def test_reverted_adoption_is_not_counted(self):
        self.git("revert", "--no-edit", self.shas[2])
        out = subprocess.run([sys.executable, "-B", str(SCRIPT), "demo", "--adopted-check", "HEAD"], cwd=self.repo,
                             env=self.env, capture_output=True, text=True)
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertEqual(json.loads(out.stdout)["areas"], {"skills/tk-a": 2, "README.md": 1})


if __name__ == "__main__":
    unittest.main()
