import tempfile
import unittest
import wave
from pathlib import Path

from audiomason.contracts import SpeechLineRequest
from audiomason.tts import (
    CANDIDATE_CAPABILITIES, CommandTTSAdapter, _inspect_output,
    laghu_tts, mithi_tiny, tiny_voca_indic,
)


class TTSAdapterContractTests(unittest.TestCase):
    def test_all_five_candidates_are_registered_as_voice_only(self):
        self.assertEqual(set(CANDIDATE_CAPABILITIES), {
            "indic-tiny-tts-hindi", "laghu-tts-7m-hindi", "maya2-native",
            "tiny-voca-indic-30m", "mithi-tiny",
        })
        self.assertTrue(all(item["language"] == "hi" for item in CANDIDATE_CAPABILITIES.values()))

    def test_candidate_voice_counts_are_not_misrepresented_as_six(self):
        self.assertEqual(len(CANDIDATE_CAPABILITIES["mithi-tiny"]["voices"]), 2)
        self.assertEqual(len(CANDIDATE_CAPABILITIES["tiny-voca-indic-30m"]["voices"]), 1)

    def test_model_cli_adapters_expose_only_actual_documented_voices(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(mithi_tiny(root).available_voices(), ("satvik", "charvi"))
            self.assertEqual(laghu_tts(root).available_voices(), ("male", "female"))
            self.assertEqual(tiny_voca_indic(root).available_voices(), ("hi",))

    def test_maya_exposes_verified_native_voice_roster(self):
        from audiomason.tts import maya2_native
        adapter = maya2_native()
        self.assertIn("Ritvik", adapter.available_voices())
        self.assertIn("Malini", adapter.available_voices())
        self.assertEqual(len(adapter.available_voices()), 20)

    def test_tiny_voca_uses_hindi_language_code_not_gender_as_voice(self):
        with tempfile.TemporaryDirectory() as root:
            adapter = tiny_voca_indic(root)
            self.assertEqual(adapter.available_voices(), ("hi",))
            argv = adapter.argv_builder("python", Path(root), Path("line.txt"), Path("out.wav"), "hi", "क़रीब")
            self.assertEqual(argv[3:5], ["--voice", "hi"])
            self.assertIn("क़रीब", argv)

    def test_laghu_cli_matches_upstream_text_file_interface(self):
        with tempfile.TemporaryDirectory() as root:
            adapter = laghu_tts(root)
            argv = adapter.argv_builder("python", Path(root), Path("line.txt"), Path("out.wav"), "female", "नमस्ते")
            self.assertEqual(argv[1], "speak.py")
            self.assertIn("--text-file", argv)
            self.assertIn("--voice", argv)
            self.assertIn("female", argv)

    def test_mithi_cli_matches_upstream_cpu_interface(self):
        with tempfile.TemporaryDirectory() as root:
            adapter = mithi_tiny(root, threads=2)
            argv = adapter.argv_builder("python", Path(root), Path("line.txt"), Path("out.wav"), "charvi", "नमस्ते")
            self.assertEqual(argv[1], "run.py")
            self.assertIn("--device", argv)
            self.assertIn("cpu", argv)
            self.assertIn("--lang", argv)
            self.assertIn("hi", argv)
            self.assertIn("--voice", argv)
            self.assertIn("charvi", argv)

    def test_output_validator_rejects_missing_file(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(RuntimeError):
                _inspect_output("test", "female", Path(root) / "missing.wav")

    def test_output_validator_reads_pcm_wav(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "voice.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(24000)
                wav.writeframes(b"\x01\x00" * 2400)
            result = _inspect_output("test", "female", path)
            self.assertEqual(result.sample_rate, 24000)
            self.assertAlmostEqual(result.duration_seconds, 0.1)

    def test_output_validator_rejects_32_bit_pcm_until_mixer_supports_it(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "voice-32bit.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(4)
                wav.setframerate(24000)
                wav.writeframes(bytes(400))
            with self.assertRaisesRegex(RuntimeError, "16-bit PCM"):
                _inspect_output("test", "female", path)

    def test_output_validator_rejects_truncated_wav(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "truncated.wav"
            path.write_bytes(b"RIFF")
            with self.assertRaises(RuntimeError):
                _inspect_output("test", "female", path)

    def test_request_text_is_devanagari_and_preserved(self):
        request = SpeechLineRequest("line-1", "क़रीब एक फ़रिश्ता खड़ा था।", "narrator-male")
        self.assertEqual(request.text, "क़रीब एक फ़रिश्ता खड़ा था।")


if __name__ == "__main__":
    unittest.main()
