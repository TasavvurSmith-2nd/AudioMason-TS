"""Replaceable speech-engine boundary; contains no model adapter."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable

from .contracts import DialogueLine, VoiceSlot, dialogue_sha256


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
    @property
    def capabilities(self) -> SpeechCapabilities: ...

    def synthesize(self, request: SpeechRequest) -> SpeechArtifact: ...


def requested_delivery_controls(line: DialogueLine) -> frozenset[str]:
    """Translate non-default delivery intent into explicit capability names."""
    intent = line.delivery
    controls = {
        name for name in ("confidence", "whisper", "cough", "whistle", "stammer",
                          "suppressed", "heavy_deep")
        if getattr(intent, name)
    }
    if intent.pitch is not None:
        controls.add("pitch")
    if intent.rate is not None:
        controls.add("rate")
    if intent.pause_after_ms > 0 or intent.pause_kind is not None:
        controls.add("pause")
    if intent.elongate_text is not None:
        controls.add("elongation")
    return frozenset(controls)


def unsupported_controls(requested: frozenset[str], capabilities: SpeechCapabilities) -> frozenset[str]:
    """Return unsupported controls; never silently pretend to apply them."""
    return requested - capabilities.delivery_controls


def validate_speech_request(request: SpeechRequest, capabilities: SpeechCapabilities) -> None:
    """Fail before synthesis if this engine cannot honour the request."""
    if request.line.language not in capabilities.languages:
        raise ValueError(f"engine does not support language: {request.line.language}")
    if request.line.voice_slot not in capabilities.voice_slots:
        raise ValueError(f"engine does not support voice slot: {request.line.voice_slot.value}")
    unsupported = unsupported_controls(requested_delivery_controls(request.line), capabilities)
    if unsupported:
        raise ValueError("engine does not support requested delivery controls: " + ", ".join(sorted(unsupported)))


def validate_speech_artifact(request: SpeechRequest, artifact: SpeechArtifact,
                             capabilities: SpeechCapabilities) -> None:
    """Verify returned audio metadata against the exact input request."""
    if artifact.engine_id != capabilities.engine_id:
        raise ValueError("artifact engine_id does not match selected engine")
    if artifact.voice_slot != request.line.voice_slot:
        raise ValueError("artifact voice slot does not match request")
    if artifact.source_text_sha256 != dialogue_sha256(request.line.text):
        raise ValueError("artifact source text hash does not match immutable dialogue")
    if artifact.sample_rate_hz != request.sample_rate_hz:
        raise ValueError("artifact sample rate does not match request")
    requested = requested_delivery_controls(request.line)
    if not artifact.applied_controls.issubset(capabilities.delivery_controls):
        raise ValueError("artifact claims controls not declared by engine capabilities")
    if not requested.issubset(artifact.applied_controls):
        raise ValueError("artifact did not apply every requested delivery control")
