import hashlib
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace

from src.speechmason_ts.mixing import (
    DuckingPolicy, MixPlan, MixTrack, validate_master_artifact,
    speech_artifact_to_mix_track, sfx_artifact_to_mix_track, bgm_artifact_to_mix_track,
)
from src.speechmason_ts.mixer import (
    _duck_envelope, approve_master_after_listening, render_mix
)


RATE = 24000


def make_wav(path: Path, samples, rate=RATE, channels=1):
    with wave.open(str(path), "wb") as output:
        output.setnchannels(channels)
        output.setsampwidth(2)
        output.setframerate(rate)
        if channels == 1:
            import struct
            output.writeframes(struct.pack("<" + "h" * len(samples), *samples))
        else:
            import struct
            flattened = [sample for frame in samples for sample in frame]
            output.writeframes(struct.pack("<" + "h" * len(flattened), *flattened))


def track(path, track_id, kind, start_ms, duration_ms, *, duck=False):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return MixTrack(
        track_id=track_id, scene_id="scene-1", kind=kind,
        source_repository="test-fixture", asset_path=path,
        source_sha256=digest, start_ms=start_ms, duration_ms=duration_ms,
        duck_under_speech=duck,
    )


class SpeechMixerTests(unittest.TestCase):
    def test_ducking_attack_is_continuous_at_speech_start(self):
        start, end = 1000, 3000
        attack, release = 100, 200
        self.assertEqual(_duck_envelope(start - attack, ((start, end),), attack, release), 0.0)
        self.assertAlmostEqual(_duck_envelope(start - 1, ((start, end),), attack, release), 0.99)
        self.assertEqual(_duck_envelope(start, ((start, end),), attack, release), 1.0)
        self.assertEqual(_duck_envelope(end - 1, ((start, end),), attack, release), 1.0)
        self.assertAlmostEqual(_duck_envelope(end + release - 1, ((start, end),), attack, release), 1 / release)
        self.assertEqual(_duck_envelope(end + release, ((start, end),), attack, release), 0.0)

    def test_timeline_placement_and_stereo_export(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "late.wav"
            make_wav(source, [12000] * (RATE // 2))
            plan = MixPlan(
                mix_id="placement", timeline_duration_ms=1000,
                tracks=(track(source, "late", "sfx", 500, 500),),
                ducking=DuckingPolicy(enabled=False), sample_rate_hz=RATE,
            )
            artifact, qc = render_mix(plan, root / "master.wav", block_frames=257)
            self.assertEqual(artifact.qc_status, "pending")
            self.assertTrue(qc.technical_passed)
            with wave.open(str(artifact.path), "rb") as rendered:
                self.assertEqual(rendered.getnchannels(), 2)
                self.assertEqual(rendered.getnframes(), RATE)
                rendered.setpos(0)
                first = rendered.readframes(RATE // 4)
                self.assertEqual(set(first), {0})
                rendered.setpos(RATE * 3 // 4)
                later = rendered.readframes(100)
                self.assertNotEqual(set(later), {0})

    def test_ducking_reduces_bgm_during_speech_window(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bgm = root / "bgm.wav"
            speech = root / "speech.wav"
            make_wav(bgm, [10000] * RATE)
            make_wav(speech, [0] * (RATE // 2))
            plan = MixPlan(
                mix_id="ducking", timeline_duration_ms=1000,
                tracks=(
                    track(bgm, "bgm", "bgm", 0, 1000, duck=True),
                    track(speech, "speech", "speech", 250, 500),
                ),
                ducking=DuckingPolicy(enabled=True, attenuation_db=12, attack_ms=0, release_ms=0),
                sample_rate_hz=RATE,
            )
            artifact, _ = render_mix(plan, root / "ducked.wav")
            with wave.open(str(artifact.path), "rb") as rendered:
                rendered.setpos(100)
                outside = rendered.readframes(1)
                rendered.setpos(12000)
                inside = rendered.readframes(1)
            import struct
            outside_level = abs(struct.unpack("<h", outside[:2])[0])
            inside_level = abs(struct.unpack("<h", inside[:2])[0])
            self.assertGreater(outside_level, inside_level * 3)

    def test_per_track_fades_are_applied(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "fade.wav"
            make_wav(source, [12000] * RATE)
            item = track(source, "fade", "sfx", 0, 1000)
            from dataclasses import replace
            item = replace(item, fade_in_ms=200, fade_out_ms=200)
            plan = MixPlan(
                mix_id="fades", timeline_duration_ms=1000, tracks=(item,),
                ducking=DuckingPolicy(enabled=False), sample_rate_hz=RATE,
            )
            artifact, _ = render_mix(plan, root / "faded.wav")
            import struct
            with wave.open(str(artifact.path), "rb") as rendered:
                rendered.setpos(0)
                first = abs(struct.unpack("<h", rendered.readframes(1)[:2])[0])
                rendered.setpos(RATE // 2)
                middle = abs(struct.unpack("<h", rendered.readframes(1)[:2])[0])
                rendered.setpos(RATE - 1)
                last = abs(struct.unpack("<h", rendered.readframes(1)[:2])[0])
            self.assertLess(first, middle)
            self.assertLess(last, middle)

    def test_source_hash_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.wav"
            make_wav(source, [1000] * RATE)
            item = track(source, "voice", "speech", 0, 1000)
            source.write_bytes(source.read_bytes() + b"tamper")
            plan = MixPlan(
                mix_id="hash", timeline_duration_ms=1000, tracks=(item,),
                ducking=DuckingPolicy(enabled=False), sample_rate_hz=RATE,
            )
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                render_mix(plan, root / "out.wav")

    def test_flac_is_rejected_instead_of_mislabelled(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.wav"
            make_wav(source, [1000] * RATE)
            plan = MixPlan(
                mix_id="flac", timeline_duration_ms=1000,
                tracks=(track(source, "voice", "speech", 0, 1000),),
                ducking=DuckingPolicy(enabled=False), output_format="flac",
                sample_rate_hz=RATE,
            )
            with self.assertRaisesRegex(ValueError, "WAV only"):
                render_mix(plan, root / "out.flac")

    def test_digitally_silent_master_fails_technical_qc(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "silent.wav"
            make_wav(source, [0] * RATE)
            plan = MixPlan(
                mix_id="silent-master", timeline_duration_ms=1000,
                tracks=(track(source, "silent", "speech", 0, 1000),),
                ducking=DuckingPolicy(enabled=False), sample_rate_hz=RATE,
            )
            artifact, qc = render_mix(plan, root / "silent-master.wav")
            self.assertEqual(qc.nonzero_sample_count, 0)
            self.assertEqual(qc.rms_dbfs, float("-inf"))
            self.assertFalse(qc.technical_passed)
            self.assertTrue(any("digitally silent" in note for note in qc.notes))
            with self.assertRaisesRegex(ValueError, "technical QC failed"):
                approve_master_after_listening(plan, artifact, qc, "Reviewed.")


    def test_real_speech_sfx_and_bgm_render_together_on_one_timeline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            speech = root / "speech.wav"
            sfx = root / "impact.wav"
            bgm = root / "bgm.wav"
            make_wav(speech, [9000] * (RATE // 2))
            make_wav(sfx, [14000] * (RATE // 5))
            make_wav(bgm, [3500] * (RATE * 2))
            import hashlib
            speech_digest = hashlib.sha256(speech.read_bytes()).hexdigest()
            sfx_digest = hashlib.sha256(sfx.read_bytes()).hexdigest()
            bgm_digest = hashlib.sha256(bgm.read_bytes()).hexdigest()
            speech_track = speech_artifact_to_mix_track(SimpleNamespace(
                path=speech, engine_id="mithi-v2-flash-local-cpu", line_id="line-01", scene_id="scene-01",
                start_ms=250, duration_ms=500, output_sha256=speech_digest,
            ))
            sfx_track = sfx_artifact_to_mix_track(SimpleNamespace(
                path=sfx, engine_id="sfx-procedural-cpu-v1", event_id="impact-01", scene_id="scene-01",
                start_ms=900, duration_ms=200,
                review=SimpleNamespace(
                    status="approved", reviewer_note="Reviewed SFX draft.",
                    event_matches=True, naturalness_acceptable=True,
                    unwanted_artifacts=False,
                ),
                provenance=SimpleNamespace(content_sha256=sfx_digest, asset_id="sfx-impact-asset", license_or_permission="Original procedural synthesis."),
            ))
            bgm_track = bgm_artifact_to_mix_track(SimpleNamespace(
                path=bgm, engine_id="bgm-procedural-cpu-v1", cue_id="main-cue", scene_id="scene-01",
                start_ms=0, duration_ms=2000,
                review=SimpleNamespace(
                    status="approved", reviewer_note="Reviewed instrumental draft.",
                    contains_vocals=False, contains_lyrics=False,
                    contains_speech=False, contains_sfx=False,
                ),
                provenance=SimpleNamespace(content_sha256=bgm_digest, asset_id="bgm-main-asset", license_or_permission="Original procedural synthesis."),
            ))
            plan = MixPlan(
                mix_id="stereo-three-engine-render",
                timeline_duration_ms=2000,
                tracks=(bgm_track, speech_track, sfx_track),
                ducking=DuckingPolicy(
                    enabled=True, attenuation_db=10, attack_ms=80, release_ms=160
                ),
                sample_rate_hz=RATE,
            )
            artifact, qc = render_mix(plan, root / "stereo-master.wav", block_frames=311)
            self.assertEqual(artifact.qc_status, "pending")
            self.assertTrue(qc.technical_passed)
            self.assertEqual(qc.total_frames, RATE * 2)
            with wave.open(str(artifact.path), "rb") as rendered:
                self.assertEqual(rendered.getnchannels(), 2)
                self.assertEqual(rendered.getsampwidth(), 2)
                self.assertEqual(rendered.getframerate(), RATE)
                self.assertEqual(rendered.getnframes(), RATE * 2)
                rendered.setpos(0)
                opening = rendered.readframes(100)
                rendered.setpos(RATE)
                middle = rendered.readframes(100)
                self.assertNotEqual(opening, middle)
            self.assertEqual(len(qc.output_sha256), 64)

    def test_human_listening_gate_is_not_auto_approved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.wav"
            make_wav(source, [1000] * RATE)
            plan = MixPlan(
                mix_id="review", timeline_duration_ms=1000,
                tracks=(track(source, "voice", "speech", 0, 1000),),
                ducking=DuckingPolicy(enabled=False), sample_rate_hz=RATE,
            )
            artifact, qc = render_mix(plan, root / "out.wav")
            with self.assertRaisesRegex(ValueError, "QC approval"):
                validate_master_artifact(plan, artifact)
            with self.assertRaisesRegex(ValueError, "review note"):
                approve_master_after_listening(plan, artifact, qc, " ")
            approved = approve_master_after_listening(plan, artifact, qc, "Listened; speech is clear.")
            self.assertEqual(approved.qc_status, "approved")
            validate_master_artifact(plan, approved)


if __name__ == "__main__":
    unittest.main()
