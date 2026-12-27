"""Homebrew's gh and the full-mode package lists, against pretend package managers."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "skills/tk-update/scripts"))
import update_cli
import update_others


class HomebrewGh(unittest.TestCase):
    def update(self, stable, after=None, pinned=False):
        """Update gh 2.0.0 to 2.1.0 where Homebrew lists `stable`, and `after` once refreshed."""
        calls = []
        with tempfile.TemporaryDirectory() as temporary:
            prefix = Path(temporary).resolve()
            keg = prefix / "Cellar/gh/2.0.0"
            (keg / "bin").mkdir(parents=True)
            (keg / "bin/gh").write_text("")
            (prefix / "bin").mkdir()
            entry = prefix / "bin/gh"
            entry.symlink_to(keg / "bin/gh")

            def run(*args, work=None):
                if args[0] != "brew":
                    return "gh version 2.0.0 (2026-01-01)\n"
                calls.append(args[1])
                if args[1] == "--prefix":
                    return f"{keg}\n"
                listed = after if after and "update" in calls else stable
                return json.dumps({"formulae": [{"pinned": pinned, "versions": {"stable": listed}}]})

            with mock.patch.object(update_cli, "run", run), \
                    mock.patch.object(update_cli.shutil, "which", lambda name: str(entry)), \
                    mock.patch.object(update_cli, "fetch", lambda *args: calls.append("download") or Path("x")), \
                    mock.patch.object(update_cli, "unpack"), mock.patch.object(update_cli, "probe"), \
                    mock.patch("builtins.print") as shown:
                update_cli.update({"name": "GitHub CLI", "source": "https://github.com/cli/cli.git"}, "2.1.0")
        return calls, shown.call_args[0][0]

    def test_a_version_homebrew_does_not_list_yet_is_held_before_the_download(self):
        calls, said = self.update("2.0.0")
        self.assertIn("update", calls)
        self.assertNotIn("download", calls)
        self.assertNotIn("upgrade", calls)
        self.assertIn("보류", said)
        calls, said = self.update("2.1.0", pinned=True)
        self.assertEqual([c for c in calls if c in ("update", "download", "upgrade")], [])
        self.assertIn("고정", said)

    def test_a_listed_version_is_upgraded_and_a_stale_list_is_refreshed_first(self):
        steps = ("update", "download", "upgrade")
        for stable, after, wanted in (("2.1.0", None, ["download", "upgrade"]), ("2.0.0", "2.1.0", list(steps))):
            calls, said = self.update(stable, after)
            self.assertEqual([c for c in calls if c in steps], wanted)
            self.assertIn("2.0.0 → 2.1.0", said)


class OtherPackages(unittest.TestCase):
    def test_npm_problems_do_not_hide_the_package_list(self):
        def npm(body, code):
            def run(args, check=False, **options):
                if check and code:
                    raise subprocess.CalledProcessError(code, args)
                return subprocess.CompletedProcess(args, code, json.dumps(body))
            return mock.patch.object(update_others.subprocess, "run", run)
        with npm({"problems": ["extraneous: x"], "dependencies": {"npm": {}, "explainroo": {}}}, 1):
            self.assertEqual(update_others.other_packages("npm")[1], ["npm"])
        with npm({"name": "lib"}, 0):
            self.assertEqual(update_others.other_packages("npm")[1], [])
        with npm({"error": {"code": "EACCES"}}, 1), self.assertRaises(KeyError):
            update_others.other_packages("npm")


if __name__ == "__main__":
    unittest.main()
