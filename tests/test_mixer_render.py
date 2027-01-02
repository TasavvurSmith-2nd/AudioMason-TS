"""Real PCM mixer, ducking, provenance and master-QC tests."""
import hashlib
import math
from pathlib import Path
import struct
import tempfile
import unittest
import wave

from src.speechmason_ts.mixing import (
    DuckingPolicy,
    MixPlan,
    MixTrack,
)
from src.speechmason_ts.mixer import (
    approve_master_after_listening,
    render_mix,
)


RATE = 24000


def write_tone(path: Path, duration_ms: int, amplitude: int, frequency: float = 440.0):
    frames = round(duration_ms * RATE / 1000)
    payload = bytearray()
    for index in range(frames):
        sample = round(amplitude * math.sin(2 * math.pi * frequency * index / RATE))
        payload.extend(struct.pack("<h", sample))
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(RATE)
        output.writeframes(payload)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def track(track_id, kind, path, digest, duration_ms, *, start_ms=0, pan=0.0):
    return MixTrack(
        track_id=track_id,
        scene_id="scene-01",
        kind=kind,
        source_repository=f"{kind.title()}Mason-TS",
        asset_path=path.resolve(),
        source_sha256=digest,
        start_ms=start_ms,
        duration_ms=duration_ms,
        pan=pan,
        duck_under_speech=(kind == "bgm"),
    )


class LocalPcmMixerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_renders_stereo_pcm16_master_and_requires_listening_approval(self):
        speech = self.root / "speech.wav"
        sfx = self.root / "sfx.wav"
        bgm = self.root / "bgm.wav"
        speech_hash = write_tone(speech, 400, 9000)
        sfx_hash = write_tone(sfx, 150, 3500, 880)
        bgm_hash = write_tone(bgm, 1000, 2800, 220)
        plan = MixPlan(
            mix_id="stereo-master-01",
            timeline_duration_ms=1000,
            tracks=(
                track("speech-1", "speech", speech, speech_hash, 400, start_ms=100),
                track("sfx-1", "sfx", sfx, sfx_hash, 150, start_ms=250),
                track("bgm-1", "bgm", bgm, bgm_hash, 1000),
            ),
        )
        output = self.root / "master.wav"
        artifact, qc = render_mix(plan, output)
        self.assertTrue(output.is_file())
        self.assertTrue(qc.technical_passed)
        self.assertEqual(qc.total_frames, RATE)
        self.assertEqual(qc.sample_rate_hz, RATE)
        self.assertEqual(qc.clipped_sample_count, 0)
        self.assertEqual(qc.output_sha256, hashlib.sha256(output.read_bytes()).hexdigest())
        with wave.open(str(output), "rb") as rendered:
            self.assertEqual(rendered.getnchannels(), 2)
            self.assertEqual(rendered.getsampwidth(), 2)
            self.assertEqual(rendered.getframerate(), RATE)
            self.assertEqual(rendered.getnframes(), RATE)
        self.assertEqual(artifact.qc_status, "pending")
        with self.assertRaisesRegex(ValueError, "human listening"):
            approve_master_after_listening(plan, artifact, qc, "")
        approved = approve_master_after_listening(
            plan, artifact, qc, "Master listened to; dialogue and balance acceptable."
        )
        self.assertEqual(approved.qc_status, "approved")

    def test_bgm_is_ducked_during_speech(self):
        speech = self.root / "speech.wav"
        bgm = self.root / "bgm.wav"
        speech_hash = write_tone(speech, 300, 12000, 440)
        bgm_hash = write_tone(bgm, 1000, 9000, 220)
        speech_track = track(
            "speech-1", "speech", speech, speech_hash, 300, pan=-1.0, start_ms=200
        )
        bgm_track = track("bgm-1", "bgm", bgm, bgm_hash, 1000, pan=1.0)
        policy = DuckingPolicy(enabled=True, attenuation_db=12.0, attack_ms=50, release_ms=100)
        ducked_plan = MixPlan(
            mix_id="ducked",
            timeline_duration_ms=1000,
            tracks=(speech_track, bgm_track),
            ducking=policy,
        )
        baseline_plan = MixPlan(
            mix_id="baseline",
            timeline_duration_ms=1000,
            tracks=(bgm_track,),
            ducking=DuckingPolicy(enabled=False),
        )
        ducked_path = self.root / "ducked.wav"
        baseline_path = self.root / "baseline.wav"
        render_mix(ducked_plan, ducked_path)
        render_mix(baseline_plan, baseline_path)

        def channel_rms(path, start_ms, end_ms):
            with wave.open(str(path), "rb") as source:
                source.setpos(round(start_ms * RATE / 1000))
                count = round((end_ms - start_ms) * RATE / 1000)
                raw = source.readframes(count)
            values = struct.unpack("<" + "h" * (len(raw) // 2), raw)
            right = values[1::2]
            return math.sqrt(sum(value * value for value in right) / len(right))

        during = channel_rms(ducked_path, 250, 450)
        baseline = channel_rms(baseline_path, 250, 450)
        self.assertLess(during, baseline * 0.5)

    def test_rejects_tampered_source_before_render(self):
        speech = self.root / "speech.wav"
        bgm = self.root / "bgm.wav"
        speech_hash = write_tone(speech, 500, 8000)
        bgm_hash = write_tone(bgm, 1000, 2000, 220)
        speech.write_bytes(speech.read_bytes() + b"tampered")
        plan = MixPlan(
            mix_id="tampered-source",
            timeline_duration_ms=1000,
            tracks=(
                track("speech-1", "speech", speech, speech_hash, 500),
                track("bgm-1", "bgm", bgm, bgm_hash, 1000),
            ),
        )
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            render_mix(plan, self.root / "rejected.wav")

    def test_clipping_is_reported_as_technical_qc_failure(self):
        speech = self.root / "speech.wav"
        bgm = self.root / "bgm.wav"
        speech_hash = write_tone(speech, 500, 30000)
        bgm_hash = write_tone(bgm, 1000, 30000, 220)
        plan = MixPlan(
            mix_id="clipping-test",
            timeline_duration_ms=1000,
            tracks=(
                track("speech-1", "speech", speech, speech_hash, 500),
                track("bgm-1", "bgm", bgm, bgm_hash, 1000),
            ),
            ducking=DuckingPolicy(enabled=False),
        )
        artifact, qc = render_mix(plan, self.root / "clipped.wav")
        self.assertGreater(qc.clipped_sample_count, 0)
        self.assertFalse(qc.technical_passed)
        with self.assertRaisesRegex(ValueError, "technical QC failed"):
            approve_master_after_listening(
                plan, artifact, qc, "I listened to the clipped output."
            )

    def test_refuses_overwrite_of_existing_master(self):
        speech = self.root / "speech.wav"
        bgm = self.root / "bgm.wav"
        speech_hash = write_tone(speech, 500, 8000)
        bgm_hash = write_tone(bgm, 1000, 2000, 220)
        plan = MixPlan(
            mix_id="no-overwrite",
            timeline_duration_ms=1000,
            tracks=(
                track("speech-1", "speech", speech, speech_hash, 500),
                track("bgm-1", "bgm", bgm, bgm_hash, 1000),
            ),
        )
        output = self.root / "existing.wav"
        output.write_bytes(b"keep me")
        with self.assertRaises(FileExistsError):
            render_mix(plan, output)
        self.assertEqual(output.read_bytes(), b"keep me")


if __name__ == "__main__":
    unittest.main()
