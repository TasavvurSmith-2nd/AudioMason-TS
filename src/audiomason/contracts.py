"""Locked Phase 1 voice roster and model-neutral speech controls."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import StrEnum


class VoiceRole(StrEnum):
    CHARACTER = "character"
    NARRATOR = "narrator"


@dataclass(frozen=True, slots=True)
class VoiceProfile:
    voice_id: str
    gender: str
    role: VoiceRole
    language: str = "hi"
    active: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.voice_id, str) or not self.voice_id.strip():
            raise ValueError("voice_id is required")
        if self.gender not in {"male", "female"}:
            raise ValueError("gender must be male or female")
        if not isinstance(self.role, VoiceRole):
            raise ValueError("role must be a VoiceRole")
        if self.language != "hi":
            raise ValueError("Phase 1 supports Hindi only")
        if type(self.active) is not bool:
            raise ValueError("active must be boolean")


CHARACTER_VOICES = (
    VoiceProfile("character-male-1", "male", VoiceRole.CHARACTER),
    VoiceProfile("character-male-2", "male", VoiceRole.CHARACTER),
    VoiceProfile("character-female-1", "female", VoiceRole.CHARACTER),
    VoiceProfile("character-female-2", "female", VoiceRole.CHARACTER),
)
NARRATOR_VOICES = (
    VoiceProfile("narrator-male", "male", VoiceRole.NARRATOR),
    VoiceProfile("narrator-female", "female", VoiceRole.NARRATOR),
)
ALL_VOICES = CHARACTER_VOICES + NARRATOR_VOICES

# Mandatory pronunciation challenge set; exact word-level scoring will be added
# with the selected Hindi TTS backend and native-speaker reference recordings.
PRONUNCIATION_TEST_SET = (
    "द", "ध", "ढ", "स", "श", "ज्ञ", "क्ष", "अं",
    "क़", "ख़", "ग़", "फ़", "ज़",
    "ज़िंदगी", "क़रीब", "फ़रिश्ता", "छत", "खिड़की", "पढ़ाई", "पिता जी",
)


@dataclass(frozen=True, slots=True)
class Pause:
    at_character: int
    duration_ms: int
    kind: str = "natural"

    def __post_init__(self) -> None:
        if type(self.at_character) is not int or self.at_character < 0:
            raise ValueError("pause position must be a non-negative integer")
        if type(self.duration_ms) is not int or self.duration_ms < 0:
            raise ValueError("pause duration must be a non-negative integer")
        if self.kind not in {"natural", "short", "long", "suspense", "dramatic"}:
            raise ValueError("unsupported pause kind")


@dataclass(frozen=True, slots=True)
class Expression:
    confidence: float | None = None
    whisper: bool = False
    stammer: bool = False
    pitch_semitones: float = 0.0
    speed: float = 1.0
    heavy_voice: float = 0.0
    suppressed_voice: float = 0.0
    elongated_spans: tuple[str, ...] = field(default_factory=tuple)
    pauses: tuple[Pause, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if self.confidence is not None and (
            isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float))
            or not math.isfinite(self.confidence) or not 0.0 <= self.confidence <= 1.0
        ):
            raise ValueError("confidence must be a finite number between 0 and 1")
        numeric = {
            "speed": (self.speed, 0.5, 2.0),
            "pitch_semitones": (self.pitch_semitones, -12.0, 12.0),
            "heavy_voice": (self.heavy_voice, 0.0, 1.0),
            "suppressed_voice": (self.suppressed_voice, 0.0, 1.0),
        }
        for name, (value, lower, upper) in numeric.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not lower <= value <= upper:
                raise ValueError(f"{name} must be a finite number between {lower} and {upper}")
        if type(self.whisper) is not bool or type(self.stammer) is not bool:
            raise ValueError("whisper and stammer must be boolean")
        if not isinstance(self.elongated_spans, tuple) or any(not isinstance(span, str) or not span for span in self.elongated_spans):
            raise ValueError("elongated_spans must be a tuple of non-empty strings")
        if not isinstance(self.pauses, tuple) or any(not isinstance(pause, Pause) for pause in self.pauses):
            raise ValueError("pauses must be a tuple of Pause values")


class NonSpeechEvent(StrEnum):
    COUGH = "cough"
    WHISTLE = "whistle"


@dataclass(frozen=True, slots=True)
class SpeechLineRequest:
    line_id: str
    text: str
    voice_id: str
    expression: Expression = field(default_factory=Expression)
    non_speech_events: tuple[NonSpeechEvent, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not isinstance(self.line_id, str) or not self.line_id.strip() or not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("line_id and Devanagari text are required")
        if self.voice_id not in {voice.voice_id for voice in ALL_VOICES}:
            raise ValueError(f"unknown voice_id: {self.voice_id}")
        if not isinstance(self.expression, Expression):
            raise ValueError("expression must be an Expression")
        if not isinstance(self.non_speech_events, tuple) or any(not isinstance(item, NonSpeechEvent) for item in self.non_speech_events):
            raise ValueError("non_speech_events must contain NonSpeechEvent values")
        letters = [char for char in self.text if char.isalpha()]
        if not letters or any(not (chr(0x0900) <= char <= chr(0x097F)) for char in letters):
            raise ValueError("Phase 1 alphabetic text must use Devanagari")

    @property
    def is_narration(self) -> bool:
        return self.voice_id in {voice.voice_id for voice in NARRATOR_VOICES}
