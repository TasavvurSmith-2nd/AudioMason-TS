"""Voice-only Hindi TTS candidate adapters.

No effects, vocalizations, SFX, BGM, mixing, or dialogue rewriting live here.
Each adapter accepts immutable Devanagari text and writes a WAV file.
"""
from __future__ import annotations

import importlib
import os
import subprocess
import sys
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .contracts import SpeechLineRequest


@dataclass(frozen=True, slots=True)
class TTSResult:
    candidate: str
    voice: str
    output_path: Path
    sample_rate: int
    channels: int
    duration_seconds: float


class TTSAdapter(Protocol):
    candidate_id: str

    def available_voices(self) -> tuple[str, ...]: ...
    def synthesize(self, request: SpeechLineRequest, voice: str, output_path: str | Path) -> TTSResult: ...


def _inspect_output(candidate: str, voice: str, output_path: str | Path) -> TTSResult:
    path = Path(output_path)
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"{candidate} did not create a WAV file: {path}")
    try:
        with wave.open(str(path), "rb") as wav:
            if wav.getcomptype() != "NONE" or wav.getsampwidth() not in (2, 4):
                raise RuntimeError("TTS output must be uncompressed 16-bit or 32-bit PCM WAV")
            rate, channels, frames = wav.getframerate(), wav.getnchannels(), wav.getnframes()
            if rate <= 0 or channels not in (1, 2) or frames <= 0:
                raise RuntimeError("TTS output has invalid audio dimensions")
            return TTSResult(candidate, voice, path, rate, channels, frames / rate)
    except wave.Error as exc:
        raise RuntimeError(f"{candidate} output is not a readable WAV file") from exc


class CommandTTSAdapter:
    """Runs a model's documented local CLI without changing supplied text."""

    def __init__(
        self, candidate_id: str, model_dir: str | Path, voices: tuple[str, ...],
        argv_builder, *, python: str = sys.executable, timeout_seconds: int = 900,
    ) -> None:
        self.candidate_id = candidate_id
        self.model_dir = Path(model_dir).expanduser().resolve()
        self._voices = voices
        self.argv_builder = argv_builder
        self.python = python
        self.timeout_seconds = timeout_seconds

    def available_voices(self) -> tuple[str, ...]:
        return self._voices

    def synthesize(self, request: SpeechLineRequest, voice: str, output_path: str | Path) -> TTSResult:
        if voice not in self._voices:
            raise ValueError(f"Unsupported {self.candidate_id} voice: {voice}")
        if not self.model_dir.is_dir():
            raise FileNotFoundError(f"Model directory not found: {self.model_dir}")
        output = Path(output_path).expanduser().resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="audiomason-tts-") as temp:
            text_file = Path(temp) / "line.txt"
            text_file.write_text(request.text, encoding="utf-8")
            argv = self.argv_builder(self.python, self.model_dir, text_file, output, voice, request.text)
            subprocess.run(
                argv, cwd=self.model_dir, check=True, timeout=self.timeout_seconds,
                capture_output=True, text=True,
            )
        return _inspect_output(self.candidate_id, voice, output)


class IndicTinyTTSAdapter:
    """Adapter for sulabhkatiyar/indic-tiny-tts-hindi Python package."""

    candidate_id = "indic-tiny-tts-hindi"

    def __init__(self, model_id: str = "sulabhkatiyar/indic-tiny-tts-hindi", device: str = "cpu") -> None:
        self.model_id = model_id
        self.device = device
        self._model = None

    def available_voices(self) -> tuple[str, ...]:
        return ("male", "female")

    def _load(self):
        if self._model is None:
            module = importlib.import_module("indic_tiny_tts")
            model_type = getattr(module, "TinyTTS")
            self._model = model_type.from_pretrained(self.model_id, device=self.device)
        return self._model

    def synthesize(self, request: SpeechLineRequest, voice: str, output_path: str | Path) -> TTSResult:
        if voice not in self.available_voices():
            raise ValueError(f"Unsupported Indic Tiny voice: {voice}")
        output = Path(output_path).expanduser().resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        model = self._load()
        audio = model.synthesize(request.text, voice=voice)
        model.save_wav(audio, str(output))
        return _inspect_output(self.candidate_id, voice, output)


def mithi_tiny(model_dir: str | Path, *, threads: int = 2) -> CommandTTSAdapter:
    return CommandTTSAdapter(
        "mithi-tiny", model_dir, ("satvik", "charvi"),
        lambda py, root, text_file, out, voice, text: [
            py, "run.py", "--device", "cpu", "--threads", str(threads),
            "--lang", "hi", "--voice", voice, "--text", text, "--out", str(out),
        ],
    )


def laghu_tts(model_dir: str | Path, *, voice_clone_ids: tuple[str, ...] = ()) -> CommandTTSAdapter:
    return CommandTTSAdapter(
        "laghu-tts-7m-hindi", model_dir, ("male", "female", *voice_clone_ids),
        lambda py, root, text_file, out, voice, text: [
            py, "speak.py", "--text-file", str(text_file), "--voice", voice, "--out", str(out),
        ],
    )


def tiny_voca_indic(model_dir: str | Path, *, style: str = "neutral") -> CommandTTSAdapter:
    return CommandTTSAdapter(
        "tiny-voca-indic-30m", model_dir, ("female",),
        lambda py, root, text_file, out, voice, text: [
            py, "speak.py", text, "--style", style, "--out", str(out),
        ],
    )


def maya2_native(model_dir: str | Path, command: tuple[str, ...] | None = None) -> CommandTTSAdapter:
    """Maya 2 Native adapter using an explicit user-installed CLI command template.

    The upstream runtime is CUDA/Linux-oriented and its CLI contract can vary by
    release. No undocumented invocation is guessed. Template tokens:
    {python}, {text_file}, {output}, {voice}, {text}, {model_dir}.
    """
    if not command:
        raise ValueError("Provide a verified Maya 2 Native CLI command for the installed release")
    def build(py, root, text_file, out, voice, text):
        values = {
            "{python}": py, "{text_file}": str(text_file), "{output}": str(out),
            "{voice}": voice, "{text}": text, "{model_dir}": str(root),
        }
        return [next((v + part[len(k):] for k, v in values.items() if part.startswith(k)), part)
                for part in command]
    return CommandTTSAdapter(
        "maya2-native", model_dir,
        ("ritvik", "shaunak", "ishwari", "vrinda"),
        build,
    )


CANDIDATE_CAPABILITIES = {
    "indic-tiny-tts-hindi": {"voices": ("male", "female"), "language": "hi"},
    "laghu-tts-7m-hindi": {"voices": ("male", "female"), "language": "hi"},
    "maya2-native": {"voices": ("ritvik", "shaunak", "ishwari", "vrinda"), "language": "hi"},
    "tiny-voca-indic-30m": {"voices": ("female",), "language": "hi"},
    "mithi-tiny": {"voices": ("satvik", "charvi"), "language": "hi"},
}
