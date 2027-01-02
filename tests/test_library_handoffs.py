import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from src.speechmason_ts.mixing import (
    bgm_artifact_to_mix_track,
    sfx_artifact_to_mix_track,
)


class LibraryHandoffAdapterTests(unittest.TestCase):
    def make_artifact(self, kind, path, review):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        provenance = SimpleNamespace(
            content_sha256=digest,
            asset_id=f"{kind}-asset",
            acquisition_route="approved_external",
            license_or_permission="CC0 1.0 Universal; no restrictions.",
            source="Approved audio library",
            creator="Example Artist",
            source_url="https://example.org/audio/source",
            license_name="CC0 1.0 Universal",
            license_version="1.0",
            license_url="https://creativecommons.org/publicdomain/zero/1.0/",
            downloaded_on="2027-01-02",
            attribution="No attribution required under CC0",
            restrictions="No additional restrictions",
            non_commercial_exception_approved=True,
        )
        values = {
            "path": path,
            "provenance": provenance,
            "review": review,
            "engine_id": f"{kind}Mason-TS-library-v1",
            "scene_id": "scene-01",
            "start_ms": 1250,
            "duration_ms": 750,
            "source_asset_sha256": "a" * 64,
            "source_codec_name": "mp3",
            "source_container_format": "mp3",
            "source_sample_rate_hz": 44100,
            "source_channels": 2,
            "source_size_bytes": 12345,
            "trim_start_ms": 25,
            "trim_end_ms": 775,
            "fade_in_ms": 100,
            "fade_out_ms": 100,
            "gain_db": -3.0,
            "looped": kind == "bgm",
        }
        values["event_id" if kind == "sfx" else "cue_id"] = f"{kind}-01"
        return SimpleNamespace(**values)

    def test_approved_sfx_handoff_becomes_mixer_track(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sfx.wav"
            path.write_bytes(b"verified-sfx-derivative")
            review = SimpleNamespace(
                status="approved", event_matches=True,
                naturalness_acceptable=True, unwanted_artifacts=False,
                reviewer_note="Listened and approved.",
            )
            artifact = self.make_artifact("sfx", path, review)
            track = sfx_artifact_to_mix_track(artifact)
            self.assertEqual(track.kind, "sfx")
            self.assertEqual(track.start_ms, 1250)
            self.assertEqual(track.duration_ms, 750)
            self.assertEqual(track.source_sha256, hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(track.source_asset_sha256, "a" * 64)
            self.assertEqual(track.source_codec_name, "mp3")
            self.assertEqual(track.source_container_format, "mp3")
            self.assertEqual(track.source_sample_rate_hz, 44100)
            self.assertEqual(track.source_channels, 2)
            self.assertEqual(track.source_size_bytes, 12345)
            self.assertEqual(track.source_trim_start_ms, 25)
            self.assertEqual(track.source_trim_end_ms, 775)
            self.assertEqual(track.source_fade_in_ms, 100)
            self.assertEqual(track.source_fade_out_ms, 100)
            self.assertEqual(track.source_gain_db, -3.0)
            self.assertEqual(track.source_acquisition_route, "approved_external")
            self.assertEqual(track.source_origin, "Approved audio library")
            self.assertEqual(track.source_creator, "Example Artist")
            self.assertEqual(track.source_url, "https://example.org/audio/source")
            self.assertEqual(track.source_license_name, "CC0 1.0 Universal")
            self.assertEqual(track.source_license_version, "1.0")
            self.assertEqual(track.source_license_url, "https://creativecommons.org/publicdomain/zero/1.0/")
            self.assertEqual(track.source_downloaded_on, "2027-01-02")
            self.assertEqual(track.source_attribution, "No attribution required under CC0")
            self.assertEqual(track.source_restrictions, "No additional restrictions")
            self.assertTrue(track.source_non_commercial_exception_approved)

    def test_approved_instrumental_bgm_handoff_becomes_duckable_track(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bgm.wav"
            path.write_bytes(b"verified-bgm-derivative")
            review = SimpleNamespace(
                status="approved", reviewer_note="Confirmed instrumental.",
                contains_vocals=False, contains_lyrics=False,
                contains_speech=False, contains_sfx=False,
            )
            artifact = self.make_artifact("bgm", path, review)
            track = bgm_artifact_to_mix_track(artifact)
            self.assertEqual(track.kind, "bgm")
            self.assertTrue(track.duck_under_speech)
            self.assertEqual(track.start_ms, 1250)
            self.assertEqual(track.duration_ms, 750)
            self.assertEqual(track.source_asset_sha256, "a" * 64)
            self.assertTrue(track.source_looped)

    def test_pending_or_incomplete_reviews_cannot_cross_handoff(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sfx.wav"
            path.write_bytes(b"verified-sfx-derivative")
            review = SimpleNamespace(
                status="pending", event_matches=None,
                naturalness_acceptable=None, unwanted_artifacts=None,
                reviewer_note="",
            )
            with self.assertRaisesRegex(ValueError, "listening-review"):
                sfx_artifact_to_mix_track(self.make_artifact("sfx", path, review))


if __name__ == "__main__":
    unittest.main()
