"""Cross-repository audio handoff tests for approved SFX and BGM artifacts."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from speechmason_ts.mixing import (
    MixPlan,
    speech_artifact_to_mix_track,
    bgm_artifact_to_mix_track,
    sfx_artifact_to_mix_track,
)


class CrossRepositoryHandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "audio.wav"
        self.path.write_bytes(b"verified-audio-payload")
        self.digest = hashlib.sha256(self.path.read_bytes()).hexdigest()


    def speech(self):
        return SimpleNamespace(
            path=self.path,
            engine_id="mithi-v2-flash-local-cpu",
            line_id="dialogue-01",
            scene_id="scene-01",
            start_ms=500,
            duration_ms=2000,
            output_sha256=self.digest,
        )

    def sfx(self, *, status="approved", digest=None, event_matches=True):
        review = SimpleNamespace(
            status=status,
            reviewer_note="Human listening review passed.",
            event_matches=event_matches,
            naturalness_acceptable=True,
            unwanted_artifacts=False,
        )
        provenance = SimpleNamespace(content_sha256=digest or self.digest, asset_id="sfx-rain-asset", license_or_permission="Original procedural synthesis.")
        return SimpleNamespace(
            path=self.path,
            engine_id="sfx-procedural-cpu-v1",
            event_id="rain-01",
            scene_id="scene-02",
            start_ms=1250,
            duration_ms=3000,
            review=review,
            provenance=provenance,
        )

    def bgm(self, *, status="approved", digest=None, contains_speech=False):
        review = SimpleNamespace(
            status=status,
            reviewer_note="Instrumental listening review passed.",
            contains_vocals=False,
            contains_lyrics=False,
            contains_speech=contains_speech,
            contains_sfx=False,
        )
        provenance = SimpleNamespace(content_sha256=digest or self.digest, asset_id="bgm-ambient-asset", license_or_permission="Original procedural synthesis.")
        return SimpleNamespace(
            path=self.path,
            engine_id="bgm-procedural-cpu-v1",
            cue_id="ambient-01",
            scene_id="scene-03",
            start_ms=0,
            duration_ms=12000,
            review=review,
            provenance=provenance,
        )

    def test_sfx_handoff_preserves_timeline_and_hash(self):
        track = sfx_artifact_to_mix_track(self.sfx())
        self.assertEqual(track.kind, "sfx")
        self.assertEqual(track.source_repository, "SfxMason-TS")
        self.assertEqual(track.track_id, "sfx-rain-01")
        self.assertEqual(track.scene_id, "scene-02")
        self.assertEqual(track.start_ms, 1250)
        self.assertEqual(track.duration_ms, 3000)
        self.assertEqual(track.source_sha256, self.digest)
        self.assertEqual(track.source_engine_id, "sfx-procedural-cpu-v1")
        self.assertEqual(track.source_asset_id, "sfx-rain-asset")
        self.assertTrue(track.source_license_or_permission)

    def test_sfx_handoff_rejects_pending_or_incomplete_review(self):
        with self.assertRaises(ValueError):
            sfx_artifact_to_mix_track(self.sfx(status="pending"))
        with self.assertRaises(ValueError):
            sfx_artifact_to_mix_track(self.sfx(event_matches=False))

    def test_bgm_handoff_preserves_timeline_and_defaults_to_ducking(self):
        track = bgm_artifact_to_mix_track(self.bgm())
        self.assertEqual(track.kind, "bgm")
        self.assertEqual(track.source_repository, "BgmMason-TS")
        self.assertEqual(track.track_id, "bgm-ambient-01")
        self.assertEqual(track.start_ms, 0)
        self.assertEqual(track.duration_ms, 12000)
        self.assertTrue(track.duck_under_speech)
        self.assertEqual(track.source_sha256, self.digest)
        self.assertEqual(track.source_engine_id, "bgm-procedural-cpu-v1")
        self.assertEqual(track.source_asset_id, "bgm-ambient-asset")
        self.assertTrue(track.source_license_or_permission)

    def test_bgm_handoff_rejects_speech_or_pending_review(self):
        with self.assertRaises(ValueError):
            bgm_artifact_to_mix_track(self.bgm(contains_speech=True))
        with self.assertRaises(ValueError):
            bgm_artifact_to_mix_track(self.bgm(status="pending"))


    def test_reviewed_sfx_and_bgm_tracks_form_a_valid_timed_mix_plan(self):
        sfx_track = sfx_artifact_to_mix_track(self.sfx())
        bgm_track = bgm_artifact_to_mix_track(self.bgm())
        plan = MixPlan(
            mix_id="stereo-integration-01",
            timeline_duration_ms=15000,
            tracks=(sfx_track, bgm_track),
        )
        self.assertEqual(plan.timeline_duration_ms, 15000)
        self.assertEqual({track.kind for track in plan.tracks}, {"sfx", "bgm"})
        self.assertTrue(next(track for track in plan.tracks if track.kind == "bgm").duck_under_speech)


    def test_speech_sfx_and_bgm_form_one_stereo_timeline(self):
        speech_track = speech_artifact_to_mix_track(self.speech())
        sfx_track = sfx_artifact_to_mix_track(self.sfx())
        bgm_track = bgm_artifact_to_mix_track(self.bgm())
        plan = MixPlan(
            mix_id="stereo-full-audio-01",
            timeline_duration_ms=15000,
            tracks=(speech_track, sfx_track, bgm_track),
        )
        self.assertEqual(
            {track.kind for track in plan.tracks}, {"speech", "sfx", "bgm"}
        )
        self.assertEqual(speech_track.track_id, "speech-dialogue-01")
        self.assertEqual(speech_track.start_ms, 500)
        self.assertTrue(bgm_track.duck_under_speech)

    def test_both_handoffs_reject_tampered_audio_bytes(self):
        self.path.write_bytes(b"changed-after-review")
        with self.assertRaises(ValueError):
            sfx_artifact_to_mix_track(self.sfx())
        with self.assertRaises(ValueError):
            bgm_artifact_to_mix_track(self.bgm())


if __name__ == "__main__":
    unittest.main()
