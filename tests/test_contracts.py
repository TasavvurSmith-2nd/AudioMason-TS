import unittest

from src.audiomason_ts.contracts import (
    DeliveryIntent, DialogueLine, VoiceSlot, dialogue_sha256,
    MANDATORY_PRONUNCIATION_WORDS, MANDATORY_SOUND_MARKERS,
)


class AudioContractTests(unittest.TestCase):
    def test_six_voice_slots_are_fixed(self):
        self.assertEqual(len(VoiceSlot), 6)
        self.assertTrue(VoiceSlot.NARRATOR_MALE.is_narrator)
        self.assertFalse(VoiceSlot.CHARACTER_MALE_1.is_narrator)

    def test_hindi_devanagari_line_is_accepted(self):
        line = DialogueLine("l1", "s1", "ज़िंदगी क़रीब है।", VoiceSlot.CHARACTER_MALE_1, 0)
        self.assertEqual(line.language, "hi-IN")

    def test_latin_transliteration_is_rejected(self):
        with self.assertRaises(ValueError):
            DialogueLine("l1", "s1", "Zindagi kareeb hai", VoiceSlot.CHARACTER_MALE_1, 0)

    def test_non_hindi_language_is_rejected(self):
        with self.assertRaises(ValueError):
            DialogueLine("l1", "s1", "नमस्ते", VoiceSlot.CHARACTER_MALE_1, 0, language="ur")

    def test_optional_elongation_must_match_source_text(self):
        with self.assertRaises(ValueError):
            DialogueLine("l1", "s1", "सागर", VoiceSlot.CHARACTER_MALE_1, 0,
                         delivery=DeliveryIntent(elongate_text="समंदर"))

    def test_source_hash_is_exact(self):
        self.assertNotEqual(dialogue_sha256("क़रीब"), dialogue_sha256("करीब"))

    def test_mandatory_pronunciation_suite_is_present(self):
        self.assertEqual(len(MANDATORY_SOUND_MARKERS), 13)
        self.assertIn("ज़िंदगी", MANDATORY_PRONUNCIATION_WORDS)


if __name__ == "__main__":
    unittest.main()
