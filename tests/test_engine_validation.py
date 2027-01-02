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
            frozenset({"calm", "pacing", "script_pauses", "fade_in", "fade_out"}), True,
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

    def test_request_rejects_unapproved_expression_control(self):
        with self.assertRaises(TypeError):
            DeliveryIntent(whisper=True)

    def test_request_accepts_approved_character_controls(self):
        request = SpeechRequest(self.line(DeliveryIntent(
            character_tone="calm", pacing="slow", pause_after_ms=300,
            fade_in_ms=100, fade_out_ms=200)))
        validate_speech_request(request, self.capabilities)

    def test_artifact_must_match_exact_dialogue_and_voice(self):
        request = SpeechRequest(self.line())
        artifact = SpeechArtifact(Path("voice.wav"), "speech-demo",
                                  VoiceSlot.CHARACTER_MALE_1, "line-1", "scene-1", 0,
                                  dialogue_sha256("बदला हुआ पाठ"), 24000, 1200,
                                  frozenset(), "0" * 64)
        with self.assertRaisesRegex(ValueError, "hash"):
            validate_speech_artifact(request, artifact, self.capabilities)

    def test_artifact_must_match_line_scene_and_timeline(self):
        request = SpeechRequest(self.line())
        wrong_identity = SpeechArtifact(
            Path("voice.wav"), "speech-demo", VoiceSlot.CHARACTER_MALE_1,
            "other-line", "scene-1", 0,
            dialogue_sha256(request.line.text), 24000, 1200, frozenset(), "0" * 64,
        )
        with self.assertRaisesRegex(ValueError, "line/scene identity"):
            validate_speech_artifact(request, wrong_identity, self.capabilities)

        wrong_timeline = SpeechArtifact(
            Path("voice.wav"), "speech-demo", VoiceSlot.CHARACTER_MALE_1,
            "line-1", "scene-1", 100,
            dialogue_sha256(request.line.text), 24000, 1200, frozenset(), "0" * 64,
        )
        with self.assertRaisesRegex(ValueError, "timeline start"):
            validate_speech_artifact(request, wrong_timeline, self.capabilities)

    def test_artifact_must_match_sample_rate(self):
        request = SpeechRequest(self.line(), sample_rate_hz=24000)
        artifact = SpeechArtifact(Path("voice.wav"), "speech-demo",
                                  VoiceSlot.CHARACTER_MALE_1, "line-1", "scene-1", 0,
                                  dialogue_sha256(request.line.text), 48000, 1200,
                                  frozenset(), "0" * 64)
        with self.assertRaisesRegex(ValueError, "sample rate"):
            validate_speech_artifact(request, artifact, self.capabilities)


if __name__ == "__main__":
    unittest.main()
