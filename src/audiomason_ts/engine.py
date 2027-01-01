"""Replaceable speech-engine boundary; intentionally contains no model adapter.

Implementations are selected only after separate feasibility and user approval.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Protocol, runtime_checkable

from .contracts import DialogueLine, VoiceSlot


@dataclass(frozen=True)
class SpeechCapabilities:
    engine_id: str
    languages: frozenset[str]
    voice_slots: frozenset[VoiceSlot]
    delivery_controls: frozenset[str]
    supports_exact_text_input: bool
    supports_reference_voice: bool = False

    def __post_init__(self) -> None:
        if not self.engine_id.strip():
            raise ValueError("engine_id is required")
        if "hi-IN" not in self.languages:
            raise ValueError("Phase 1 speech engines must declare Hindi (hi-IN)")
        if not self.voice_slots:
            raise ValueError("at least one voice slot must be declared")
        if not self.supports_exact_text_input:
            raise ValueError("speech engine must accept exact source text")


@dataclass(frozen=True)
class SpeechRequest:
    line: DialogueLine
    output_format: str = "wav"
    sample_rate_hz: int = 24000

    def __post_init__(self) -> None:
        if self.output_format not in {"wav", "flac"}:
            raise ValueError("Phase 1 speech output must be wav or flac")
        if self.sample_rate_hz not in {16000, 22050, 24000, 44100, 48000}:
            raise ValueError("unsupported sample rate")


@dataclass(frozen=True)
class SpeechArtifact:
    path: Path
    engine_id: str
    voice_slot: VoiceSlot
    source_text_sha256: str
    sample_rate_hz: int
    duration_ms: int
    applied_controls: frozenset[str]

    def __post_init__(self) -> None:
        if not self.engine_id or not self.path.name:
            raise ValueError("artifact path and engine_id are required")
        if len(self.source_text_sha256) != 64:
            raise ValueError("source_text_sha256 must be a SHA-256 digest")
        if self.duration_ms <= 0 or self.sample_rate_hz <= 0:
            raise ValueError("audio duration and sample rate must be positive")


@runtime_checkable
class SpeechEngine(Protocol):
    """A backend must explicitly declare capability before receiving work."""

    @property
    def capabilities(self) -> SpeechCapabilities: ...

    def synthesize(self, request: SpeechRequest) -> SpeechArtifact: ...


def unsupported_controls(
    requested: frozenset[str], capabilities: SpeechCapabilities
) -> frozenset[str]:
    """Return unsupported requested controls; never silently pretend to apply them."""
    return requested - capabilities.delivery_controls
