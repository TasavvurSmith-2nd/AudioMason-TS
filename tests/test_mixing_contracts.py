import hashlib
import tempfile
import unittest
from pathlib import Path

from src.speechmason_ts.contracts import VoiceSlot
from src.speechmason_ts.engine import SpeechArtifact
from src.speechmason_ts.mixing import (
    MixTrack, DuckingPolicy, MixPlan, MasterArtifact, validate_master_artifact,
    speech_artifact_to_mix_track,
)


class MixingContractTests(unittest.TestCase):
    def setUp(self):
        self.tracks = (
            MixTrack("voice-1", "scene-1", "speech", "SpeechMason-TS",
                     Path("/tmp/voice.wav"), "a" * 64, 0, 5000),
            MixTrack("ambience-1", "scene-1", "bgm", "BgmMason-TS",
                     Path("/tmp/music.wav"), "b" * 64, 0, 10000,
                     duck_under_speech=True),
            MixTrack("impact-1", "scene-1", "sfx", "SfxMason-TS",
                     Path("/tmp/impact.wav"), "c" * 64, 2500, 1000),
        )
        self.plan = MixPlan("mix-1", 10000, self.tracks)

    def test_speech_artifact_handoff_preserves_timeline_and_checks_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "line.wav"
            path.write_bytes(b"verified speech bytes")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            artifact = SpeechArtifact(
                path, "mithi-v2-flash-local-cpu", VoiceSlot.CHARACTER_MALE_1,
                "line-7", "scene-2", 1200, "1" * 64, 24000, 400,
                frozenset(), digest, "satvik",
            )
            track = speech_artifact_to_mix_track(
                artifact, gain_db=-2.0, pan=-0.1, fade_in_ms=20,
            )
            self.assertEqual(track.track_id, "speech-line-7")
            self.assertEqual(track.scene_id, "scene-2")
            self.assertEqual(track.start_ms, 1200)
            self.assertEqual(track.duration_ms, 400)
            self.assertEqual(track.source_sha256, digest)
            self.assertEqual(track.fade_in_ms, 20)
            path.write_bytes(b"tampered speech bytes")
            with self.assertRaisesRegex(ValueError, "changed before mixer handoff"):
                speech_artifact_to_mix_track(artifact)

    def test_tracks_must_fit_authoritative_timeline(self):
        with self.assertRaisesRegex(ValueError, "beyond"):
            MixPlan("mix-2", 4000, self.tracks)

    def test_only_bgm_can_be_ducked(self):
        with self.assertRaisesRegex(ValueError, "only BGM"):
            MixTrack("voice-2", "scene-1", "speech", "SpeechMason-TS",
                     Path("/tmp/voice.wav"), "a" * 64, 0, 1000,
                     duck_under_speech=True)

    def test_ducking_requires_marked_bgm_track(self):
        voice = self.tracks[0]
        with self.assertRaisesRegex(ValueError, "no BGM"):
            MixPlan("mix-3", 5000, (voice,))

    def test_master_must_match_plan_and_pass_qc(self):
        artifact = MasterArtifact(Path("/tmp/master.wav"), "mix-1", 10000,
                                  24000, "wav", "approved", "QC reviewed")
        validate_master_artifact(self.plan, artifact)
        pending = MasterArtifact(Path("/tmp/master.wav"), "mix-1", 10000,
                                 24000, "wav", "pending")
        with self.assertRaisesRegex(ValueError, "QC approval"):
            validate_master_artifact(self.plan, pending)

    def test_master_duration_must_match_timeline(self):
        artifact = MasterArtifact(Path("/tmp/master.wav"), "mix-1", 9000,
                                  24000, "wav", "approved", "QC reviewed")
        with self.assertRaisesRegex(ValueError, "duration"):
            validate_master_artifact(self.plan, artifact)


if __name__ == "__main__":
    unittest.main()
