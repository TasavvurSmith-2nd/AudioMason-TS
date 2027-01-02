"""Local-CPU adapter for the upstream Mithi v2 Flash runtime.

The upstream model is downloaded into a runner-local directory and imported
in place. No model code or weights are copied into this repository.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import importlib.util
import math
from pathlib import Path
from types import ModuleType
from typing import Any, Callable

from .contracts import DialogueLine


MODEL_ID = "Oomni/mithi-v2-flash"
SAMPLE_RATE_HZ = 24000
LANGUAGE = "hi"


class MithiVoice(str, Enum):
    SATVIK = "satvik"
    ANIRBAN = "anirban"
    NAKUL = "nakul"
    VASANT = "vasant"
    SIDDHANT = "siddhant"
    CHARVI = "charvi"
    AHANA = "ahana"
    VAIDEHI = "vaidehi"
    MALINI = "malini"
    JAHNAVI = "jahnavi"


VOICE_GENDER = {
    MithiVoice.SATVIK: "male",
    MithiVoice.ANIRBAN: "male",
    MithiVoice.NAKUL: "male",
    MithiVoice.VASANT: "male",
    MithiVoice.SIDDHANT: "male",
    MithiVoice.CHARVI: "female",
    MithiVoice.AHANA: "female",
    MithiVoice.VAIDEHI: "female",
    MithiVoice.MALINI: "female",
    MithiVoice.JAHNAVI: "female",
}


@dataclass(frozen=True)
class MithiRuntimeConfig:
    model_dir: Path
    cpu_threads: int = 2

    def __post_init__(self) -> None:
        if self.cpu_threads < 1:
            raise ValueError("cpu_threads must be at least 1")
        if not self.model_dir.is_dir():
            raise FileNotFoundError(f"Mithi model directory not found: {self.model_dir}")
        if not (self.model_dir / "run.py").is_file():
            raise FileNotFoundError("Mithi model directory must contain upstream run.py")


class MithiAdapter:
    """Thin adapter around upstream Mithi; always pins inference to CPU."""

    engine_id = "mithi-v2-flash-local-cpu"

    def __init__(
        self,
        config: MithiRuntimeConfig,
        *,
        model: Any | None = None,
        torch_module: Any | None = None,
        module_loader: Callable[[Path], ModuleType] | None = None,
    ) -> None:
        self.config = config
        if torch_module is None:
            try:
                import torch as torch_module  # type: ignore[no-redef]
            except ImportError as exc:
                raise RuntimeError("PyTorch is required for Mithi CPU inference") from exc
        self._torch = torch_module
        self._torch.set_num_threads(config.cpu_threads)
        self._torch.set_num_interop_threads(1)

        if model is None:
            loader = module_loader or self._load_upstream_module
            upstream = loader(config.model_dir / "run.py")
            model_type = getattr(upstream, "Mithi", None)
            if model_type is None:
                raise RuntimeError("upstream run.py does not expose Mithi")
            model = model_type(config.model_dir, device="cpu")
        self._model = model
        self._validate_runtime()

    @staticmethod
    def _load_upstream_module(run_py: Path) -> ModuleType:
        spec = importlib.util.spec_from_file_location("mithi_upstream_runtime", run_py)
        if spec is None or spec.loader is None:
            raise RuntimeError("could not load upstream Mithi run.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def _validate_runtime(self) -> None:
        device = getattr(self._model, "dev", None)
        if device is not None and str(device).lower() not in {"cpu", "device(type='cpu')"}:
            raise RuntimeError(f"Mithi runtime is not on CPU: {device}")
        voices = getattr(self._model, "voices", None)
        if voices is not None:
            available = {str(v).lower() for v in voices}
            expected = {v.value for v in MithiVoice}
            if not expected.issubset(available):
                missing = sorted(expected - available)
                raise RuntimeError("Mithi runtime is missing voices: " + ", ".join(missing))

    @property
    def voices(self) -> tuple[MithiVoice, ...]:
        return tuple(MithiVoice)

    def synthesize(self, text: str, voice: MithiVoice | str):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Hindi dialogue text is required")
        if not any("\u0900" <= char <= "\u097f" for char in text):
            raise ValueError("Mithi Phase 1 input must contain Devanagari text")
        try:
            selected_voice = MithiVoice(voice)
        except ValueError as exc:
            raise ValueError(f"unsupported Mithi voice: {voice}") from exc

        audio = self._model.synthesize(text, lang=LANGUAGE, voice=selected_voice.value)
        if audio is None or len(audio) == 0:
            raise RuntimeError("Mithi returned empty audio")
        # Reject NaN/Inf and silent/invalid output; do not silently repair model output.
        try:
            values = audio.tolist() if hasattr(audio, "tolist") else list(audio)
            if not all(math.isfinite(float(value)) for value in values):
                raise RuntimeError("Mithi returned non-finite audio samples")
            if not any(float(value) != 0.0 for value in values):
                raise RuntimeError("Mithi returned silent audio")
        except TypeError as exc:
            raise RuntimeError("Mithi returned an unsupported audio array") from exc
        return audio

    def synthesize_line(self, line: DialogueLine):
        """Synthesize an immutable Director line using its assigned fixed profile."""
        if line.voice_profile is None:
            raise ValueError("Director line must include an explicit voice_profile")
        return self.synthesize(line.text, line.voice_profile)

    def save_wav(self, text: str, voice: MithiVoice | str, output_path: Path) -> Path:
        if output_path.suffix.lower() != ".wav":
            raise ValueError("Mithi adapter exports WAV only")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        audio = self.synthesize(text, voice)
        self._model.save(audio, str(output_path))
        if not output_path.is_file() or output_path.stat().st_size <= 44:
            raise RuntimeError("Mithi did not produce a valid non-empty WAV file")
        return output_path
