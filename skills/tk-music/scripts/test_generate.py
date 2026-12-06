import unittest
import sys

from generate import build_request, inspect_audio, load_manifest, run_checked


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

    def test_explicit_vocal_direction_wins(self):
        request = build_request({
            "kind": "song", "caption": "Indie rock", "lyrics": "Sing this", "duration": 30,
            "vocal_description": "Male lead vocal",
        })

        self.assertIn("Male lead vocal", request["caption"])
        self.assertNotIn("Solo female lead", request["caption"])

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
            inspect_audio({"streams": [{"codec_name": "pcm_s16le", "sample_rate": "48000", "channels": 2}], "format": {"duration": "3.2"}}),
            {"codec": "pcm_s16le", "sample_rate": 48000, "channels": 2, "duration_seconds": 3.2},
        )
        with self.assertRaises(ValueError):
            inspect_audio({"streams": [], "format": {"duration": "0"}})

    def test_runtime_output_with_non_utf8_bytes_does_not_abort(self):
        result = run_checked([sys.executable, "-c", "import sys; sys.stdout.buffer.write(bytes([255]))"])

        self.assertEqual(result.stdout, "\ufffd")


if __name__ == "__main__":
    unittest.main()
