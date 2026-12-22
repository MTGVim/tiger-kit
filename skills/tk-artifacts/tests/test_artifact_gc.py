import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/artifact_library.py"
SPEC = importlib.util.spec_from_file_location("artifact_gc_library", SCRIPT)
library = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(library)


@unittest.skipUnless(shutil.which("open-artifacts"), "Open Artifacts CLI is required")
class ArtifactGCTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="tigerkit-gc-test-")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.root = self.home / ".tigerkit/artifacts"
        self.oa_home = self.home / "oa"
        self.env = {
            key: value for key, value in os.environ.items()
            if not key.startswith(("OPEN_ARTIFACTS_", "OPEN_ARTIFACT_", "CODEX_THREAD_ID"))
        }
        self.env.update(HOME=str(self.home), OPEN_ARTIFACTS_HOME=str(self.oa_home),
                        OPEN_ARTIFACTS_HOME_WORKSPACE=str(self.home), OPEN_ARTIFACTS_PORT="0")
        self.assertEqual(self.run_cli("open-artifacts", "home").stdout.strip(), str(self.oa_home))
        self.addCleanup(self.run_cli, "open-artifacts", "daemon", "stop", check=False)

    def run_cli(self, *args, check=True):
        return subprocess.run(args, env=self.env, cwd=self.home, text=True, capture_output=True,
                              timeout=45, check=check)

    def cli(self, *args, code=0):
        result = self.run_cli(sys.executable, str(SCRIPT), *args, check=False)
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        return json.loads(result.stdout) if result.stdout else result.stderr

    def oa(self, action, **args):
        return json.loads(self.run_cli("open-artifacts", "artifact", json.dumps(
            {"action": action, **args})).stdout)

    def register(self, name):
        ident = f"documents/{name}"
        folder = self.root / ident
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "page.html").write_text(f"<h1>{name}</h1>", encoding="utf-8")
        result = self.cli("register", "--id", ident, "--title", name, "--entry", "page.html",
                          "--export", "page.html")
        self.assertIn("open_artifacts", result)
        self.assertNotIn("gc_protection_reason", result)
        return folder, result["open_artifacts"]["url"]

    def request(self, path, action, folder):
        manifest = json.loads((folder / "artifact.json").read_bytes())
        path.write_text(json.dumps({"version": 1, "action": action, "items": [
            {"id": manifest["id"], "revision": manifest["revision"]}]}), encoding="utf-8")
        return str(path)

    def test_gc_reports_missing_published_videos_without_planning_cleanup(self):
        page = self.root / ".open-artifacts/legacy-page"
        player = page / "files-revision/index.html"
        player.parent.mkdir(parents=True)
        (page / "index.html").write_text('<iframe src="files-revision/index.html"></iframe>')
        player.write_text(
            '<video data-media-src="lost%20video.mp4?rev=1"><source src="present.webm"></video>'
            '<script id="fp-data" type="application/json">{"video_url":"playback.mp4"}</script>'
            '<a href="lost%20video.mp4" download>Download</a>'
            '<a href="https://example.org/remote.mp4">Remote</a>'
            '<a href="../../outside.mp4">Outside</a>'
        )
        video = player.with_name("lost video.mp4")
        video.write_bytes(b"video")
        playback = player.with_name("playback.mp4")
        playback.write_bytes(b"video")
        player.with_name("present.webm").write_bytes(b"video")
        published = self.oa("publish", title="Legacy video", type_url="open-artifacts://type/page",
                            folder=str(page), open="never")
        self.assertEqual(self.cli("gc")["missing_video_pages"], [])

        video.unlink()
        playback.unlink()
        plan = self.cli("gc")
        self.assertEqual(plan["missing_video_page_count"], 1)
        self.assertEqual(plan["missing_video_pages"], [{
            "title": "Legacy video", "view_url": published["view_url"],
            "missing_files": ["files-revision/lost video.mp4", "files-revision/playback.mp4"],
        }])
        self.assertEqual(plan["counts"]["protected"], 1)
        self.assertEqual(plan["items"], [])
        self.assertEqual(plan["estimated_reclaim_bytes"], 0)
        self.assertNotIn("plan_id", plan)

    def test_both_directions_normal_external_zip_restore_and_idempotence(self):
        original, local_url = self.register("local-orphan")
        lost, oa_url = self.register("oa-orphan")
        normal, normal_url = self.register("normal")
        self.assertEqual(self.register("normal")[1], normal_url)
        external = self.home / "external"
        external.mkdir()
        (external / "index.html").write_text("<h1>External</h1>", encoding="utf-8")
        external_url = self.oa("publish", title="oa-orphan", type_url="open-artifacts://type/page",
                               folder=str(external), open="never")["url"]

        self.oa("delete", url=local_url)
        shutil.rmtree(lost)
        plan = self.cli("gc")
        self.assertEqual(plan["counts"], dict(normal=1, local_orphans=1, oa_orphans=1, protected=0))
        expected = {item["url"]: item["reclaim_bytes"] for item in plan["items"]}
        self.assertEqual(expected[local_url], 0)
        self.assertGreater(expected[oa_url], 0)
        self.assertEqual(self.cli("gc")["plan_id"], plan["plan_id"])

        result = self.cli("gc", "--apply", plan["plan_id"], "--confirm")
        self.assertEqual(len(result["succeeded"]), 2)
        self.assertEqual(result["reclaimed_bytes"], expected[oa_url])
        self.assertFalse(original.exists())
        trashed = self.root / ".trash/documents/local-orphan"
        self.assertTrue((trashed / "page.html").is_file())
        self.assertTrue((external / "index.html").is_file())
        self.assertEqual({row["url"] for row in self.oa("list", scope="all")["artifacts"]},
                         {normal_url, external_url})
        self.assertEqual(self.cli("gc")["items"], [])
        again = self.cli("gc", "--apply", plan["plan_id"], "--confirm")
        self.assertTrue(all(item["status"] == "already_processed" for item in again["succeeded"]))

        request = self.home / "request.json"
        restore = self.request(request, "restore", trashed)
        self.cli("apply", restore, "--confirm")
        self.assertTrue((original / "page.html").is_file())
        export = self.request(request, "export", normal)
        with zipfile.ZipFile(self.cli("apply", export)["export"]) as archive:
            self.assertEqual(archive.namelist(), ["documents/normal/page.html"])
            self.assertIsNone(archive.testzip())

    def test_protection_and_stale_approval(self):
        original, local_url = self.register("local-orphan")
        self.oa("delete", url=local_url)
        lost, oa_url = self.register("oa-orphan")
        shutil.rmtree(lost)
        older, old_url = self.register("without-proof")
        (library.page_directory(self.root, "documents/without-proof") / library.GC_RECEIPT).unlink()
        shutil.rmtree(older)
        incomplete = self.root / "documents/in-progress"
        incomplete.mkdir()
        failed, _ = self.register("failed")
        manifest = failed / "artifact.json"
        data = json.loads(manifest.read_bytes())
        data.pop("open_artifacts")
        manifest.write_text(json.dumps(data), encoding="utf-8")
        trashed, _ = self.register("trash-with-registry")
        self.cli("apply", self.request(self.home / "request.json", "trash", trashed), "--confirm")

        plan = self.cli("gc")
        self.assertEqual({item["url"] for item in plan["items"]}, {local_url, oa_url})
        self.assertGreaterEqual(plan["counts"]["protected"], 4)
        groups = {group["reason"]: group for group in plan["protected"]}
        self.assertEqual(sum(group["count"] for group in groups.values()), plan["counts"]["protected"])
        self.assertIn(["documents/failed", "failed"], groups["production or registration not confirmed"]["items"])
        self.assertEqual(groups["not a regular unshared file: artifact.json"]["items"], [["documents/in-progress"]])
        (original / "new.txt").write_text("changed after approval", encoding="utf-8")
        lost.symlink_to(self.home, target_is_directory=True)
        new, new_url = self.register("new-orphan")
        shutil.rmtree(new)
        result = self.cli("gc", "--apply", plan["plan_id"], "--confirm", code=1)
        self.assertEqual({item["url"] for item in result["failed"]}, {local_url, oa_url})
        self.assertFalse(result["succeeded"])
        self.assertTrue(original.is_dir())
        self.assertTrue(lost.is_symlink())
        self.assertTrue({oa_url, new_url, old_url} <=
                        {row["url"] for row in self.oa("list", scope="all")["artifacts"]})

    def test_external_page_at_reserved_path_and_unverified_video_are_protected(self):
        page = library.page_directory(self.root, "documents/external")
        page.mkdir(parents=True)
        (page / "index.html").write_text("<h1>External</h1>", encoding="utf-8")
        external = self.oa("publish", title="external", type_url="open-artifacts://type/page",
                           folder=str(page), open="never")["url"]
        for _ in range(2):
            folder = self.root / "documents/external"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "page.html").write_text("<h1>Local original</h1>", encoding="utf-8")
            registration = self.cli("register", "--id", "documents/external", "--title", "external",
                                    "--entry", "page.html", "--export", "page.html")
            self.assertEqual(registration["open_artifacts"]["url"], external)
            self.assertIn("gc_protection_reason", registration)
        shutil.rmtree(folder)

        video = self.root / "videos/unverified"
        video.mkdir(parents=True)
        (video / "video.mp4").write_bytes(b"fixture")
        registration = self.cli("register", "--id", "videos/unverified", "--title", "video",
                                "--entry", "video.mp4", "--export", "video.mp4")
        self.assertEqual(registration["page_verification"]["status"], "pending")
        shutil.rmtree(video)
        explanation = self.root / "explanations/unverified"
        explanation.mkdir(parents=True)
        (explanation / "page.html").write_text("<h1>Awaiting review</h1>", encoding="utf-8")
        self.cli("register", "--id", "explanations/unverified", "--title", "explanation",
                 "--entry", "page.html", "--export", "page.html",
                 "--review-status", "unverifiable", "--review-reason", "fixture")
        shutil.rmtree(explanation)

        plan = self.cli("gc")
        self.assertEqual(plan["items"], [])
        self.assertEqual(plan["counts"]["protected"], 3)

    def test_modified_original_incomplete_manifest_and_shared_source_are_protected(self):
        edited, edited_url = self.register("edited")
        (edited / "draft.txt").write_bytes(b"still working")
        self.oa("delete", url=edited_url)

        malformed = self.root / "documents/malformed"
        malformed.mkdir()
        (malformed / "artifact.json").write_text("[]", encoding="utf-8")

        shared, shared_url = self.register("shared")
        self.oa("delete", url=shared_url)
        alias = shared.with_name(shared.name.upper())
        if not alias.exists():
            alias = self.home / "shared-alias"
            alias.symlink_to(shared, target_is_directory=True)
        rows = [{"url": "open-artifacts://artifact/art_external", "root": str(alias)}]
        self.assertTrue(library.related_oa_root(rows, shared, shared_url))
        with patch.dict(os.environ, self.env, clear=True):
            oa_rows = library.oa_inventory(strict=True)
            rows += [{"url": f"open-artifacts://artifact/art_{name}", "type": "page", "title": name,
                      "root": str(self.root / ".open-artifacts/twice")} for name in ("one", "two")]
            with patch.object(library, "gc_oa_inventory", return_value=[*oa_rows, *rows]):
                plan = library.gc_command(self.root, None, False)

        self.assertEqual(plan["items"], [])
        self.assertEqual(plan["counts"]["protected"], 5)
        self.assertIn([[".open-artifacts/twice", "one"], [".open-artifacts/twice", "two"]],
                      [group["items"] for group in plan["protected"]])
        self.assertTrue(all(path.is_dir() for path in (edited, malformed, shared)))

    def test_oa_outage_during_application_stops_remaining_items(self):
        first, first_url = self.register("first")
        second, second_url = self.register("second")
        self.oa("delete", url=first_url)
        self.oa("delete", url=second_url)
        plan = self.cli("gc")
        failure = library.OAInspectionError("fixture OA outage after preview")
        with patch.dict(os.environ, self.env, clear=True), patch.object(
                library, "gc_oa_inventory", side_effect=[[], failure, []]) as inspection:
            result = library.gc_command(self.root, plan["plan_id"], True)
        self.assertEqual(inspection.call_count, 2)
        self.assertEqual(len(result["failed"]), 2)
        self.assertEqual(result["succeeded"], [])
        self.assertTrue(first.exists() and second.exists())

    def test_original_edit_during_oa_confirmation_blocks_move(self):
        source, url = self.register("changing")
        self.oa("delete", url=url)
        plan = self.cli("gc")

        def change_source(_url):
            (source / "page.html").write_text("<h1>Edited while checking OA</h1>", encoding="utf-8")

        with patch.dict(os.environ, self.env, clear=True), patch.object(
                library, "confirm_inactive_registration", side_effect=change_source):
            result = library.gc_command(self.root, plan["plan_id"], True)
        self.assertEqual(result["failed"][0]["url"], url)
        self.assertEqual(result["succeeded"], [])
        self.assertIn("Edited while checking OA", (source / "page.html").read_text(encoding="utf-8"))
        self.assertFalse((self.root / ".trash/documents/changing").exists())

    def test_original_restored_during_unregistration_preserves_copy(self):
        lost, url = self.register("reappearing")
        shutil.rmtree(lost)
        copy = library.page_directory(self.root, "documents/reappearing")
        plan = self.cli("gc")
        call = library.oa_call

        def restore_during_delete(action, **args):
            result = call(action, **args)
            if action == "delete":
                lost.mkdir()
                (lost / "page.html").write_text("<h1>Recreated</h1>", encoding="utf-8")
            return result

        with patch.dict(os.environ, self.env, clear=True), patch.object(
                library, "oa_call", side_effect=restore_during_delete):
            result = library.gc_command(self.root, plan["plan_id"], True)
        self.assertEqual(result["failed"][0]["url"], url)
        self.assertTrue(result["failed"][0]["unregistered"])
        self.assertTrue(copy.is_dir())
        self.assertTrue(lost.is_dir())

    def test_retry_after_copy_removal_fails(self):
        lost, url = self.register("retry")
        shutil.rmtree(lost)
        with patch.dict(os.environ, self.env, clear=True), patch.object(library.shutil, "rmtree") as remove:
            plan = library.gc_command(self.root, None, False)
            remove.avoids_symlink_attacks = True
            remove.side_effect = OSError("fixture failed during copy removal")
            failed = library.gc_command(self.root, plan["plan_id"], True)
        self.assertEqual(failed["failed"][0]["url"], url)
        self.assertTrue(failed["failed"][0]["unregistered"])
        retried = self.cli("gc", "--apply", plan["plan_id"], "--confirm")
        self.assertEqual(retried["succeeded"][0]["url"], url)
        self.assertGreater(retried["reclaimed_bytes"], 0)


class InventoryValidationTests(unittest.TestCase):
    def test_inventory_errors_fail_closed(self):
        for response in ({"artifacts": []}, {"artifacts": [], "total": 1},
                         {"artifacts": [], "total": 2, "next_cursor": "2"}):
            with self.subTest(response=response), patch.object(library, "oa_call", return_value=response):
                with self.assertRaises(ValueError):
                    library.oa_inventory(strict=True)
        with patch.object(library, "oa_call", side_effect=subprocess.TimeoutExpired("artifact", 30)):
            with self.assertRaises(subprocess.TimeoutExpired):
                library.oa_inventory(strict=True)


if __name__ == "__main__":
    unittest.main()
