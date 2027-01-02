import unittest
from pathlib import Path

from src.speechmason_ts.contracts import VoiceSlot
from src.speechmason_ts.engine import (
    SpeechCapabilities, SpeechArtifact, unsupported_controls,
)


class SpeechBoundaryTests(unittest.TestCase):
    def test_capabilities_must_include_hindi_and_exact_text(self):
        with self.assertRaises(ValueError):
            SpeechCapabilities("demo", frozenset({"en-US"}),
                               frozenset({VoiceSlot.CHARACTER_MALE_1}),
                               frozenset(), True)
        with self.assertRaises(ValueError):
            SpeechCapabilities("demo", frozenset({"hi-IN"}),
                               frozenset({VoiceSlot.CHARACTER_MALE_1}),
                               frozenset(), False)

    def test_capabilities_must_be_local_cpu(self):
        for kwargs in ({"execution_device": "gpu"}, {"execution_location": "cloud"}):
            with self.assertRaisesRegex(ValueError, "locally on CPU"):
                SpeechCapabilities("demo", frozenset({"hi-IN"}),
                                   frozenset({VoiceSlot.CHARACTER_MALE_1}),
                                   frozenset(), True, **kwargs)

    def test_unsupported_delivery_controls_are_reported(self):
        caps = SpeechCapabilities("demo", frozenset({"hi-IN"}),
                                  frozenset({VoiceSlot.CHARACTER_MALE_1}),
                                  frozenset({"calm", "pacing"}), True)
        self.assertEqual(unsupported_controls(frozenset({"calm", "whisper"}), caps),
                         frozenset({"whisper"}))

    def test_artifact_requires_digest_and_positive_duration(self):
        with self.assertRaises(ValueError):
            SpeechArtifact(Path("voice.wav"), "demo", VoiceSlot.CHARACTER_MALE_1, "line-1", "scene-1", 0,
                           "bad", 24000, 1000, frozenset(), "0" * 64)


if __name__ == "__main__":
    unittest.main()
