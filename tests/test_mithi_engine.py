import hashlib
import math
from array import array
import tempfile
import unittest
import wave
from pathlib import Path

from src.speechmason_ts.contracts import DeliveryIntent, DialogueLine, VoiceSlot
from src.speechmason_ts.engine import SpeechArtifact, SpeechRequest, validate_speech_artifact
from src.speechmason_ts.mithi_engine import MithiSpeechEngine
from src.speechmason_ts.mithi_adapter import SAMPLE_RATE_HZ


class FakeAdapter:
    engine_id = "mithi-v2-flash-local-cpu"

    def save_wav(self, text, voice, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        # 240 ms of deterministic, non-silent PCM16 at the Mithi contract rate.
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(SAMPLE_RATE_HZ)
            wav.writeframes(b"\x10\x10" * (SAMPLE_RATE_HZ // 4))
        return path


class MithiSpeechEngineTests(unittest.TestCase):
    def line(self, **kwargs):
        line_id = kwargs.pop("line_id", "line-01")
        return DialogueLine(
            line_id=line_id,
            scene_id="scene-01",
            text="नमस्ते, यह परीक्षण है।",
            voice_slot=VoiceSlot.CHARACTER_FEMALE_1,
            start_ms=0,
            voice_profile="vaidehi",
            **kwargs,
        )

    def test_engine_emits_artifact_with_fixed_voice_profile_and_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = MithiSpeechEngine(FakeAdapter(), Path(tmp))
            artifact = engine.synthesize(SpeechRequest(self.line()))
            self.assertEqual(artifact.voice_profile, "vaidehi")
            self.assertEqual(artifact.sample_rate_hz, SAMPLE_RATE_HZ)
            self.assertEqual(artifact.duration_ms, 250)
            self.assertEqual(artifact.voice_slot, VoiceSlot.CHARACTER_FEMALE_1)
            self.assertEqual(artifact.line_id, "line-01")
            self.assertEqual(artifact.scene_id, "scene-01")
            self.assertEqual(artifact.start_ms, 0)
            self.assertEqual(artifact.applied_controls, frozenset())

    def test_output_hash_is_recorded_and_tampering_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = MithiSpeechEngine(FakeAdapter(), Path(tmp))
            request = SpeechRequest(self.line())
            artifact = engine.synthesize(request)
            expected = hashlib.sha256(artifact.path.read_bytes()).hexdigest()
            self.assertEqual(artifact.output_sha256, expected)
            with artifact.path.open("ab") as handle:
                handle.write(b"tamper")
            with self.assertRaisesRegex(ValueError, "output SHA-256"):
                validate_speech_artifact(request, artifact, engine.capabilities)

    def test_script_pauses_and_fades_are_applied_to_pcm(self):
        with tempfile.TemporaryDirectory() as tmp:
            line = self.line(delivery=DeliveryIntent(
                pause_before_ms=100, pause_after_ms=150,
                fade_in_ms=40, fade_out_ms=40,
            ))
            engine = MithiSpeechEngine(FakeAdapter(), Path(tmp))
            artifact = engine.synthesize(SpeechRequest(line))
            self.assertEqual(
                artifact.applied_controls,
                frozenset({"script_pauses", "fade_in", "fade_out"}),
            )
            self.assertEqual(artifact.duration_ms, 500)
            with wave.open(str(artifact.path), "rb") as wav:
                frames = wav.readframes(wav.getnframes())
            self.assertEqual(frames[:SAMPLE_RATE_HZ // 10 * 2], b"\x00" * (SAMPLE_RATE_HZ // 10 * 2))
            self.assertEqual(frames[-SAMPLE_RATE_HZ * 150 // 1000 * 2:], b"\x00" * (SAMPLE_RATE_HZ * 150 // 1000 * 2))

    def test_expression_mapping_remains_pending_but_script_pacing_is_applied(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = MithiSpeechEngine(FakeAdapter(), Path(tmp))
            calm = self.line(delivery=DeliveryIntent(character_tone="calm"))
            with self.assertRaisesRegex(ValueError, "does not support"):
                engine.synthesize(SpeechRequest(calm))

            slow = self.line(
                line_id="line-slow",
                delivery=DeliveryIntent(pacing="slow"),
            )
            fast = self.line(
                line_id="line-fast",
                delivery=DeliveryIntent(pacing="fast"),
            )
            slow_artifact = engine.synthesize(SpeechRequest(slow))
            fast_artifact = engine.synthesize(SpeechRequest(fast))
            self.assertGreater(slow_artifact.duration_ms, 250)
            self.assertLess(fast_artifact.duration_ms, 250)
            self.assertIn("pacing", slow_artifact.applied_controls)
            self.assertIn("pacing", fast_artifact.applied_controls)

    def test_wsola_pacing_preserves_tone_pitch_while_changing_duration(self):
        samples = array(
            "h",
            (round(12000 * math.sin(2 * math.pi * 440 * i / SAMPLE_RATE_HZ))
             for i in range(SAMPLE_RATE_HZ // 2)),
        )
        for speed in (0.92, 1.08):
            stretched = MithiSpeechEngine._wsola_time_stretch(samples, speed)
            self.assertAlmostEqual(len(stretched), round(len(samples) / speed), delta=0)
            margin = SAMPLE_RATE_HZ // 50
            start, end = margin, len(stretched) - margin
            crossings = sum(
                (stretched[i - 1] < 0 <= stretched[i])
                or (stretched[i - 1] >= 0 > stretched[i])
                for i in range(start + 1, end)
            )
            measured_hz = crossings / (2 * ((end - start) / SAMPLE_RATE_HZ))
            self.assertAlmostEqual(measured_hz, 440, delta=5)

    def test_engine_rejects_non_mono_or_non_pcm16_adapter_output(self):
        class WrongFormatAdapter(FakeAdapter):
            def save_wav(self, text, voice, path):
                path = Path(path)
                with wave.open(str(path), "wb") as wav:
                    wav.setnchannels(2)
                    wav.setsampwidth(2)
                    wav.setframerate(SAMPLE_RATE_HZ)
                    wav.writeframes(b"\\x10\\x10\\x10\\x10" * (SAMPLE_RATE_HZ // 4))
                return path

        with tempfile.TemporaryDirectory() as tmp:
            engine = MithiSpeechEngine(WrongFormatAdapter(), Path(tmp))
            with self.assertRaisesRegex(RuntimeError, "mono PCM16"):
                engine.synthesize(SpeechRequest(self.line()))
            self.assertEqual(list(Path(tmp).glob("*.wav")), [])

    def test_engine_rejects_unsupported_sample_rate_and_flac(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = MithiSpeechEngine(FakeAdapter(), Path(tmp))
            with self.assertRaisesRegex(ValueError, "fixed at 24000"):
                engine.synthesize(SpeechRequest(self.line(), sample_rate_hz=48000))
            with self.assertRaisesRegex(ValueError, "WAV only"):
                engine.synthesize(SpeechRequest(self.line(), output_format="flac"))

    def test_engine_requires_fixed_voice_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = MithiSpeechEngine(FakeAdapter(), Path(tmp))
            line = DialogueLine(
                line_id="line-02", scene_id="scene-01", text="नमस्ते।",
                voice_slot=VoiceSlot.CHARACTER_FEMALE_1, start_ms=0,
            )
            with self.assertRaisesRegex(ValueError, "explicit fixed Mithi voice_profile"):
                engine.synthesize(SpeechRequest(line))

    def test_generic_artifact_validator_checks_pcm_wav_metadata_even_with_valid_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stereo.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(2)
                wav.setsampwidth(2)
                wav.setframerate(SAMPLE_RATE_HZ)
                wav.writeframes(b"\\x01\\x00\\x01\\x00" * (SAMPLE_RATE_HZ // 4))
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            line = self.line()
            request = SpeechRequest(line)
            artifact = SpeechArtifact(
                path=path, engine_id="mithi-v2-flash-local-cpu",
                voice_slot=line.voice_slot, line_id=line.line_id, scene_id=line.scene_id,
                start_ms=line.start_ms, source_text_sha256=__import__(
                    "src.speechmason_ts.contracts", fromlist=["dialogue_sha256"]
                ).dialogue_sha256(line.text),
                sample_rate_hz=SAMPLE_RATE_HZ, duration_ms=250,
                applied_controls=frozenset(), output_sha256=digest,
                voice_profile=line.voice_profile,
            )
            with self.assertRaisesRegex(ValueError, "mono PCM16"):
                validate_speech_artifact(request, artifact, MithiSpeechEngine(FakeAdapter(), Path(tmp)).capabilities)


if __name__ == "__main__":
    unittest.main()
