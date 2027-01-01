"""Provider adapter boundary. No TTS provider is selected or bundled yet."""

from typing import Protocol

from .contracts import SpeechLineRequest


class SpeechResult(Protocol):
    audio_bytes: bytes
    sample_rate: int
    duration_ms: int
    provider: str
    model: str


class TTSAdapter(Protocol):
    """Implement this protocol only after a Hindi model passes voice/pronunciation QC."""

    def generate(self, request: SpeechLineRequest) -> SpeechResult:
        """Generate one speech line without changing its supplied text."""
        ...
