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
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "skills/tk-video/references/video/scripts"))
import update_cinetic
import update_cli
import update_npm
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


class NpmCli(unittest.TestCase):
    source = "@openartifactsai/cli"

    def package(self, prefix, version):
        folder = prefix / "lib/node_modules" / self.source
        folder.mkdir(parents=True)
        (folder / "cli.mjs").touch(mode=0o755)
        (folder / "package.json").write_text(json.dumps({
            "name": self.source, "version": version, "bin": {"open-artifacts": "cli.mjs"},
        }))
        return folder

    def update(self, script, probe, entry_kind="wrapper"):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            prefix = root / "node prefix"
            folder = self.package(prefix, "1.0.0")
            (prefix / "bin").mkdir()
            link = prefix / "bin/open-artifacts"
            link.symlink_to(folder / "cli.mjs")
            found = root / "open-artifacts"
            wrapper = script.format(package=folder, root=root)
            found.write_text(wrapper)
            if entry_kind == "linked-wrapper":
                alias = root / "linked-wrapper"
                alias.symlink_to(found)
                executable = alias
            else:
                executable = link if entry_kind == "npm-link" else found
            stages = []

            def stage(args, work, timeout):
                stages.append(work)
                self.package(work, "1.1.0")

            with mock.patch.object(update_npm.shutil, "which", return_value=str(executable)), \
                    mock.patch.object(update_npm, "run", side_effect=stage), \
                    mock.patch.object(update_npm, "probe", side_effect=probe), mock.patch("builtins.print"):
                try:
                    update_npm.update({"name": "Open Artifacts", "source": self.source}, "1.1.0")
                except ValueError as error:
                    failure = str(error)
                else:
                    failure = None
            self.assertEqual(found.read_text(), wrapper)
            self.assertEqual(link.readlink(), folder / "cli.mjs")
            return json.loads((folder / "package.json").read_text())["version"], failure, len(stages)

    def test_shell_wrapper_is_probed_after_swap_and_failure_rolls_back(self):
        script = '#!/bin/sh\nexec /opt/node "{package}/cli.mjs" "$@"\n'
        probed = []
        self.assertEqual(self.update(script, lambda path, *args: probed.append(Path(path).name)), ("1.1.0", None, 1))
        self.assertEqual(probed, ["cli.mjs", "open-artifacts"])

        def broken(path, *args):
            if Path(path).name == "open-artifacts":
                raise ValueError("broken")

        self.assertEqual(self.update(script, broken), ("1.0.0", "broken", 1))
        self.assertEqual(self.update(script, mock.Mock(), "npm-link"), ("1.1.0", None, 1))
        version, failure, stages = self.update(script, mock.Mock(), "linked-wrapper")
        self.assertEqual((version, stages), ("1.0.0", 0))
        self.assertTrue(failure)

    def test_missing_ambiguous_and_dynamic_prefixes_are_refused(self):
        for script in ('#!/bin/sh\nexec npx open-artifacts\n', 'exec "{package}/cli.mjs"\n',
                       '#!/bin/sh\nexec "$PREFIX/lib/node_modules/@openartifactsai/cli/cli.mjs"\n',
                       '#!/bin/sh\nexec /opt/node "{package}/other.mjs" "$@"\n',
                       '#!/bin/sh\nexec /opt/node "{package}"/cli.mjs#other "$@"\n',
                       '#!/bin/bash\nexec /opt/{{first,second}}/node "{package}/cli.mjs" "$@"\n',
                       '#!/bin/sh\nunused="{package}/cli.mjs"\nexec "$ENTRY" "$@"\n',
                       '#!/bin/sh\nexec "$ENTRY" "{package}/cli.mjs" "$@"\n',
                       '#!/bin/sh\n"{package}/cli.mjs" || "{root}/other/lib/node_modules/@openartifactsai/cli/cli.mjs"\n'):
            with self.subTest(script=script):
                version, error, stages = self.update(script, mock.Mock())
                self.assertEqual((version, stages), ("1.0.0", 0))
                self.assertIn("실행 링크", error)


class CineticFailure(unittest.TestCase):
    def test_error_reports_the_last_printable_line(self):
        self.assertEqual(update_cinetic.reason("Traceback\n\x1b[31mboom\x07\n"), "[31mboom")
        self.assertEqual(update_cinetic.reason(" \n"), "no error output")
        self.assertEqual(update_cinetic.reason("x" * 301), "x" * 300)
        self.assertEqual(update_cinetic.reason("https://user:password@example.test/repo"),
                         "https://[redacted]@example.test/repo")
        self.assertEqual(update_cinetic.reason("failed https://example.test/repo?query=value"),
                         "failed https://example.test/repo?[redacted]")
        self.assertEqual(update_cinetic.reason("failed Authorization: Bearer fixture"),
                         "error output contains a credential field")
        self.assertEqual(update_cinetic.reason('{"refresh_token": "fixture"}'),
                         "error output contains a credential field")
        failure = subprocess.CompletedProcess([], 1, "", "first\nlast error\n")
        with mock.patch.object(update_cinetic.subprocess, "run", return_value=failure), \
                self.assertRaisesRegex(ValueError, r"exit 1\): last error$"):
            update_cinetic.command(["uv", "venv"], Path.cwd())

    def test_macos_sandbox_limits_framework_exec_to_the_same_installation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            python = root / "bin/python3.12"
            app = root / "Resources/Python.app/Contents/MacOS/Python"
            app.parent.mkdir(parents=True)
            app.touch()
            with mock.patch.object(update_cinetic.sys, "platform", "darwin"), \
                    mock.patch.object(update_cinetic.shutil, "which", return_value="/usr/bin/sandbox-exec"):
                profile = update_cinetic.sandbox(root, python)[-1]
                self.assertIn(f'(allow process-exec (literal "{python}") (literal "{app}"))', profile)
                app.unlink()
                app.symlink_to("/bin/sh")
                profile = update_cinetic.sandbox(root, python)[-1]
                self.assertIn(f'(allow process-exec (literal "{python}"))', profile)
                self.assertNotIn(str(app), profile)


class OtherPackages(unittest.TestCase):
    def test_npm_problems_do_not_hide_the_package_list(self):
        def npm(body, code):
            def run(args, check=False, **options):
                if check and code:
                    raise subprocess.CalledProcessError(code, args)
                return subprocess.CompletedProcess(args, code, json.dumps(body))
            return mock.patch.object(update_others.subprocess, "run", run)
        with npm({"problems": ["extraneous: x"], "dependencies": {"npm": {}, "@playwright/cli": {}}}, 1):
            self.assertEqual(update_others.other_packages("npm")[1], ["npm"])
        with npm({"name": "lib"}, 0):
            self.assertEqual(update_others.other_packages("npm")[1], [])
        with npm({"error": {"code": "EACCES"}}, 1), self.assertRaises(KeyError):
            update_others.other_packages("npm")


if __name__ == "__main__":
    unittest.main()
