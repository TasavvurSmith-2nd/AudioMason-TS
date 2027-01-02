import json
import tempfile
import unittest
import wave
from pathlib import Path

from src.speechmason_ts.manifest import SCHEMA_VERSION, write_mix_manifest
from src.speechmason_ts.mixing import DuckingPolicy, MixPlan, MixTrack
from src.speechmason_ts.mixer import approve_master_after_listening, render_mix


RATE = 24000


class SpeechMasterManifestTests(unittest.TestCase):
    def make_source(self, path):
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(RATE)
            wav.writeframes(b"\x10\x10" * RATE)

    def render(self, root):
        source = root / "speech.wav"
        self.make_source(source)
        import hashlib
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        track = MixTrack(
            track_id="speech-line-01", scene_id="scene-01", kind="speech",
            source_repository="SpeechMason-TS", asset_path=source,
            source_sha256=digest, start_ms=0, duration_ms=1000,
            source_engine_id="mithi-v2-flash-local-cpu",
            source_asset_id="speech-line-01-test",
            source_asset_sha256="b" * 64,
            source_codec_name="flac",
            source_container_format="flac",
            source_sample_rate_hz=48000,
            source_channels=2,
            source_size_bytes=654321,
            source_trim_start_ms=10,
            source_trim_end_ms=1010,
            source_fade_in_ms=20,
            source_fade_out_ms=30,
            source_gain_db=-2.5,
            source_acquisition_route="approved_external",
            source_origin="Approved audio library",
            source_creator="Example Artist",
            source_url="https://example.org/audio/source",
            source_license_name="CC0 1.0 Universal",
            source_license_version="1.0",
            source_license_url="https://creativecommons.org/publicdomain/zero/1.0/",
            source_downloaded_on="2027-01-02",
            source_attribution="No attribution required under CC0",
            source_restrictions="No additional restrictions",
            source_non_commercial_exception_approved=True,
            source_license_or_permission="CC0 1.0 Universal",
        )
        plan = MixPlan(
            mix_id="manifest-test", timeline_duration_ms=1000,
            tracks=(track,), ducking=DuckingPolicy(enabled=False),
            sample_rate_hz=RATE,
        )
        artifact, qc = render_mix(plan, root / "master.wav")
        return plan, artifact, qc

    def test_pending_manifest_records_track_provenance_and_qc(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan, artifact, qc = self.render(root)
            path = write_mix_manifest(plan, artifact, qc, root / "master.json")
            document = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(document["schema"], SCHEMA_VERSION)
            self.assertEqual(document["mix"]["mix_id"], "manifest-test")
            self.assertEqual(document["tracks"][0]["track_id"], "speech-line-01")
            self.assertEqual(document["tracks"][0]["source_sha256"], plan.tracks[0].source_sha256)
            self.assertEqual(document["tracks"][0]["source_asset_sha256"], "b" * 64)
            self.assertEqual(document["tracks"][0]["source_media"]["codec_name"], "flac")
            self.assertEqual(document["tracks"][0]["source_media"]["container_format"], "flac")
            self.assertEqual(document["tracks"][0]["source_media"]["sample_rate_hz"], 48000)
            self.assertEqual(document["tracks"][0]["source_media"]["channels"], 2)
            self.assertEqual(document["tracks"][0]["source_media"]["size_bytes"], 654321)
            self.assertEqual(document["tracks"][0]["source_processing"]["trim_start_ms"], 10)
            self.assertEqual(document["tracks"][0]["source_processing"]["trim_end_ms"], 1010)
            self.assertEqual(document["tracks"][0]["source_processing"]["fade_in_ms"], 20)
            self.assertEqual(document["tracks"][0]["source_processing"]["fade_out_ms"], 30)
            self.assertEqual(document["tracks"][0]["source_processing"]["gain_db"], -2.5)
            self.assertEqual(document["tracks"][0]["source_provenance"]["acquisition_route"], "approved_external")
            self.assertEqual(document["tracks"][0]["source_provenance"]["creator"], "Example Artist")
            self.assertEqual(document["tracks"][0]["source_provenance"]["license_name"], "CC0 1.0 Universal")
            self.assertEqual(document["tracks"][0]["source_provenance"]["license_version"], "1.0")
            self.assertEqual(document["tracks"][0]["source_provenance"]["source_url"], "https://example.org/audio/source")
            self.assertEqual(document["tracks"][0]["source_provenance"]["restrictions"], "No additional restrictions")
            self.assertTrue(document["tracks"][0]["source_provenance"]["non_commercial_exception_approved"])
            self.assertEqual(document["tracks"][0]["source_engine_id"], "mithi-v2-flash-local-cpu")
            self.assertEqual(document["tracks"][0]["source_asset_id"], "speech-line-01-test")
            self.assertEqual(document["master"]["sha256"], qc.output_sha256)
            self.assertTrue(document["technical_qc"]["passed"])
            self.assertEqual(document["human_listening_review"]["status"], "pending")
            self.assertIsNone(document["human_listening_review"]["note"])

    def test_approved_manifest_requires_and_records_human_review(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan, artifact, qc = self.render(root)
            approved = approve_master_after_listening(
                plan, artifact, qc, "Listened; dialogue is clear and mix is balanced."
            )
            path = write_mix_manifest(plan, approved, qc, root / "approved.json")
            document = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(document["master"]["qc_status"], "approved")
            self.assertEqual(document["human_listening_review"]["status"], "approved")
            self.assertIn("dialogue is clear", document["human_listening_review"]["note"])

    def test_manifest_rejects_tampered_master_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan, artifact, qc = self.render(root)
            artifact.path.write_bytes(artifact.path.read_bytes() + b"tampered")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                write_mix_manifest(plan, artifact, qc, root / "bad.json")
            artifact.path.write_bytes(b"restore-not-valid")
            with self.assertRaises(FileExistsError):
                (root / "already.json").write_text("{}")
                write_mix_manifest(plan, artifact, qc, root / "already.json")

    def test_manifest_requires_absolute_json_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan, artifact, qc = self.render(root)
            with self.assertRaisesRegex(ValueError, "absolute .json"):
                write_mix_manifest(plan, artifact, qc, Path("relative.json"))


if __name__ == "__main__":
    unittest.main()
