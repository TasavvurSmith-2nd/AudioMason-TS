import tempfile
import unittest
import wave
from pathlib import Path

from audiomason.qc import inspect_wav


class AudioQCTests(unittest.TestCase):
    def write_wav(self, path, samples, sample_rate=24000):
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(b"".join(int(v).to_bytes(2, "little", signed=True) for v in samples))

    def test_clean_audio_reports_duration_and_levels(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clean.wav"
            self.write_wav(path, [1000, -1000] * 1200)
            report = inspect_wav(path)
            self.assertTrue(report.passed)
            self.assertEqual(report.sample_rate, 24000)
            self.assertAlmostEqual(report.duration_seconds, 0.1)
            self.assertEqual(report.clipping_samples, 0)

    def test_clipping_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clipped.wav"
            self.write_wav(path, [32767] * 100)
            report = inspect_wav(path)
            self.assertFalse(report.passed)
            self.assertIn("clipping_detected", report.warnings)

    def test_invalid_qc_thresholds_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clean.wav"
            self.write_wav(path, [1000, -1000] * 100)
            with self.assertRaises(ValueError):
                inspect_wav(path, max_clipping_ratio=1.1)
            with self.assertRaises(ValueError):
                inspect_wav(path, max_silence_ratio=-0.1)
            with self.assertRaises(ValueError):
                inspect_wav(path, min_sample_rate=0)

    def test_silence_and_low_sample_rate_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "silent.wav"
            self.write_wav(path, [0] * 100, sample_rate=8000)
            report = inspect_wav(path)
            self.assertFalse(report.passed)
            self.assertIn("mostly_silent", report.warnings)
            self.assertIn("sample_rate_below_minimum", report.warnings)

    def test_qc_rejects_nonfinite_thresholds(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clean.wav"
            self.write_wav(path, [1000, -1000] * 100)
            for kwargs in ({"max_clipping_ratio": float("nan")}, {"max_silence_ratio": float("inf")}, {"min_sample_rate": True}):
                with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                    inspect_wav(path, **kwargs)


    def test_qc_rejects_truncated_pcm_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "truncated.wav"
            self.write_wav(path, [1000, -1000] * 100)
            path.write_bytes(path.read_bytes()[:-20])
            with self.assertRaisesRegex(ValueError, "truncated"):
                inspect_wav(path)


if __name__ == "__main__":
    unittest.main()
