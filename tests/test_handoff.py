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


if __name__ == "__main__":
    unittest.main()
