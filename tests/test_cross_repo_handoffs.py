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
        provenance = SimpleNamespace(content_sha256=digest or self.digest, asset_id="sfx-rain-asset", license_or_permission="User-provided asset with verified permission.")
        return SimpleNamespace(
            path=self.path,
            engine_id="SfxMason-TS-library-v1",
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
            engine_id="BgmMason-TS-library-v1",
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
        self.assertEqual(track.source_engine_id, "SfxMason-TS-library-v1")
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
        self.assertEqual(track.source_engine_id, "BgmMason-TS-library-v1")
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

    def test_library_first_handoffs_render_with_speech_in_real_pcm_mix(self):
        import math
        import struct
        import wave
        from speechmason_ts.mixing import DuckingPolicy
        from speechmason_ts.mixer import render_mix

        def write_tone(path, duration_ms, amplitude, frequency):
            rate = 24000
            frames = round(duration_ms * rate / 1000)
            samples = (
                round(amplitude * math.sin(2 * math.pi * frequency * i / rate))
                for i in range(frames)
            )
            with wave.open(str(path), "wb") as output:
                output.setnchannels(1)
                output.setsampwidth(2)
                output.setframerate(rate)
                output.writeframes(b"".join(struct.pack("<h", x) for x in samples))
            return hashlib.sha256(path.read_bytes()).hexdigest()

        root = Path(self.temp.name)
        speech_path = root / "speech.wav"
        sfx_path = root / "library-sfx.wav"
        bgm_path = root / "library-bgm.wav"
        speech_hash = write_tone(speech_path, 400, 8000, 440)
        sfx_hash = write_tone(sfx_path, 200, 2500, 880)
        bgm_hash = write_tone(bgm_path, 1000, 1800, 220)

        speech_artifact = SimpleNamespace(
            path=speech_path, engine_id="mithi-v2-flash-local-cpu",
            line_id="dialogue", scene_id="scene-01", start_ms=100,
            duration_ms=400, output_sha256=speech_hash,
        )
        sfx_artifact = SimpleNamespace(
            path=sfx_path, engine_id="SfxMason-TS-library-v1",
            event_id="footsteps", scene_id="scene-01", start_ms=250,
            duration_ms=200,
            review=SimpleNamespace(status="approved", reviewer_note="Reviewed.",
                event_matches=True, naturalness_acceptable=True, unwanted_artifacts=False),
            provenance=SimpleNamespace(content_sha256=sfx_hash, asset_id="sfx-01",
                license_or_permission="User-provided asset with verified permission."),
        )
        bgm_artifact = SimpleNamespace(
            path=bgm_path, engine_id="BgmMason-TS-library-v1",
            cue_id="ambience", scene_id="scene-01", start_ms=0,
            duration_ms=1000,
            review=SimpleNamespace(status="approved", reviewer_note="Instrumental.",
                contains_vocals=False, contains_lyrics=False,
                contains_speech=False, contains_sfx=False),
            provenance=SimpleNamespace(content_sha256=bgm_hash, asset_id="bgm-01",
                license_or_permission="User-provided track with verified permission."),
        )
        plan = MixPlan(
            mix_id="library-first-end-to-end",
            timeline_duration_ms=1000,
            tracks=(
                speech_artifact_to_mix_track(speech_artifact),
                sfx_artifact_to_mix_track(sfx_artifact),
                bgm_artifact_to_mix_track(bgm_artifact),
            ),
            ducking=DuckingPolicy(enabled=True, attenuation_db=8, attack_ms=20, release_ms=40),
        )
        output = root / "library-first-master.wav"
        master, qc = render_mix(plan, output)
        self.assertTrue(qc.technical_passed)
        self.assertEqual(master.qc_status, "pending")
        with wave.open(str(output), "rb") as rendered:
            self.assertEqual(rendered.getnchannels(), 2)
            self.assertEqual(rendered.getframerate(), 24000)
            self.assertEqual(rendered.getnframes(), 24000)


if __name__ == "__main__":
    unittest.main()
