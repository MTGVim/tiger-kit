import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from generate import build_request, generate, inspect_audio, load_manifest, run_checked


class GenerateTests(unittest.TestCase):
    def test_manifest_is_pinned_to_the_selected_local_model(self):
        manifest = load_manifest()

        self.assertEqual(manifest["model"], "ACE-Step 1.5 2B Turbo Q4_K_M")
        self.assertEqual(manifest["model_revision"], "666ac70204440867d8c01ba4b119cc79c95b370a")
        with self.assertRaises(ValueError):
            load_manifest(b"{}")

    def test_background_music_is_instrumental_with_turbo_defaults(self):
        request = build_request({"kind": "bgm", "caption": "Warm piano for a quiet cafe", "duration": 15})

        self.assertEqual(request["lyrics"], "[Instrumental]")
        self.assertIn("Instrumental only", request["caption"])
        self.assertEqual(request["synth_model"], "acestep-v15-turbo-Q4_K_M.gguf")
        self.assertEqual(request["inference_steps"], 8)
        self.assertNotIn("lm_model", request)

    def test_song_defaults_to_female_lead_and_uses_planner(self):
        request = build_request({"kind": "song", "caption": "Bright Korean pop", "lyrics": "[Verse]\n오늘은 맑아", "duration": 30})

        self.assertIn("Solo female lead", request["caption"])
        self.assertEqual(request["vocal_language"], "ko")
        self.assertEqual(request["lm_model"], "acestep-5Hz-lm-0.6B-Q8_0.gguf")

    def test_explicit_vocal_direction_with_music_caption(self):
        for kind in ("bgm", "song"):
            for voice in ("Male lead vocal", "Female duet", "남성 리드", "여성 듀엣"):
                with self.subTest(kind=kind, voice=voice):
                    request = build_request({
                        "kind": kind, "caption": "Indie rock", "lyrics": "Sing this", "duration": 30,
                        "vocal_description": voice,
                    })
                    self.assertIn(voice, request["caption"])
                    self.assertNotIn("Solo female lead", request["caption"])
                    self.assertIn("lm_model", request)

    def test_rejects_no_vocals_caption_with_vocal_input(self):
        for fields in ({}, {"vocal_description": "Male lead"}, {"vocal_language": "en"}):
            with self.subTest(fields=fields):
                with self.assertRaisesRegex(ValueError, "remove the instrumental direction from caption"):
                    build_request(dict(kind="song", caption="Piano, no vocals", duration=30,
                                       lyrics="Hello", **fields))

    def test_rejects_vocal_caption_with_instrumental_lyrics(self):
        with self.assertRaisesRegex(ValueError, "remove the vocal direction from caption"):
            build_request(dict(kind="bgm", caption="Piano, male lead", duration=30,
                               lyrics="[Instrumental]"))

    def test_accepts_matching_structured_input_and_caption(self):
        data = dict(kind="song", caption="Piano, male lead", duration=30, lyrics="Hello",
                    vocal_description="Male lead", vocal_language="en")
        request = build_request(data)
        self.assertEqual(request["vocal_language"], "en")
        self.assertEqual(request["lyrics"], "Hello")
        self.assertIn("Male lead sings", request["caption"])

        request = build_request(dict(kind="bgm", caption="Piano, no vocals", duration=30,
                                     lyrics="[Instrumental]"))
        self.assertEqual(request["lyrics"], "[Instrumental]")
        self.assertNotIn("lm_model", request)

    def test_caption_only_direction_and_explicit_instrumental(self):
        for kind in ("bgm", "song"):
            with self.subTest(kind=kind):
                data = {"kind": kind, "caption": "Male vocals with guitar", "lyrics": "Sing this", "duration": 30}
                for caption in ("Male vocals with guitar", "Female lead with guitar", "기타와 남성 리드", "기타와 여성 리드"):
                    data["caption"] = caption
                    self.assertEqual(build_request(data)["caption"], caption)
                data.update(caption="Indie rock", lyrics="[Instrumental]")
                request = build_request(data)
                self.assertIn("Instrumental only", request["caption"])
                self.assertNotIn("lm_model", request)
                del data["lyrics"]
                for caption in ("Indie rock, no vocals", "기타와 무보컬"):
                    data["caption"] = caption
                    self.assertEqual(build_request(data)["lyrics"], "[Instrumental]")

    def test_negative_vocal_direction_keeps_defaults(self):
        data = {"kind": "bgm", "caption": "Piano, no vocal chops", "duration": 30}
        request = build_request(data)
        self.assertEqual(request["lyrics"], "[Instrumental]")
        self.assertNotIn("lm_model", request)

        data.update(kind="song", lyrics="Sing this")
        self.assertIn("Solo female lead", build_request(data)["caption"])

    def test_vocal_background_music_requires_lyrics(self):
        with self.assertRaisesRegex(ValueError, "provide non-empty lyrics"):
            build_request({"kind": "bgm", "caption": "Pop", "duration": 30, "vocal_description": "Male lead"})
        with self.assertRaisesRegex(ValueError, "remove vocal_language and vocal_description"):
            build_request({"kind": "bgm", "caption": "Pop", "duration": 30,
                           "lyrics": "[Instrumental]", "vocal_description": "Male lead"})

    def test_rejects_missing_song_lyrics_and_unknown_fields(self):
        with self.assertRaises(ValueError):
            build_request({"kind": "song", "caption": "Pop", "duration": 30})
        with self.assertRaises(ValueError):
            build_request({"kind": "bgm", "caption": "Pop", "duration": 30, "download": True})

    def test_rejects_invalid_duration(self):
        with self.assertRaises(ValueError):
            build_request({"kind": "bgm", "caption": "Pop", "duration": True})

    def test_audio_probe_requires_decodable_pcm_and_positive_duration(self):
        self.assertEqual(
            inspect_audio({"streams": [{"codec_name": "pcm_s16le", "sample_rate": "48000", "channels": 2}], "format": {"format_name": "wav", "duration": "3.2"}}),
            {"codec": "pcm_s16le", "sample_rate": 48000, "channels": 2, "duration_seconds": 3.2},
        )
        with self.assertRaises(ValueError):
            inspect_audio({"streams": [], "format": {"duration": "0"}})

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg and FFprobe")
    def test_only_wav_is_published_and_existing_output_is_preserved(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "input.json"
            source.write_text(json.dumps({"kind": "bgm", "caption": "Piano", "duration": 1}))
            output = root / "output.wav"
            runtime = {"sandbox": root / "sandbox", "synth": root / "synth", "synth_models": root}
            manifest = load_manifest()

            for container in ("wav", "aiff"):
                with self.subTest(container=container):
                    fixture = root / f"fixture.{container}"
                    run_checked(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine", "-t", "0.1",
                                 "-c:a", "pcm_s16le", str(fixture)])

                    def run(command, **kwargs):
                        if command[:2] == ["sandbox-exec", "-f"]:
                            request = Path(command[-1])
                            shutil.copyfile(fixture, request.with_name("request0.wav"))
                            return None
                        return run_checked(command, **kwargs)

                    which = shutil.which
                    with patch("generate.sys.platform", "darwin"), patch("generate.runtime_paths", return_value=(runtime, manifest)), patch(
                        "generate.shutil.which", side_effect=lambda command: "sandbox-exec" if command == "sandbox-exec" else which(command)
                    ), patch("generate.run_checked", side_effect=run):
                        if container == "wav":
                            self.assertEqual(generate(source, output)["wav"]["codec"], "pcm_s16le")
                            self.assertEqual(output.read_bytes(), fixture.read_bytes())
                        else:
                            existing = output.read_bytes()
                            with self.assertRaisesRegex(ValueError, "new .wav"):
                                generate(source, output)
                            self.assertEqual(output.read_bytes(), existing)
                            unpublished = root / "unpublished.wav"
                            with self.assertRaisesRegex(ValueError, "audio container must be WAV"):
                                generate(source, unpublished)
                            self.assertFalse(unpublished.exists())
                            self.assertEqual(output.read_bytes(), existing)

    def test_runtime_output_with_non_utf8_bytes_does_not_abort(self):
        result = run_checked([sys.executable, "-c", "import sys; sys.stdout.buffer.write(bytes([255]))"])

        self.assertEqual(result.stdout, "\ufffd")


if __name__ == "__main__":
    unittest.main()
