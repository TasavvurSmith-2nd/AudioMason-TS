import unittest

from scripts.mithi_pronunciation_suite import SUITE_CASES, SUITE_VERSION
from src.speechmason_ts.mithi_adapter import MithiVoice
from src.speechmason_ts.contracts import (
    MANDATORY_PRONUNCIATION_WORDS,
    MANDATORY_SOUND_MARKERS,
    validate_hindi_devanagari,
)


class MithiPronunciationSuiteTests(unittest.TestCase):
    def test_suite_covers_every_mandatory_sound_marker(self):
        corpus = "".join(text for _, text in SUITE_CASES)
        for marker in MANDATORY_SOUND_MARKERS:
            with self.subTest(marker=marker):
                self.assertIn(marker, corpus)

    def test_suite_covers_every_mandatory_word(self):
        corpus = "".join(text for _, text in SUITE_CASES)
        for word in MANDATORY_PRONUNCIATION_WORDS:
            with self.subTest(word=word):
                self.assertIn(word, corpus)

    def test_suite_cases_are_unique_and_valid_devanagari(self):
        case_ids = [case_id for case_id, _ in SUITE_CASES]
        self.assertEqual(len(case_ids), len(set(case_ids)))
        self.assertTrue(SUITE_VERSION)
        for _, text in SUITE_CASES:
            validate_hindi_devanagari(text)

    def test_suite_generates_six_cases_for_each_of_ten_voices(self):
        self.assertEqual(len(MithiVoice), 10)
        self.assertEqual(len(SUITE_CASES), 6)
        self.assertEqual(len(MithiVoice) * len(SUITE_CASES), 60)


if __name__ == "__main__":
    unittest.main()
