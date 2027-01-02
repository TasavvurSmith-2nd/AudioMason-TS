"""Model-neutral Phase 1 contracts for Hindi dialogue intake.

Dialogue is immutable. Delivery controls are intentionally limited to the
user-approved character and narrator scope.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import unicodedata
from typing import Optional


MITHI_VOICE_PROFILES = (
    "satvik", "anirban", "nakul", "vasant", "siddhant",
    "charvi", "ahana", "vaidehi", "malini", "jahnavi",
)
MITHI_VOICE_GENDERS = {
    "satvik": "male", "anirban": "male", "nakul": "male",
    "vasant": "male", "siddhant": "male",
    "charvi": "female", "ahana": "female", "vaidehi": "female",
    "malini": "female", "jahnavi": "female",
}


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
    """Only approved Phase 1 delivery controls; defaults preserve neutral speech."""
    character_tone: Optional[str] = None  # neutral or calm; None means neutral
    narrator_tone: Optional[str] = None  # crisp_confident or soft_calm
    pacing: str = "normal"  # normal, slow, fast
    pause_before_ms: int = 0
    pause_after_ms: int = 0
    fade_in_ms: int = 0
    fade_out_ms: int = 0

    def __post_init__(self) -> None:
        if self.character_tone not in (None, "neutral", "calm"):
            raise ValueError("character_tone must be neutral, calm, or None")
        if self.narrator_tone not in (None, "crisp_confident", "soft_calm"):
            raise ValueError("narrator_tone must be crisp_confident, soft_calm, or None")
        if self.pacing not in ("normal", "slow", "fast"):
            raise ValueError("pacing must be normal, slow, or fast")
        for name in ("pause_before_ms", "pause_after_ms", "fade_in_ms", "fade_out_ms"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")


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
    is_narration: bool = False
    voice_profile: Optional[str] = None

    def __post_init__(self) -> None:
        if not isinstance(self.line_id, str) or not self.line_id.strip():
            raise ValueError("line_id is required")
        if not isinstance(self.scene_id, str) or not self.scene_id.strip():
            raise ValueError("scene_id is required")
        if not isinstance(self.voice_slot, VoiceSlot):
            raise ValueError("voice_slot must be one of the six registered VoiceSlot values")
        if not isinstance(self.is_narration, bool):
            raise ValueError("is_narration must be a boolean")
        if self.voice_profile is not None and self.voice_profile not in MITHI_VOICE_PROFILES:
            raise ValueError("voice_profile must be one of the ten registered Mithi voices")
        if self.voice_profile is not None:
            expected_gender = "male" if self.voice_slot in {
                VoiceSlot.CHARACTER_MALE_1, VoiceSlot.CHARACTER_MALE_2, VoiceSlot.NARRATOR_MALE
            } else "female"
            if MITHI_VOICE_GENDERS[self.voice_profile] != expected_gender:
                raise ValueError(f"voice_profile gender does not match {self.voice_slot.value}")
        if self.voice_slot.is_narrator != self.is_narration:
            raise ValueError("narration must use a dedicated narrator slot; character lines must use character slots")
        if not self.text or not self.text.strip():
            raise ValueError("dialogue text cannot be empty")
        if self.language != "hi-IN":
            raise ValueError("Phase 1 supports Hindi (hi-IN) only")
        if isinstance(self.start_ms, bool) or not isinstance(self.start_ms, int) or self.start_ms < 0:
            raise ValueError("start_ms must be a non-negative integer")
        if self.duration_ms is not None and (
            isinstance(self.duration_ms, bool) or not isinstance(self.duration_ms, int) or self.duration_ms <= 0
        ):
            raise ValueError("duration_ms must be a positive integer when supplied")
        if self.is_narration:
            if self.delivery.character_tone is not None:
                raise ValueError("character_tone cannot be set on narrator lines")
            if self.delivery.pause_before_ms or self.delivery.pause_after_ms:
                raise ValueError("script pauses are currently supported only for character lines")
            if self.delivery.fade_in_ms or self.delivery.fade_out_ms:
                raise ValueError("voice fade-in/fade-out is currently supported only for character lines")
        elif self.delivery.narrator_tone is not None:
            raise ValueError("narrator_tone cannot be set on character lines")
        validate_hindi_devanagari(self.text)


def validate_hindi_devanagari(text: str) -> None:
    """Inspect Devanagari input without normalizing or rewriting it."""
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
    """Hash exact UTF-8 source text without Unicode normalization."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


MANDATORY_SOUND_MARKERS = ("द", "ध", "ढ", "स", "श", "ज्ञ", "क्ष", "अं", "क़", "ख़", "ग़", "फ़", "ज़")
MANDATORY_PRONUNCIATION_WORDS = ("ज़िंदगी", "क़रीब", "फ़रिश्ता", "छत", "खिड़की", "पढ़ाई")
