import json
import tempfile
import unittest
from pathlib import Path

from audiomason.handoff import clips_from_handoffs


class HandoffAdapterTests(unittest.TestCase):
    def write_manifest(self, root, name, engine, collection):
        path = root / name
        data = {
            "schema_version": "1.0",
            "engine": engine,
            "scene_id": "scene-1",
            "timeline_id": "timeline-1",
            "audio": {"path": "scene.wav", "format": "wav_pcm_s16le_mono", "sample_rate": 24000},
            collection: [],
        }
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_loads_sfx_and_bgm_as_separate_tracks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sfx = self.write_manifest(root, "sfx.json", "SfxMason-TS", "events")
            bgm = self.write_manifest(root, "bgm.json", "BgmMason-TS", "cues")
            clips = clips_from_handoffs(sfx_manifest=sfx, bgm_manifest=bgm, bgm_gain=0.6)
        self.assertEqual([clip.track for clip in clips], ["sfx", "bgm"])
        self.assertEqual(clips[1].gain, 0.6)
        self.assertEqual(clips[0].start_ms, 0)

    def test_rejects_mismatched_scene_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sfx = self.write_manifest(root, "sfx.json", "SfxMason-TS", "events")
            bgm = self.write_manifest(root, "bgm.json", "BgmMason-TS", "cues")
            data = json.loads(bgm.read_text())
            data["scene_id"] = "scene-2"
            bgm.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                clips_from_handoffs(sfx_manifest=sfx, bgm_manifest=bgm)

    def test_rejects_wrong_engine(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wrong = self.write_manifest(root, "wrong.json", "Other", "events")
            with self.assertRaises(ValueError):
                clips_from_handoffs(sfx_manifest=wrong)

    def test_rejects_mismatched_timeline_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sfx = self.write_manifest(root, "sfx.json", "SfxMason-TS", "events")
            bgm = self.write_manifest(root, "bgm.json", "BgmMason-TS", "cues")
            data = json.loads(bgm.read_text())
            data["timeline_id"] = "timeline-2"
            bgm.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "timeline_id"):
                clips_from_handoffs(sfx_manifest=sfx, bgm_manifest=bgm)

    def test_rejects_missing_timeline_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = self.write_manifest(root, "sfx.json", "SfxMason-TS", "events")
            data = json.loads(manifest.read_text())
            del data["timeline_id"]
            manifest.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "timeline_id"):
                clips_from_handoffs(sfx_manifest=manifest)

    def test_rejects_wrong_handoff_sample_rate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = self.write_manifest(root, "sfx.json", "SfxMason-TS", "events")
            data = json.loads(manifest.read_text())
            data["audio"]["sample_rate"] = 48000
            manifest.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "24000"):
                clips_from_handoffs(sfx_manifest=manifest)

    def test_rejects_non_finite_or_non_numeric_handoff_gains(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = self.write_manifest(Path(tmp), "sfx.json", "SfxMason-TS", "events")
            for gain in (float("nan"), float("inf"), -0.1, True, "0.5"):
                with self.subTest(gain=gain), self.assertRaisesRegex(ValueError, "finite non-negative"):
                    clips_from_handoffs(sfx_manifest=manifest, sfx_gain=gain)


    def test_rejects_non_integer_handoff_sample_rate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = self.write_manifest(root, "sfx.json", "SfxMason-TS", "events")
            for rate in (24000.0, True, "24000"):
                with self.subTest(rate=rate):
                    data = json.loads(manifest.read_text())
                    data["audio"]["sample_rate"] = rate
                    manifest.write_text(json.dumps(data))
                    with self.assertRaisesRegex(ValueError, "integer 24000"):
                        clips_from_handoffs(sfx_manifest=manifest)


if __name__ == "__main__":
    unittest.main()
