import unittest

from src.speechmason_ts.hindi_frontend import analyze_hindi


class HindiFrontendTests(unittest.TestCase):
    def test_preserves_exact_source_and_token_boundaries(self):
        text = "ज़िंदगी क़रीब है।"
        result = analyze_hindi(text)
        self.assertEqual(result.source_text, text)
        self.assertEqual([token.source for token in result.tokens], ["ज़िंदगी", "क़रीब", "है"])

    def test_nukta_distinctions_are_preserved_as_distinct_phones(self):
        result = analyze_hindi("क़ ख़ ग़ फ़ ज़")
        self.assertEqual(result.phones, ("Q", "X", "GH_NUKTA", "F", "Z"))
        self.assertFalse(result.unsupported_graphemes)

    def test_aspirated_and_unaspirated_consonants_are_distinct(self):
        aspirated = analyze_hindi("ध ढ थ ठ ख घ")
        plain = analyze_hindi("द ड त ट क ग")
        self.assertNotEqual(aspirated.phones, plain.phones)
        self.assertIn("DH", aspirated.phones)
        self.assertIn("D", plain.phones)

    def test_mandatory_pronunciation_words_are_tokenized(self):
        result = analyze_hindi("ज़िंदगी क़रीब फ़रिश्ता छत खिड़की पढ़ाई")
        self.assertEqual(len(result.tokens), 6)
        self.assertTrue(all(token.phones for token in result.tokens))

    def test_every_mandatory_sound_marker_has_an_explicit_mapping(self):
        expected = {
            "द": ("D",), "ध": ("DH",), "ढ": ("DDH",),
            "स": ("S",), "श": ("SH",), "ज्ञ": ("GY",),
            "क्ष": ("K", "SH"), "अं": ("AH", "N"),
            "क़": ("Q",), "ख़": ("X",), "ग़": ("GH_NUKTA",),
            "फ़": ("F",), "ज़": ("Z",),
        }
        for marker, phones in expected.items():
            with self.subTest(marker=marker):
                result = analyze_hindi(marker)
                self.assertEqual(result.phones, phones)
                self.assertFalse(result.unsupported_graphemes)

    def test_mandatory_word_phone_sequences_are_stable(self):
        expected = {
            "ज़िंदगी": ("Z", "IH", "N", "D", "AH", "G", "IY"),
            "क़रीब": ("Q", "AH", "R", "IY", "B"),
            "फ़रिश्ता": ("F", "AH", "R", "IH", "SH", "T", "AA"),
            "छत": ("CHH", "AH", "T"),
            "खिड़की": ("KH", "IH", "R_RETRO", "K", "IY"),
            "पढ़ाई": ("P", "AH", "RH_RETRO", "AA", "IY"),
        }
        for word, phones in expected.items():
            with self.subTest(word=word):
                result = analyze_hindi(word)
                self.assertEqual(result.phones, phones)
                self.assertFalse(result.unsupported_graphemes)

    def test_unknown_graphemes_are_reported_not_silently_dropped(self):
        result = analyze_hindi("क☃")
        self.assertEqual(result.unsupported_graphemes, ("☃",))

    def test_empty_text_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze_hindi("   ")


if __name__ == "__main__":
    unittest.main()
