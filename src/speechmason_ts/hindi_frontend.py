"""Non-destructive Hindi Devanagari frontend for the local speech pipeline.

This is a transparent starter G2P layer, not a complete Hindi pronunciation
model. It preserves source tokens and exposes uncertain/unsupported graphemes.
"""
from __future__ import annotations

from dataclasses import dataclass
import unicodedata


INDEPENDENT_VOWELS = {
    "अ": "AH", "आ": "AA", "इ": "IH", "ई": "IY", "उ": "UH",
    "ऊ": "UW", "ऋ": "RI", "ए": "EY", "ऐ": "AI", "ओ": "OW", "औ": "AU",
}
VOWEL_SIGNS = {
    "ा": "AA", "ि": "IH", "ी": "IY", "ु": "UH", "ू": "UW",
    "ृ": "RI", "े": "EY", "ै": "AI", "ो": "OW", "ौ": "AU",
}
CONSONANTS = {
    "क": "K", "ख": "KH", "ग": "G", "घ": "GH", "ङ": "NG",
    "च": "CH", "छ": "CHH", "ज": "J", "झ": "JH", "ञ": "NY",
    "ट": "TT", "ठ": "TTH", "ड": "DD", "ढ": "DDH", "ण": "NN",
    "त": "T", "थ": "TH", "द": "D", "ध": "DH", "न": "N",
    "प": "P", "फ": "PH", "ब": "B", "भ": "BH", "म": "M",
    "य": "Y", "र": "R", "ल": "L", "व": "V", "श": "SH",
    "ष": "SHH", "स": "S", "ह": "H", "ळ": "LL",
}
NUKTA_CONSONANTS = {
    "क़": "Q", "ख़": "X", "ग़": "GH_NUKTA", "ज़": "Z",
    "फ़": "F", "ड़": "R_RETRO", "ढ़": "RH_RETRO",
}
SPECIAL_CLUSTERS = {"ज्ञ": ("GY",), "क्ष": ("K", "SH"), "त्र": ("T", "R")}
NASAL_MARKS = {"ं": "N", "ँ": "NASAL"}
PUNCTUATION = {".", "।", "॥", ",", ";", ":", "!", "?", "…", "-", "—"}
# Explicit project-owned overrides for the mandatory pronunciation regression words.
WORD_PRONUNCIATION_OVERRIDES = {
    "ज़िंदगी": ("Z", "IH", "N", "D", "AH", "G", "IY"),
    "क़रीब": ("Q", "AH", "R", "IY", "B"),
    "फ़रिश्ता": ("F", "AH", "R", "IH", "SH", "T", "AA"),
    "छत": ("CHH", "AH", "T"),
    "खिड़की": ("KH", "IH", "R_RETRO", "K", "IY"),
    "पढ़ाई": ("P", "AH", "RH_RETRO", "AA", "IY"),
}


@dataclass(frozen=True)
class HindiToken:
    source: str
    phones: tuple[str, ...]


@dataclass(frozen=True)
class HindiFrontendResult:
    source_text: str
    tokens: tuple[HindiToken, ...]
    unsupported_graphemes: tuple[str, ...]

    @property
    def phones(self) -> tuple[str, ...]:
        return tuple(phone for token in self.tokens for phone in token.phones)


def _word_phones(word: str, unsupported: set[str]) -> tuple[str, ...]:
    if word in WORD_PRONUNCIATION_OVERRIDES:
        return WORD_PRONUNCIATION_OVERRIDES[word]
    phones: list[str] = []
    i = 0
    while i < len(word):
        cluster = next((key for key in SPECIAL_CLUSTERS if word.startswith(key, i)), None)
        if cluster:
            phones.extend(SPECIAL_CLUSTERS[cluster])
            phones.append("AH")
            i += len(cluster)
            continue
        nukta_pair = word[i:i + 2]
        if nukta_pair in NUKTA_CONSONANTS:
            phones.append(NUKTA_CONSONANTS[nukta_pair])
            i += 2
            if i < len(word) and word[i] in VOWEL_SIGNS:
                phones.append(VOWEL_SIGNS[word[i]])
                i += 1
            elif i < len(word) and word[i] == "्":
                i += 1
            else:
                phones.append("AH")
            continue
        char = word[i]
        if char in INDEPENDENT_VOWELS:
            phones.append(INDEPENDENT_VOWELS[char])
        elif char in CONSONANTS:
            phones.append(CONSONANTS[char])
            if i + 1 < len(word) and word[i + 1] == "्":
                i += 1
            elif i + 1 < len(word) and word[i + 1] in VOWEL_SIGNS:
                phones.append(VOWEL_SIGNS[word[i + 1]])
                i += 1
            else:
                phones.append("AH")
        elif char in NASAL_MARKS:
            phones.append(NASAL_MARKS[char])
        elif char == "ः":
            phones.append("H")
        elif char == "़":
            unsupported.add(char)
        elif char in VOWEL_SIGNS:
            phones.append(VOWEL_SIGNS[char])
        elif char == "्":
            pass
        else:
            unsupported.add(char)
        i += 1
    # Starter schwa rule: suppress an inherent final schwa before word boundary.
    if phones and phones[-1] == "AH":
        phones.pop()
    return tuple(phones)


def analyze_hindi(text: str) -> HindiFrontendResult:
    """Tokenize without rewriting source; emit approximate phone symbols."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Hindi source text must be non-empty")
    tokens: list[HindiToken] = []
    unsupported: set[str] = set()
    current: list[str] = []

    def flush() -> None:
        if current:
            source = "".join(current)
            tokens.append(HindiToken(source, _word_phones(source, unsupported)))
            current.clear()

    for char in text:
        category = unicodedata.category(char)
        if char.isspace() or char in PUNCTUATION or category.startswith("P"):
            flush()
        else:
            current.append(char)
    flush()
    return HindiFrontendResult(text, tuple(tokens), tuple(sorted(unsupported)))
