"""Model-neutral Phase 1 contracts for Hindi dialogue intake.

This module deliberately does not synthesize speech or adapt candidate models.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import unicodedata
from typing import Optional


class VoiceSlot(str, Enum):
    CHARACTER_MALE_1 = "character_male_1"
    CHARACTER_MALE_2 = "character_male_2"
    CHARACTER_FEMALE_1 = "character_female_1"
    CHARACTER_FEMALE_2 = "character_female_2"
    NARRATOR_MALE = "narrator_male"
    NARRATOR_FEMALE = "narrator_female"

    @property
    def is_narrator(self) -> bool:
        return self in {VoiceSlot.NARRATOR_MALE, VoiceSlot.NARRATOR_FEMALE}


@dataclass(frozen=True)
class DeliveryIntent:
    """Line-level intent; backend support must be checked separately."""

    confidence: bool = False
    whisper: bool = False
    cough: bool = False
    whistle: bool = False
    stammer: bool = False
    suppressed: bool = False
    heavy_deep: bool = False
    pitch: Optional[str] = None  # "high", "normal", or "low"
    rate: Optional[str] = None  # "fast", "normal", or "slow"
    pause_after_ms: int = 0
    pause_kind: Optional[str] = None  # short, long, suspense, dramatic, silence
    elongate_text: Optional[str] = None  # exact selected substring; optional

    def __post_init__(self) -> None:
        if self.pitch not in (None, "high", "normal", "low"):
            raise ValueError("pitch must be high, normal, low, or None")
        if self.rate not in (None, "fast", "normal", "slow"):
            raise ValueError("rate must be fast, normal, slow, or None")
        if self.pause_kind not in (None, "short", "long", "suspense", "dramatic", "silence"):
            raise ValueError("unsupported pause_kind")
        if self.pause_after_ms < 0:
            raise ValueError("pause_after_ms cannot be negative")


@dataclass(frozen=True)
class DialogueLine:
    line_id: str
    scene_id: str
    text: str
    voice_slot: VoiceSlot
    start_ms: int
    duration_ms: Optional[int] = None
    delivery: DeliveryIntent = DeliveryIntent()
    language: str = "hi-IN"

    def __post_init__(self) -> None:
        if not self.line_id.strip() or not self.scene_id.strip():
            raise ValueError("line_id and scene_id are required")
        if not self.text or not self.text.strip():
            raise ValueError("dialogue text cannot be empty")
        if self.language != "hi-IN":
            raise ValueError("Phase 1 supports Hindi (hi-IN) only")
        if self.start_ms < 0:
            raise ValueError("start_ms cannot be negative")
        if self.duration_ms is not None and self.duration_ms <= 0:
            raise ValueError("duration_ms must be positive when supplied")
        if self.delivery.elongate_text and self.delivery.elongate_text not in self.text:
            raise ValueError("elongate_text must be an exact substring of dialogue")
        validate_hindi_devanagari(self.text)


def validate_hindi_devanagari(text: str) -> None:
    """Require Devanagari letters and reject Latin-script dialogue.

    Text is inspected but never normalized or rewritten. Nukta and combining
    marks are retained exactly as supplied.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be a non-empty string")
    has_devanagari_letter = False
    for char in text:
        name = unicodedata.name(char, "")
        category = unicodedata.category(char)
        if "DEVANAGARI" in name and category.startswith("L"):
            has_devanagari_letter = True
        if "LATIN" in name and category.startswith("L"):
            raise ValueError("Phase 1 dialogue must use Devanagari, not Latin transliteration")
    if not has_devanagari_letter:
        raise ValueError("dialogue must contain Devanagari letters")


def dialogue_sha256(text: str) -> str:
    """Hash the exact UTF-8 source string; do not normalize it first."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


MANDATORY_SOUND_MARKERS = ("द", "ध", "ढ", "स", "श", "ज्ञ", "क्ष", "अं", "क़", "ख़", "ग़", "फ़", "ज़")
MANDATORY_PRONUNCIATION_WORDS = ("ज़िंदगी", "क़रीब", "फ़रिश्ता", "छत", "खिड़की", "पढ़ाई")
