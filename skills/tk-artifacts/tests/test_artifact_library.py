import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/artifact_library.py"
SPEC = importlib.util.spec_from_file_location("artifact_library", SCRIPT)
library = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(library)


class VideoPageVerificationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.items = []
        self.url = "http://localhost:12345/a/art_test"

    def oa_call(self, action, **kwargs):
        if action == "list":
            return {"artifacts": self.items}
        self.assertEqual(action, "publish")
        self.items.append({"type": "page", "root": kwargs["folder"], "view_url": self.url,
                           "url": "open-artifacts://artifact/art_test"})
        return self.items[-1]

    def cli(self, *arguments):
        out = io.StringIO()
        with patch.object(library, "ROOT", self.root), patch.object(library, "oa_call", self.oa_call), \
             patch.object(sys, "argv", ["artifact_library.py", *arguments]), contextlib.redirect_stdout(out):
            status = library.main()
        return status or 0, json.loads(out.getvalue())

    def register(self, ident="videos/sample", filename="sample.mp4"):
        folder = self.root / ident
        folder.mkdir(parents=True, exist_ok=True)
        (folder / filename).write_bytes(b"fixture payload")
        status, result = self.cli("register", "--id", ident, "--title", "Test", "--entry", filename,
                                  "--export", filename)
        self.assertEqual(status, 0)
        return result

    def test_reregistration_keeps_omitted_options_and_clears_explicit_blanks(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        source = Path(workspace.name).resolve()
        (source / "sample.mp4").write_bytes(b"fixture payload")
        (source / "poster.png").write_bytes(b"poster")
        (source / "studio.html").write_bytes(b"studio")

        def register(*options):
            status, result = self.cli("register", "--id", "videos/sample", "--title", "Test", "--entry", "sample.mp4",
                                      "--export", "sample.mp4", "--from-dir", str(source), *options)
            self.assertEqual(status, 0)
            return json.loads(Path(result["manifest"]).read_text())

        kept = ("poster.png", "studio.html", ["a", "b"])
        options = lambda m: (m["thumbnail"], m["studio"], m["tags"])
        self.assertEqual(options(register("--thumbnail", kept[0], "--studio", kept[1],
                                          "--tag", "a", "--tag", "b")), kept)
        (source / "poster.png").unlink()
        (source / "studio.html").unlink()
        manifest = register()
        self.assertEqual(options(manifest), kept)
        manifest = register("--update-revision", manifest["revision"])
        self.assertEqual(options(manifest), kept)
        self.assertEqual((self.root / "videos/sample/poster.png").read_bytes(), b"poster")
        self.assertEqual(options(register("--thumbnail", "", "--studio", "", "--tag", "")), ("", "", []))

    def test_first_registration_leaves_omitted_options_empty(self):
        manifest = json.loads(Path(self.register()["manifest"]).read_text())
        self.assertEqual((manifest["thumbnail"], manifest["studio"], manifest["tags"]), ("", "", []))

    def verification_args(self, registration):
        receipt = registration["page_verification"]
        return ("record-page-verification", "--id", registration["id"],
                "--revision", receipt["revision"], "--view-url", receipt["view_url"])

    def test_registration_keeps_video_pending_until_download_matches(self):
        registration = self.register()
        pending = registration["page_verification"]
        self.assertEqual(pending["status"], "pending")
        download = self.root / "download.mp4"
        download.write_bytes(b"wrong bytes")
        args = (*self.verification_args(registration), "--playback", "stopped",
                "--original", "sample.mp4", "--downloaded", str(download))

        status, result = self.cli(*args)
        self.assertEqual(status, 1)
        self.assertEqual(result["page_verification"]["status"], "fail")
        manifest = Path(registration["manifest"])
        self.assertEqual(json.loads(manifest.read_text())["page_verification"], result["page_verification"])

        download.write_bytes(b"fixture payload")
        status, result = self.cli(*args)
        self.assertEqual(status, 0)
        self.assertEqual(result["page_verification"]["status"], "pass")
        self.assertEqual(result["page_verification"]["muted_playback"], "stopped")
        self.assertEqual(json.loads(manifest.read_text())["page_verification"], result["page_verification"])

    def test_embedded_video_is_published_and_verified_without_sidecars(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        project = Path(workspace.name).resolve() / ".tigerkit" / "artifacts" / "demo"
        project.mkdir(parents=True)
        (project / "original.mp4").write_bytes(b"fixture payload")
        (project / "player.html").write_text(
            '<!-- tigerkit-inline-gallery-media -->\n'
            '<video data-media-src="media/demo.mp4"></video>'
            '<a href="media/demo.mp4" data-media-download download="share.mp4">Download</a>'
            '<script type="application/json" id="tk-offline-media">'
            '{"media/demo.mp4":"data:video/mp4;base64,Zml4dHVyZSBwYXlsb2Fk"}</script>',
            encoding="utf-8")
        status, registration = self.cli("register", "--id", "videos/demo", "--title", "Demo",
                                        "--from-dir", str(project), "--entry", "player.html", "--export", "player.html")
        self.assertEqual(status, 0)
        self.assertEqual(registration["page_verification"]["status"], "pending")
        page = Path(self.items[-1]["root"])
        self.assertEqual(library.missing_page_videos(page), [])
        self.assertFalse(list(page.rglob("*.mp4")))
        self.assertTrue((project / "original.mp4").exists())
        download = self.root / "received.mp4"
        args = (*self.verification_args(registration), "--playback", "stopped",
                "--original", "share.mp4", "--downloaded", str(download))
        download.write_bytes(b"wrong")
        self.assertEqual(self.cli(*args)[0], 1)
        download.write_bytes(b"fixture payload")
        status, verified = self.cli(*args)
        self.assertEqual(status, 0)
        self.assertEqual(verified["page_verification"]["status"], "pass")

    def test_broken_page_is_not_complete_and_reregistration_rejects_stale_receipt(self):
        registration = self.register()
        args = (*self.verification_args(registration), "--playback", "failed", "--reason", "media decode error")
        status, result = self.cli(*args)
        self.assertEqual(status, 1)
        self.assertEqual(result["page_verification"]["status"], "fail")
        self.assertEqual(result["page_verification"]["reason"], "media decode error")
        self.assertEqual(self.register()["page_verification"]["status"], "pending")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.cli(*args)

    def test_looping_requires_an_explicit_request(self):
        registration = self.register()
        args = (*self.verification_args(registration), "--playback", "looped")
        status, result = self.cli(*args)
        self.assertEqual(status, 1)
        self.assertEqual(result["page_verification"]["status"], "fail")
        download = self.root / "download.mp4"
        download.write_bytes(b"fixture payload")
        status, result = self.cli(*args, "--expect-loop", "--original", "sample.mp4",
                                  "--downloaded", str(download))
        self.assertEqual(status, 0)
        self.assertEqual(result["page_verification"]["muted_playback"], "looped")

    def test_media_check_records_every_video_and_refuses_incomplete_or_foreign_checks(self):
        folder = self.root / "videos/pair"
        folder.mkdir(parents=True)
        digests = {}
        for name in ("a.mp4", "b.mp4"):
            (folder / name).write_bytes(name.encode())
            digests[name] = hashlib.sha256(name.encode()).hexdigest()
        (folder / "gallery.html").write_text('<video src="a.mp4"></video><video src="b.mp4"></video>', encoding="utf-8")
        _, registration = self.cli("register", "--id", "videos/pair", "--title", "Pair", "--entry", "gallery.html",
                                   "--export", "a.mp4", "--export", "b.mp4")
        url = registration["page_verification"]["view_url"]
        source = self.root / "check.json"

        def record(*options, **changes):
            check = {"status": "pass", "url": url, "page_errors": [],
                     "videos": [{"playback": "stopped"}, {"playback": "stopped"}],
                     "downloads": [{"original": n, "link": n, "match": True, "sha256": d} for n, d in digests.items()],
                     "unchecked": {"audio": 0, "iframes": 0, "downloads": ["notes.srt"]}, **changes}
            source.write_text(json.dumps(check), encoding="utf-8")
            status, result = self.cli(*self.verification_args(registration), "--media-check", str(source), *options)
            return status, result["page_verification"]

        status, recorded = record()
        self.assertEqual((status, recorded["status"], recorded["muted_playback"], recorded["videos"]), (0, "pass", "stopped", 2))
        self.assertEqual({row["original"]: row["sha256"] for row in recorded["downloads"]}, digests)
        failures = {
            "a changed download": {"downloads": [{"original": "a.mp4", "link": "a.mp4", "sha256": "0" * 64}]},
            "a failed check": {"status": "fail", "videos": [{"problem": "playback did not start"}], "downloads": []},
            "a page error": {"status": "fail", "page_errors": ["boom"]},
            "an unrequested loop": {"videos": [{"playback": "stopped"}, {"playback": "looped"}]},
        }
        for label, changes in failures.items():
            with self.subTest(label):
                status, recorded = record(**changes)
                self.assertEqual((status, recorded["status"]), (1, "fail"))
                self.assertTrue(recorded["reason"])
        self.assertEqual(record("--expect-loop")[1]["status"], "fail")
        manifest = Path(registration["manifest"])
        before = manifest.read_bytes()
        refusals = {
            "another page": {"url": url + "x"}, "a local file check": {"url": None},
            "an unchecked video": {"unchecked": {"iframes": 0, "downloads": ["b.mp4"]}},
            "an inner frame": {"unchecked": {"iframes": 1, "downloads": []}},
            "no video": {"videos": []}, "no download": {"downloads": []},
        }
        for label, changes in refusals.items():
            with self.subTest(label), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                record(**changes)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            record("--original", "a.mp4")
        for empty in ("{}", "[]", ""):
            source.write_text(empty, encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.cli(*self.verification_args(registration), "--media-check", str(source),
                         "--original", "a.mp4", "--downloaded", str(folder / "a.mp4"))
        self.assertEqual(manifest.read_bytes(), before)

    def test_playback_asset_can_be_verified_even_if_not_a_bundle_export(self):
        ident = "videos/html-player"
        folder = self.root / ident
        folder.mkdir(parents=True)
        page = '<html><head><title>Test</title></head><body><video src="clip.mp4"></video></body></html>'
        html = library.delivery_components()["assemble_delivery_shell"](page, owner="tk-artifacts")
        (folder / "player.html").write_text(html, encoding="utf-8")
        (folder / "source.zip").write_bytes(b"source")
        (folder / "clip.mp4").write_bytes(b"video bytes")
        status, registration = self.cli(
            "register", "--id", ident, "--title", "Test", "--entry", "player.html",
            "--export", "source.zip", "--page-asset", "clip.mp4",
        )
        self.assertEqual(status, 0)
        self.assertEqual(registration["page_verification"]["status"], "pending")
        download = self.root / "download.mp4"
        download.write_bytes(b"video bytes")
        status, verified = self.cli(*self.verification_args(registration), "--playback", "stopped",
                                    "--original", "clip.mp4", "--downloaded", str(download))
        self.assertEqual(status, 0)
        self.assertEqual(verified["page_verification"]["status"], "pass")

    def test_registration_uses_prepared_html_without_html_authoring_package(self):
        ident = "explanations/plain"
        folder = self.root / ident
        folder.mkdir(parents=True)
        payload = b"<html><title>Ready</title><main>Hello</main></html>"
        (folder / "entry.html").write_bytes(payload)
        with patch.object(library, "HTML_CONTROLS", self.root / "absent.py"):
            status, result = self.cli("register", "--id", ident, "--title", "Ready",
                                      "--entry", "entry.html", "--export", "entry.html",
                                      "--review-status", "pass")

        self.assertEqual(status, 0)
        self.assertEqual(result["open_artifacts"]["view_url"], self.url)
        page = Path(self.items[-1]["root"])
        manifest = json.loads(Path(result["manifest"]).read_text())
        self.assertEqual((page / ("files-" + manifest["revision"]) / "entry.html").read_bytes(), payload)

    def test_direct_video_can_use_native_controls_without_html_authoring_package(self):
        with patch.object(library, "HTML_CONTROLS", self.root / "absent.py"):
            result = self.register()

        page = Path(self.items[-1]["root"])
        self.assertIn("<video controls src=", (page / "index.html").read_text())
        self.assertEqual(result["page_verification"]["status"], "pending")

    def test_registration_reports_publish_error_when_legacy_shell_is_invalid(self):
        ident = "explanations/publish-error"
        folder = self.root / ident
        folder.mkdir(parents=True)
        source = folder / "entry.html"
        source.write_text("<html>Ready</html>")
        with patch.object(library, "delivery_components", side_effect=ValueError("invalid shell")), \
             patch.object(self, "oa_call", side_effect=ValueError("registration unavailable")):
            status, result = self.cli("register", "--id", ident, "--title", "Ready",
                                      "--entry", "entry.html", "--export", "entry.html",
                                      "--review-status", "pass")

        self.assertEqual(status, 0)
        self.assertEqual(result["open_artifacts_error"], "registration unavailable")
        self.assertEqual(result["entry"], str(source))
        self.assertTrue(Path(result["manifest"]).is_file())
        self.assertTrue(Path(result["index"]).is_file())

    def test_registration_preserves_publish_error_if_index_assembly_also_fails(self):
        ident = "explanations/index-failure"
        folder = self.root / ident
        folder.mkdir(parents=True)
        source = folder / "entry.html"
        source.write_text("<html>Ready</html>")
        def invalid_shell(*args, **kwargs):
            raise ValueError("missing shell asset")

        with patch.object(library, "delivery_components", return_value={"assemble_delivery_shell": invalid_shell}), \
             patch.object(self, "oa_call", side_effect=ValueError("registration unavailable")):
            status, result = self.cli("register", "--id", ident, "--title", "Ready",
                                      "--entry", "entry.html", "--export", "entry.html",
                                      "--review-status", "pass")

        self.assertEqual(status, 0)
        self.assertEqual(result["open_artifacts_error"], "registration unavailable")
        self.assertEqual(result["local_index_error"], "missing shell asset")
        self.assertEqual(result["entry"], str(source))
        self.assertTrue(Path(result["manifest"]).is_file())

    def test_nonvideo_registration_keeps_its_existing_result(self):
        result = self.register("images/sample", "sample.png")
        self.assertEqual(result["open_artifacts"]["view_url"], self.url)
        self.assertNotIn("page_verification", result)


if __name__ == "__main__":
    unittest.main()
