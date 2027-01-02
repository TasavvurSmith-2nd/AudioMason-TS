import unittest

from src.speechmason_ts.contracts import (
    DeliveryIntent, DialogueLine, VoiceSlot, dialogue_sha256,
    MANDATORY_PRONUNCIATION_WORDS, MANDATORY_SOUND_MARKERS,
)


class AudioContractTests(unittest.TestCase):
    def test_six_voice_slots_are_fixed(self):
        self.assertEqual(len(VoiceSlot), 6)
        self.assertTrue(VoiceSlot.NARRATOR_MALE.is_narrator)
        self.assertFalse(VoiceSlot.CHARACTER_MALE_1.is_narrator)

    def test_all_ten_mithi_voice_profiles_are_valid(self):
        from src.speechmason_ts.contracts import MITHI_VOICE_PROFILES
        self.assertEqual(len(MITHI_VOICE_PROFILES), 10)
        line = DialogueLine("v1", "s1", "नमस्ते।", VoiceSlot.CHARACTER_MALE_1, 0, voice_profile="siddhant")
        self.assertEqual(line.voice_profile, "siddhant")

    def test_mithi_voice_gender_must_match_role_slot(self):
        with self.assertRaisesRegex(ValueError, "gender does not match"):
            DialogueLine("v1", "s1", "नमस्ते।", VoiceSlot.CHARACTER_MALE_1, 0, voice_profile="vaidehi")

    def test_unknown_mithi_voice_profile_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "ten registered Mithi voices"):
            DialogueLine("v1", "s1", "नमस्ते।", VoiceSlot.CHARACTER_MALE_1, 0, voice_profile="maya")

    def test_hindi_devanagari_line_is_accepted(self):
        line = DialogueLine("l1", "s1", "ज़िंदगी क़रीब है।", VoiceSlot.CHARACTER_MALE_1, 0)
        self.assertEqual(line.language, "hi-IN")

    def test_narration_requires_dedicated_narrator_slot(self):
        line = DialogueLine("n1", "s1", "यह एक कहानी है।", VoiceSlot.NARRATOR_FEMALE, 0,
                            is_narration=True)
        self.assertTrue(line.voice_slot.is_narrator)
        with self.assertRaises(ValueError):
            DialogueLine("n2", "s1", "यह एक कहानी है।", VoiceSlot.CHARACTER_FEMALE_1, 0,
                         is_narration=True)

    def test_narrator_slot_cannot_be_assigned_to_character_line(self):
        with self.assertRaises(ValueError):
            DialogueLine("c1", "s1", "नमस्ते।", VoiceSlot.NARRATOR_MALE, 0)

    def test_latin_transliteration_is_rejected(self):
        with self.assertRaises(ValueError):
            DialogueLine("l1", "s1", "Zindagi kareeb hai", VoiceSlot.CHARACTER_MALE_1, 0)

    def test_non_hindi_language_is_rejected(self):
        with self.assertRaises(ValueError):
            DialogueLine("l1", "s1", "नमस्ते", VoiceSlot.CHARACTER_MALE_1, 0, language="ur")

    def test_negative_timing_is_rejected(self):
        for field in ("pause_before_ms", "pause_after_ms", "fade_in_ms", "fade_out_ms"):
            with self.assertRaises(ValueError):
                DeliveryIntent(**{field: -1})

    def test_character_and_narrator_controls_are_separated(self):
        with self.assertRaisesRegex(ValueError, "narrator_tone"):
            DialogueLine("c1", "s1", "नमस्ते।", VoiceSlot.CHARACTER_MALE_1, 0,
                         delivery=DeliveryIntent(narrator_tone="soft_calm"))
        with self.assertRaisesRegex(ValueError, "character_tone"):
            DialogueLine("n1", "s1", "यह कहानी है।", VoiceSlot.NARRATOR_MALE, 0,
                         is_narration=True, delivery=DeliveryIntent(character_tone="calm"))

    def test_character_pause_and_fades_are_accepted(self):
        line = DialogueLine("c1", "s1", "नमस्ते।", VoiceSlot.CHARACTER_MALE_1, 0,
                            delivery=DeliveryIntent(character_tone="calm", pacing="slow",
                                                    pause_after_ms=250, fade_in_ms=100, fade_out_ms=200))
        self.assertEqual(line.delivery.pacing, "slow")

    def test_narrator_accepts_only_narrator_style_and_pacing(self):
        line = DialogueLine("n1", "s1", "यह कहानी है।", VoiceSlot.NARRATOR_MALE, 0,
                            is_narration=True,
                            delivery=DeliveryIntent(narrator_tone="soft_calm", pacing="fast"))
        self.assertEqual(line.delivery.narrator_tone, "soft_calm")

    def test_script_pauses_and_fades_are_character_only(self):
        with self.assertRaisesRegex(ValueError, "pauses"):
            DialogueLine("n1", "s1", "यह कहानी है।", VoiceSlot.NARRATOR_MALE, 0,
                         is_narration=True, delivery=DeliveryIntent(pause_after_ms=100))
        with self.assertRaisesRegex(ValueError, "fade"):
            DialogueLine("n1", "s1", "यह कहानी है।", VoiceSlot.NARRATOR_MALE, 0,
                         is_narration=True, delivery=DeliveryIntent(fade_in_ms=100))

    def test_source_hash_is_exact(self):
        self.assertNotEqual(dialogue_sha256("क़रीब"), dialogue_sha256("करीब"))

    def test_mandatory_pronunciation_suite_is_present(self):
        self.assertEqual(len(MANDATORY_SOUND_MARKERS), 13)
        self.assertIn("ज़िंदगी", MANDATORY_PRONUNCIATION_WORDS)


if __name__ == "__main__":
    unittest.main()
