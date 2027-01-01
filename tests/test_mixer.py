import tempfile
import unittest
import wave
from pathlib import Path

from audiomason.mixer import AudioClip, mix_timeline


def make_tone(path: Path, value: int, count: int = 2400):
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24000)
        wav.writeframes(b"".join(int(value).to_bytes(2, "little", signed=True) for _ in range(count)))


class MixerTests(unittest.TestCase):
    def test_aligns_clips_and_writes_master(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tone(root / "voice.wav", 10000)
            make_tone(root / "bgm.wav", 4000)
            output = mix_timeline([
                AudioClip(root / "voice.wav", start_ms=0, gain=1.0, track="voice"),
                AudioClip(root / "bgm.wav", start_ms=500, gain=0.2, track="bgm"),
            ], root / "master.wav", duration_ms=1500)
            with wave.open(str(output), "rb") as wav:
                self.assertEqual(wav.getnframes(), 36000)
                self.assertEqual(wav.getframerate(), 24000)

    def test_voice_priority_ducks_bgm_during_dialogue(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tone(root / "voice.wav", 10000, count=2400)
            make_tone(root / "bgm.wav", 10000, count=2400)
            out = mix_timeline([
                AudioClip(root / "voice.wav", track="voice"),
                AudioClip(root / "bgm.wav", track="bgm"),
            ], root / "ducked.wav", bgm_duck_gain=0.2)
            with wave.open(str(out), "rb") as wav:
                import array
                pcm = array.array("h")
                pcm.frombytes(wav.readframes(wav.getnframes()))
                self.assertLess(max(pcm), 15000)

    def test_rejects_invalid_duck_gain(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tone(root / "voice.wav", 1000)
            with self.assertRaises(ValueError):
                mix_timeline([AudioClip(root / "voice.wav")], root / "out.wav",
                             bgm_duck_gain=1.5)

    def test_rejects_truncated_pcm_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "truncated.wav"
            make_tone(path, 1000)
            path.write_bytes(path.read_bytes()[:-2])
            with self.assertRaisesRegex(ValueError, "payload is truncated"):
                mix_timeline([AudioClip(path)], root / "out.wav")

    def test_rejects_empty_pcm_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "empty.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(24000)
                wav.writeframes(b"")
            with self.assertRaisesRegex(ValueError, "at least one frame"):
                mix_timeline([AudioClip(path)], root / "out.wav")

    def test_rejects_incompatible_sample_rates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tone(root / "a.wav", 1000)
            make_tone(root / "b.wav", 1000)
            with self.assertRaises(ValueError):
                mix_timeline([AudioClip(root / "a.wav"), AudioClip(root / "b.wav")],
                             root / "out.wav", sample_rate=44100)

    def test_rejects_invalid_peak_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tone(root / "voice.wav", 1000)
            for peak_limit in (0, -0.1, 1.01):
                with self.subTest(peak_limit=peak_limit):
                    with self.assertRaises(ValueError):
                        mix_timeline([AudioClip(root / "voice.wav")], root / "out.wav",
                                     peak_limit=peak_limit)

    def test_rejects_non_positive_target_sample_rate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tone(root / "voice.wav", 1000)
            with self.assertRaises(ValueError):
                mix_timeline([AudioClip(root / "voice.wav")],
                             root / "out.wav", sample_rate=0)

    def test_requires_at_least_one_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                mix_timeline([], Path(tmp) / "empty.wav")

    def test_audio_clip_rejects_non_finite_gain_and_invalid_timing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tone.wav"
            make_tone(path, 1000)
            for gain in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(gain=gain):
                    with self.assertRaises(ValueError):
                        AudioClip(path, gain=gain)
            with self.assertRaisesRegex(ValueError, "start_ms"):
                AudioClip(path, start_ms=-1)
            with self.assertRaisesRegex(ValueError, "fade durations"):
                AudioClip(path, fade_in_ms=-1)

    def test_audio_clip_rejects_bool_and_non_numeric_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tone.wav"
            make_tone(path, 1000)
            for kwargs in (
                {"start_ms": True}, {"fade_in_ms": True},
                {"fade_out_ms": 1.5}, {"gain": True}, {"gain": "0.5"},
            ):
                with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                    AudioClip(path, **kwargs)

    def test_mixer_rejects_non_finite_gain_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tone(root / "voice.wav", 1000)
            for kwargs in (
                {"peak_limit": float("nan")},
                {"bgm_duck_gain": float("inf")},
            ):
                with self.subTest(kwargs=kwargs):
                    with self.assertRaises(ValueError):
                        mix_timeline([AudioClip(root / "voice.wav")], root / "out.wav", **kwargs)

    def test_mixer_rejects_non_integer_duration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tone(root / "voice.wav", 1000)
            for duration in (1.5, True):
                with self.subTest(duration=duration), self.assertRaisesRegex(ValueError, "duration_ms"):
                    mix_timeline([AudioClip(root / "voice.wav")], root / "out.wav", duration_ms=duration)

    def test_mixer_rejects_boolean_numeric_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tone(root / "voice.wav", 1000)
            for kwargs in (
                {"sample_rate": True}, {"peak_limit": True}, {"bgm_duck_gain": False},
            ):
                with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                    mix_timeline([AudioClip(root / "voice.wav")], root / "out.wav", **kwargs)


    def test_ducking_uses_merged_overlapping_voice_intervals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tone(root / "voice_a.wav", 1, count=2400)
            make_tone(root / "voice_b.wav", 1, count=2400)
            make_tone(root / "bgm.wav", 10000, count=12000)
            output = mix_timeline([
                AudioClip(root / "voice_a.wav", start_ms=100, track="voice"),
                AudioClip(root / "voice_b.wav", start_ms=150, track="voice"),
                AudioClip(root / "bgm.wav", track="bgm"),
            ], root / "merged-duck.wav", bgm_duck_gain=0.2)
            with wave.open(str(output), "rb") as wav:
                import array
                pcm = array.array("h")
                pcm.frombytes(wav.readframes(wav.getnframes()))
            self.assertAlmostEqual(pcm[0], 10000, delta=2)
            self.assertAlmostEqual(pcm[2400], 2000, delta=2)
            self.assertAlmostEqual(pcm[4800], 2000, delta=2)
            self.assertAlmostEqual(pcm[7200], 10000, delta=2)

    def test_non_voice_tracks_do_not_trigger_bgm_ducking(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tone(root / "sfx.wav", 1, count=2400)
            make_tone(root / "bgm.wav", 10000, count=2400)
            output = mix_timeline([
                AudioClip(root / "sfx.wav", track="sfx"),
                AudioClip(root / "bgm.wav", track="bgm"),
            ], root / "sfx-no-duck.wav", bgm_duck_gain=0.1)
            with wave.open(str(output), "rb") as wav:
                import array
                pcm = array.array("h")
                pcm.frombytes(wav.readframes(wav.getnframes()))
            self.assertAlmostEqual(pcm[0], 10000, delta=2)


if __name__ == "__main__":
    unittest.main()
