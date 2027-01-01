"""AudioMason-TS: Hindi voice-production contracts."""

from .mixer import AudioClip, mix_timeline
from .qc import AudioQCReport, inspect_wav
from .handoff import clips_from_handoffs
from .tts import TTSResult, IndicTinyTTSAdapter, CommandTTSAdapter, Maya2NativeTTSAdapter, mithi_tiny, laghu_tts, tiny_voca_indic, maya2_native, CANDIDATE_CAPABILITIES
from .contracts import (
    CHARACTER_VOICES, NARRATOR_VOICES, Expression, NonSpeechEvent,
    Pause, SpeechLineRequest, VoiceProfile, VoiceRole,
)

__all__ = [
    "AudioClip", "mix_timeline", "AudioQCReport", "inspect_wav", "clips_from_handoffs", "CHARACTER_VOICES", "NARRATOR_VOICES", "Expression",
    "NonSpeechEvent", "Pause", "SpeechLineRequest", "VoiceProfile", "VoiceRole", "TTSResult", "IndicTinyTTSAdapter", "CommandTTSAdapter", "Maya2NativeTTSAdapter", "mithi_tiny", "laghu_tts", "tiny_voca_indic", "maya2_native", "CANDIDATE_CAPABILITIES",
]
