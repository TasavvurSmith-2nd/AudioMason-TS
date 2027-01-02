import unittest
from pathlib import Path

from src.speechmason_ts.contracts import DeliveryIntent, DialogueLine, VoiceSlot, dialogue_sha256
from src.speechmason_ts.engine import (
    SpeechCapabilities, SpeechRequest, SpeechArtifact,
    validate_speech_request, validate_speech_artifact,
)


class SpeechEngineValidationTests(unittest.TestCase):
    def setUp(self):
        self.capabilities = SpeechCapabilities(
            "speech-demo", frozenset({"hi-IN"}),
            frozenset({VoiceSlot.CHARACTER_MALE_1}),
            frozenset({"whisper", "pitch", "rate"}), True,
        )

    def line(self, delivery=DeliveryIntent()):
        return DialogueLine("line-1", "scene-1", "यह कहानी है।",
                            VoiceSlot.CHARACTER_MALE_1, 0, delivery=delivery)

    def test_request_rejects_unavailable_voice_slot(self):
        request = SpeechRequest(DialogueLine(
            "line-2", "scene-1", "यह कहानी है।",
            VoiceSlot.CHARACTER_FEMALE_1, 0))
        with self.assertRaisesRegex(ValueError, "voice slot"):
            validate_speech_request(request, self.capabilities)

    def test_request_rejects_unsupported_delivery_control(self):
        request = SpeechRequest(self.line(DeliveryIntent(stammer=True)))
        with self.assertRaisesRegex(ValueError, "stammer"):
            validate_speech_request(request, self.capabilities)

    def test_request_accepts_supported_controls(self):
        request = SpeechRequest(self.line(DeliveryIntent(whisper=True, pitch="low")))
        validate_speech_request(request, self.capabilities)

    def test_artifact_must_match_exact_dialogue_and_voice(self):
        request = SpeechRequest(self.line())
        artifact = SpeechArtifact(Path("voice.wav"), "speech-demo",
                                  VoiceSlot.CHARACTER_MALE_1,
                                  dialogue_sha256("बदला हुआ पाठ"), 24000, 1200,
                                  frozenset())
        with self.assertRaisesRegex(ValueError, "hash"):
            validate_speech_artifact(request, artifact, self.capabilities)

    def test_artifact_must_match_sample_rate(self):
        request = SpeechRequest(self.line(), sample_rate_hz=24000)
        artifact = SpeechArtifact(Path("voice.wav"), "speech-demo",
                                  VoiceSlot.CHARACTER_MALE_1,
                                  dialogue_sha256(request.line.text), 48000, 1200,
                                  frozenset())
        with self.assertRaisesRegex(ValueError, "sample rate"):
            validate_speech_artifact(request, artifact, self.capabilities)


if __name__ == "__main__":
    unittest.main()
