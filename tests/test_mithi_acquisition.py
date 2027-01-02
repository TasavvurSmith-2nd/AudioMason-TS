import json
import tempfile
import unittest
from pathlib import Path

from src.speechmason_ts.mithi_acquisition import (
    MODEL_ID, MODEL_REVISION, REQUIRED_FILES, EXPECTED_VOICES,
    acquire_mithi_snapshot,
)


class MithiAcquisitionTests(unittest.TestCase):
    def make_snapshot(self, root):
        for name in REQUIRED_FILES:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if name == "config.json":
                path.write_text(json.dumps({
                    "voices": sorted(EXPECTED_VOICES), "sample_rate": 24000,
                }), encoding="utf-8")
            elif name == "LICENSE":
                path.write_text("Apache License Version 2.0", encoding="utf-8")
            else:
                path.write_bytes(b"fixture")

    def test_download_is_pinned_and_scoped_to_runtime_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "mithi"
            calls = []
            def downloader(**kwargs):
                calls.append(kwargs)
                self.make_snapshot(root)
                return str(root)
            snapshot = acquire_mithi_snapshot(root, snapshot_downloader=downloader)
            self.assertEqual(snapshot.repo_id, MODEL_ID)
            self.assertEqual(snapshot.revision, MODEL_REVISION)
            self.assertEqual(len(snapshot.voices), 10)
            self.assertEqual(calls[0]["revision"], MODEL_REVISION)
            self.assertEqual(set(calls[0]["allow_patterns"]), set(REQUIRED_FILES))

    def test_existing_snapshot_is_verified_without_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "mithi"
            self.make_snapshot(root)
            snapshot = acquire_mithi_snapshot(
                root, snapshot_downloader=lambda **kwargs: self.fail("unexpected download")
            )
            self.assertEqual(snapshot.sample_rate_hz, 24000)

    def test_incomplete_snapshot_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "mithi"
            root.mkdir()
            with self.assertRaisesRegex(RuntimeError, "incomplete"):
                acquire_mithi_snapshot(root, snapshot_downloader=lambda **kwargs: str(root))


if __name__ == "__main__":
    unittest.main()
