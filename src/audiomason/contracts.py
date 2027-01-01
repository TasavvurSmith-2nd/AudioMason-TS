"""Locked Phase 1 voice roster and model-neutral speech controls."""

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
        if self.gender not in {"male", "female"}:
            raise ValueError("gender must be male or female")
        if self.language != "hi":
            raise ValueError("Phase 1 supports Hindi only")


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
        if self.at_character < 0 or self.duration_ms < 0:
            raise ValueError("pause position and duration must be non-negative")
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
        if self.confidence is not None and not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
        if not 0.5 <= self.speed <= 2.0:
            raise ValueError("speed must be between 0.5x and 2.0x")
        if not -12.0 <= self.pitch_semitones <= 12.0:
            raise ValueError("pitch_semitones must be between -12 and 12")
        if not 0.0 <= self.heavy_voice <= 1.0:
            raise ValueError("heavy_voice must be between 0 and 1")
        if not 0.0 <= self.suppressed_voice <= 1.0:
            raise ValueError("suppressed_voice must be between 0 and 1")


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
        if not self.line_id.strip() or not self.text.strip():
            raise ValueError("line_id and Devanagari text are required")
        if self.voice_id not in {voice.voice_id for voice in ALL_VOICES}:
            raise ValueError(f"unknown voice_id: {self.voice_id}")
        letters = [char for char in self.text if char.isalpha()]
        if not letters or any(not (chr(0x0900) <= char <= chr(0x097F)) for char in letters):
            raise ValueError("Phase 1 alphabetic text must use Devanagari")

    @property
    def is_narration(self) -> bool:
        return self.voice_id in {voice.voice_id for voice in NARRATOR_VOICES}
