"""AudioMason-TS: Hindi voice-production contracts."""

from .mixer import AudioClip, mix_timeline
from .qc import AudioQCReport, inspect_wav
from .handoff import clips_from_handoffs
from .tts import (TTSResult, IndicTinyTTSAdapter, IndicVoiceTTSAdapter, CommandTTSAdapter,
                  Maya2NativeTTSAdapter, mithi_tiny, mithi_v1_flash, mithi_v2_flash,
                  mithi_v1_edge, laghu_tts, tiny_voca_indic, maya2_native,
                  MossTTSReferenceAdapter, moss_tts_v15, moss_tts_local_v15,
                  CANDIDATE_CAPABILITIES)
from .contracts import (
    ALL_VOICES, CHARACTER_VOICES, NARRATOR_VOICES, PRONUNCIATION_TEST_SET,
    Expression, NonSpeechEvent, Pause, SpeechLineRequest, VoiceProfile, VoiceRole,
)

__all__ = [
    "AudioClip", "mix_timeline", "AudioQCReport", "inspect_wav", "clips_from_handoffs", "ALL_VOICES", "CHARACTER_VOICES", "NARRATOR_VOICES", "PRONUNCIATION_TEST_SET", "Expression",
    "NonSpeechEvent", "Pause", "SpeechLineRequest", "VoiceProfile", "VoiceRole", "TTSResult", "IndicTinyTTSAdapter", "IndicVoiceTTSAdapter", "CommandTTSAdapter",
    "Maya2NativeTTSAdapter", "mithi_tiny", "mithi_v1_flash", "mithi_v2_flash",
    "mithi_v1_edge", "laghu_tts", "tiny_voca_indic", "maya2_native",
    "MossTTSReferenceAdapter", "moss_tts_v15", "moss_tts_local_v15",
    "CANDIDATE_CAPABILITIES",
]
