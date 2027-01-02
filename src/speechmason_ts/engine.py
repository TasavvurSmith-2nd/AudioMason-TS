"""Replaceable speech-engine boundary; adapters must declare real capabilities."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import wave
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
    execution_device: str = "cpu"
    execution_location: str = "local"

    def __post_init__(self) -> None:
        if not self.engine_id.strip():
            raise ValueError("engine_id is required")
        if "hi-IN" not in self.languages:
            raise ValueError("Phase 1 speech engines must declare Hindi (hi-IN)")
        if not self.voice_slots:
            raise ValueError("at least one voice slot must be declared")
        if not self.supports_exact_text_input:
            raise ValueError("speech engine must accept exact source text")
        if self.execution_device != "cpu" or self.execution_location != "local":
            raise ValueError("SpeechMason engines must execute locally on CPU")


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
    line_id: str
    scene_id: str
    start_ms: int
    source_text_sha256: str
    sample_rate_hz: int
    duration_ms: int
    applied_controls: frozenset[str]
    output_sha256: str
    voice_profile: str | None = None

    def __post_init__(self) -> None:
        if not self.engine_id or not self.path.name or not self.line_id.strip() or not self.scene_id.strip():
            raise ValueError("artifact path, engine_id, line_id and scene_id are required")
        if isinstance(self.start_ms, bool) or not isinstance(self.start_ms, int) or self.start_ms < 0:
            raise ValueError("artifact start_ms must be a non-negative integer")
        if len(self.source_text_sha256) != 64 or any(c not in "0123456789abcdef" for c in self.source_text_sha256.lower()):
            raise ValueError("source_text_sha256 must be a SHA-256 digest")
        if len(self.output_sha256) != 64 or any(c not in "0123456789abcdef" for c in self.output_sha256.lower()):
            raise ValueError("output_sha256 must be a SHA-256 digest")
        if self.duration_ms <= 0 or self.sample_rate_hz <= 0:
            raise ValueError("audio duration and sample rate must be positive")


@runtime_checkable
class SpeechEngine(Protocol):
    @property
    def capabilities(self) -> SpeechCapabilities: ...

    def synthesize(self, request: SpeechRequest) -> SpeechArtifact: ...


def requested_delivery_controls(line: DialogueLine) -> frozenset[str]:
    """Return only explicitly requested DSP controls from the locked Phase 1 scope.

    Default narrator delivery is a profile-selection policy, not a DSP effect.
    Voice/expression identity is carried by the immutable voice_profile field.
    """
    intent = line.delivery
    controls: set[str] = set()
    if line.is_narration and intent.narrator_tone is not None:
        controls.add(intent.narrator_tone)
    elif not line.is_narration and intent.character_tone == "calm":
        controls.add("calm")
    if intent.pacing != "normal":
        controls.add("pacing")
    if intent.pause_before_ms or intent.pause_after_ms:
        controls.add("script_pauses")
    if intent.fade_in_ms:
        controls.add("fade_in")
    if intent.fade_out_ms:
        controls.add("fade_out")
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
    if artifact.line_id != request.line.line_id or artifact.scene_id != request.line.scene_id:
        raise ValueError("artifact line/scene identity does not match request")
    if artifact.start_ms != request.line.start_ms:
        raise ValueError("artifact timeline start does not match request")
    if artifact.voice_profile != request.line.voice_profile:
        raise ValueError("artifact voice profile does not match fixed Director assignment")
    if artifact.source_text_sha256 != dialogue_sha256(request.line.text):
        raise ValueError("artifact source text hash does not match immutable dialogue")
    if artifact.sample_rate_hz != request.sample_rate_hz:
        raise ValueError("artifact sample rate does not match request")
    if not artifact.path.is_file():
        raise ValueError("speech artifact file does not exist")
    if request.output_format == "wav":
        try:
            with wave.open(str(artifact.path), "rb") as audio:
                if (audio.getcomptype() != "NONE" or audio.getsampwidth() != 2
                        or audio.getnchannels() != 1 or audio.getframerate() != request.sample_rate_hz
                        or audio.getnframes() <= 0):
                    raise ValueError("speech WAV must be non-empty mono PCM16 at the requested sample rate")
                measured_duration_ms = round(audio.getnframes() * 1000 / audio.getframerate())
        except (wave.Error, EOFError) as exc:
            raise ValueError("speech artifact is not a readable PCM WAV") from exc
        if abs(measured_duration_ms - artifact.duration_ms) > 1:
            raise ValueError("speech artifact duration does not match its WAV frames")
    digest = hashlib.sha256()
    with artifact.path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != artifact.output_sha256.lower():
        raise ValueError("artifact output SHA-256 does not match generated audio file")
    requested = requested_delivery_controls(request.line)
    if not artifact.applied_controls.issubset(capabilities.delivery_controls):
        raise ValueError("artifact claims controls not declared by engine capabilities")
    if not requested.issubset(artifact.applied_controls):
        raise ValueError("artifact did not apply every requested delivery control")
