"""AudioMason-TS: Hindi voice-production contracts."""

from .mixer import AudioClip, mix_timeline
from .qc import AudioQCReport, inspect_wav
from .contracts import (
    CHARACTER_VOICES, NARRATOR_VOICES, Expression, NonSpeechEvent,
    Pause, SpeechLineRequest, VoiceProfile, VoiceRole,
)

__all__ = [
    "AudioClip", "mix_timeline", "AudioQCReport", "inspect_wav", "CHARACTER_VOICES", "NARRATOR_VOICES", "Expression",
    "NonSpeechEvent", "Pause", "SpeechLineRequest", "VoiceProfile", "VoiceRole",
]
