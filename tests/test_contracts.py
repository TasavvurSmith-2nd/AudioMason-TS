import unittest

from audiomason.contracts import (
    ALL_VOICES, CHARACTER_VOICES, NARRATOR_VOICES, Expression, PRONUNCIATION_TEST_SET,
    NonSpeechEvent, Pause, SpeechLineRequest, VoiceRole,
)


class VoiceRosterTests(unittest.TestCase):
    def test_exactly_six_voices_with_dedicated_narrators(self):
        self.assertEqual(len(ALL_VOICES), 6)
        self.assertEqual(len(CHARACTER_VOICES), 4)
        self.assertEqual(len(NARRATOR_VOICES), 2)
        self.assertTrue(all(v.role is VoiceRole.CHARACTER for v in CHARACTER_VOICES))
        self.assertTrue(all(v.role is VoiceRole.NARRATOR for v in NARRATOR_VOICES))

    def test_gender_distribution(self):
        self.assertEqual(sum(v.gender == "male" for v in ALL_VOICES), 3)
        self.assertEqual(sum(v.gender == "female" for v in ALL_VOICES), 3)

    def test_devanagari_text_and_known_voice(self):
        line = SpeechLineRequest("line-1", "पिता जी घर आ गए।", "narrator-male")
        self.assertTrue(line.is_narration)
        with self.assertRaises(ValueError):
            SpeechLineRequest("line-2", "pita ji", "narrator-male")

    def test_rejects_latin_mixed_into_devanagari_words(self):
        with self.assertRaises(ValueError):
            SpeechLineRequest("line-3", "पिता ji", "narrator-male")

    def test_expression_controls_are_independent(self):
        expression = Expression(
            pitch_semitones=-3, speed=1.6, suppressed_voice=0.8,
            elongated_spans=(), pauses=(Pause(5, 900, "suspense"),),
        )
        self.assertEqual(expression.speed, 1.6)
        self.assertEqual(expression.pitch_semitones, -3)
        self.assertEqual(expression.pauses[0].kind, "suspense")

    def test_non_speech_events_are_typed(self):
        line = SpeechLineRequest(
            "line-4", "यहाँ कोई है।", "character-female-1",
            non_speech_events=(NonSpeechEvent.COUGH, NonSpeechEvent.WHISTLE),
        )
        self.assertEqual(len(line.non_speech_events), 2)

    def test_pronunciation_challenge_set_contains_required_distinctions(self):
        required = (
            "द", "ध", "ढ", "स", "श", "ज्ञ", "क्ष", "अं",
            "क़", "ख़", "ग़", "फ़", "ज़",
            "ज़िंदगी", "क़रीब", "फ़रिश्ता", "छत", "खिड़की", "पढ़ाई",
        )
        for token in required:
            self.assertIn(token, PRONUNCIATION_TEST_SET)

    def test_fast_delivery_does_not_force_elongation(self):
        expression = Expression(speed=1.8, elongated_spans=())
        self.assertEqual(expression.speed, 1.8)
        self.assertEqual(expression.elongated_spans, ())

    def test_rejects_out_of_range_and_nonfinite_controls(self):
        for kwargs in (
            {"speed": 3.0}, {"heavy_voice": 1.5}, {"speed": float("nan")},
            {"pitch_semitones": float("inf")}, {"confidence": float("nan")},
            {"confidence": True}, {"speed": True},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Expression(**kwargs)

    def test_pause_rejects_boolean_and_fractional_timing(self):
        for args in ((True, 100), (2, 1.5), (-1, 0)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                Pause(*args)

    def test_speech_line_requires_typed_expression_and_events(self):
        with self.assertRaises(ValueError):
            SpeechLineRequest("line", "ठीक है।", "narrator-male", expression=None)
        with self.assertRaises(ValueError):
            SpeechLineRequest("line", "ठीक है।", "narrator-male", non_speech_events=("cough",))


if __name__ == "__main__":
    unittest.main()
