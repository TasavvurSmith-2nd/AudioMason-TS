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

from .contracts import Expression, SpeechLineRequest


@dataclass(frozen=True, slots=True)
class TTSResult:
    candidate: str
    voice: str
    output_path: Path
    sample_rate: int
    channels: int
    duration_seconds: float


def _validate_tts_request(request: SpeechLineRequest) -> None:
    """Fail closed until a candidate explicitly implements expressive controls."""
    if request.non_speech_events:
        raise NotImplementedError(
            "Non-speech vocalizations are not part of the Phase 1 TTS adapter path"
        )
    if request.expression != Expression():
        raise NotImplementedError(
            "This TTS candidate has not demonstrated the requested expression controls"
        )



def _fresh_output_path(output_path: str | Path) -> Path:
    """Prepare a destination so stale audio can never masquerade as a fresh render."""
    output = Path(output_path).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        if not output.is_file():
            raise ValueError(f"Audio output path is not a regular file: {output}")
        output.unlink()
    return output


class TTSAdapter(Protocol):
    candidate_id: str

    def available_voices(self) -> tuple[str, ...]: ...
    def synthesize(self, request: SpeechLineRequest, voice: str, output_path: str | Path) -> TTSResult: ...


def _inspect_output(candidate: str, voice: str, output_path: str | Path) -> TTSResult:
    """Validate and normalize every candidate to the shared 24 kHz mono PCM16 contract."""
    path = Path(output_path)
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"{candidate} did not create a WAV file: {path}")
    try:
        with wave.open(str(path), "rb") as wav:
            rate, channels, width = wav.getframerate(), wav.getnchannels(), wav.getsampwidth()
            frames = wav.getnframes()
            if wav.getcomptype() != "NONE" or rate <= 0 or channels not in (1, 2) or frames <= 0:
                raise RuntimeError("TTS output has invalid WAV encoding or audio dimensions")
            if width != 2:
                raise RuntimeError("TTS output must be uncompressed 16-bit PCM WAV")
            expected_bytes = frames * channels * width
            actual_bytes = 0
            while actual_bytes < expected_bytes:
                chunk = wav.readframes(min(65536, frames - actual_bytes // (channels * width)))
                if not chunk:
                    break
                actual_bytes += len(chunk)
            if actual_bytes != expected_bytes:
                raise RuntimeError("TTS output WAV is truncated or has an incomplete PCM frame payload")
            needs_normalization = rate != 24000 or channels != 1
        if needs_normalization:
            try:
                import torch
                import torchaudio
            except ImportError as exc:
                raise RuntimeError(
                    "TTS output must be normalized to 24 kHz mono PCM16; "
                    "install torch and torchaudio for this candidate output"
                ) from exc
            waveform, source_rate = torchaudio.load(str(path))
            if (
                waveform.numel() == 0
                or not isinstance(source_rate, int)
                or isinstance(source_rate, bool)
                or source_rate <= 0
                or not bool(torch.isfinite(waveform).all())
            ):
                raise RuntimeError("TTS candidate returned an empty, invalid, or non-finite waveform")
            if waveform.shape[0] > 1:
                waveform = waveform.mean(dim=0, keepdim=True)
            if source_rate != 24000:
                waveform = torchaudio.functional.resample(waveform, source_rate, 24000)
            waveform = torch.clamp(waveform, -1.0, 1.0)
            torchaudio.save(
                str(path), waveform, 24000, encoding="PCM_S", bits_per_sample=16
            )
        with wave.open(str(path), "rb") as wav:
            if wav.getcomptype() != "NONE" or wav.getsampwidth() != 2:
                raise RuntimeError("TTS output must be uncompressed 16-bit PCM WAV")
            rate, channels, frames = wav.getframerate(), wav.getnchannels(), wav.getnframes()
            if rate != 24000 or channels != 1 or frames <= 0:
                raise RuntimeError("TTS output failed 24 kHz mono PCM16 normalization")
            return TTSResult(candidate, voice, path, rate, channels, frames / rate)
    except (wave.Error, EOFError, OSError) as exc:
        raise RuntimeError(f"{candidate} output is not a readable WAV file") from exc


class CommandTTSAdapter:
    """Runs a model's documented local CLI without changing supplied text."""

    def __init__(
        self, candidate_id: str, model_dir: str | Path, voices: tuple[str, ...],
        argv_builder, *, python: str = sys.executable, timeout_seconds: int = 900,
    ) -> None:
        if not isinstance(candidate_id, str) or not candidate_id.strip():
            raise ValueError("candidate_id is required")
        if not isinstance(voices, tuple) or not voices or any(
            not isinstance(item, str) or not item.strip() for item in voices
        ):
            raise ValueError("voices must be a non-empty tuple of voice identifiers")
        if len(voices) != len(set(voices)):
            raise ValueError("voice identifiers must be unique")
        if not callable(argv_builder):
            raise ValueError("argv_builder must be callable")
        self.candidate_id = candidate_id
        self.model_dir = Path(model_dir).expanduser().resolve()
        self._voices = voices
        if type(timeout_seconds) is not int or timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be a positive integer")
        if not isinstance(candidate_id, str) or not candidate_id.strip():
            raise ValueError("candidate_id is required")
        if not isinstance(python, str) or not python.strip():
            raise ValueError("python executable is required")
        self.argv_builder = argv_builder
        self.python = python
        self.timeout_seconds = timeout_seconds

    def available_voices(self) -> tuple[str, ...]:
        return self._voices

    def synthesize(self, request: SpeechLineRequest, voice: str, output_path: str | Path) -> TTSResult:
        _validate_tts_request(request)
        if voice not in self._voices:
            raise ValueError(f"Unsupported {self.candidate_id} voice: {voice}")
        if not self.model_dir.is_dir():
            raise FileNotFoundError(f"Model directory not found: {self.model_dir}")
        output = _fresh_output_path(output_path)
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
        if not isinstance(model_id, str) or not model_id.strip():
            raise ValueError("model_id is required")
        if not isinstance(device, str) or not device.strip():
            raise ValueError("device is required")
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
        _validate_tts_request(request)
        if voice not in self.available_voices():
            raise ValueError(f"Unsupported Indic Tiny voice: {voice}")
        output = _fresh_output_path(output_path)
        model = self._load()
        audio = model.synthesize(request.text, voice=voice)
        model.save_wav(audio, str(output))
        return _inspect_output(self.candidate_id, voice, output)


def mithi_tiny(model_dir: str | Path, *, threads: int = 2) -> CommandTTSAdapter:
    """Mithi Tiny's documented local CLI adapter."""
    if type(threads) is not int or threads <= 0:
        raise ValueError("threads must be a positive integer")
    return CommandTTSAdapter(
        "mithi-tiny", model_dir, ("satvik", "charvi"),
        lambda py, root, text_file, out, voice, text: [
            py, "run.py", "--device", "cpu", "--threads", str(threads),
            "--lang", "hi", "--voice", voice, "--text", text, "--out", str(out),
        ],
    )


def laghu_tts(model_dir: str | Path, *, voice_clone_ids: tuple[str, ...] = ()) -> CommandTTSAdapter:
    """Laghu's documented local CLI adapter."""
    if not isinstance(voice_clone_ids, tuple) or any(
        not isinstance(item, str) or not item.strip() or item in {"male", "female"}
        for item in voice_clone_ids
    ):
        raise ValueError("voice_clone_ids must be a tuple of unique non-empty custom voice IDs")
    if len(voice_clone_ids) != len(set(voice_clone_ids)):
        raise ValueError("voice_clone_ids must be unique and must not contain duplicates")
    return CommandTTSAdapter(
        "laghu-tts-7m-hindi", model_dir, ("male", "female", *voice_clone_ids),
        lambda py, root, text_file, out, voice, text: [
            py, "speak.py", "--text-file", str(text_file), "--voice", voice, "--out", str(out),
        ],
    )


def tiny_voca_indic(model_dir: str | Path, *, style: str = "neutral") -> CommandTTSAdapter:
    """Tiny Voca CLI: voice is the language code, not a gender identity."""
    allowed_styles = ("neutral", "conv", "happy", "sad", "anger", "fear", "surprise", "disgust")
    if style not in allowed_styles:
        raise ValueError(f"Unsupported Tiny Voca style: {style}")
    return CommandTTSAdapter(
        "tiny-voca-indic-30m", model_dir, ("hi",),
        lambda py, root, text_file, out, voice, text: [
            py, "speak.py", text, "--voice", voice, "--style", style, "--out", str(out),
        ],
    )


class Maya2NativeTTSAdapter:
    """Maya 2 Native's documented Python API adapter (CUDA/Linux runtime)."""

    candidate_id = "maya2-native"
    VOICES = (
        "Ahana", "Vaidehi", "Malini", "Charvi", "Jahnavi", "Anirban", "Nakul",
        "Vasant", "Siddhant", "Satvik", "Abhay", "Nivedita", "Ishwari", "Ritvik",
        "Vrinda", "Sreekar", "Kayal", "Shaunak", "Akshat", "Tanushree",
    )

    def __init__(self, model_id: str = "maya-research/maya2-native", max_seats: int = 1) -> None:
        if not isinstance(model_id, str) or not model_id.strip():
            raise ValueError("model_id is required")
        if type(max_seats) is not int or max_seats <= 0:
            raise ValueError("max_seats must be a positive integer")
        self.model_id = model_id
        self.max_seats = max_seats
        self._model = None

    def available_voices(self) -> tuple[str, ...]:
        return self.VOICES

    def _load(self):
        if self._model is None:
            module = importlib.import_module("maya3")
            model_type = getattr(module, "Maya3TTS")
            self._model = model_type.from_pretrained(self.model_id, max_seats=self.max_seats)
        return self._model

    def synthesize(self, request: SpeechLineRequest, voice: str, output_path: str | Path) -> TTSResult:
        _validate_tts_request(request)
        if voice.casefold() not in {item.casefold() for item in self.VOICES}:
            raise ValueError(f"Unsupported Maya 2 Native voice: {voice}")
        selected = next(item for item in self.VOICES if item.casefold() == voice.casefold())
        output = _fresh_output_path(output_path)
        model = self._load()
        audio = model.generate(request.text, lang="hi", voice=selected, normalize=True)
        try:
            import numpy as np
        except ImportError as exc:
            raise RuntimeError("Maya 2 Native adapter requires NumPy") from exc
        pcm = np.asarray(audio, dtype=np.float32).reshape(-1)
        if pcm.size == 0 or not np.isfinite(pcm).all():
            raise RuntimeError("Maya 2 Native returned empty or non-finite audio")
        pcm = np.clip(pcm, -1.0, 1.0)
        pcm16 = (pcm * 32767.0).astype("<i2")
        with wave.open(str(output), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(24000)
            wav.writeframes(pcm16.tobytes())
        return _inspect_output(self.candidate_id, selected, output)

    def close(self) -> None:
        if self._model is not None:
            self._model.close()
            self._model = None


def maya2_native(model_id: str = "maya-research/maya2-native", *, max_seats: int = 1) -> Maya2NativeTTSAdapter:
    return Maya2NativeTTSAdapter(model_id=model_id, max_seats=max_seats)




MITHI_VOICES = (
    "satvik", "anirban", "nakul", "vasant", "siddhant",
    "charvi", "ahana", "vaidehi", "malini", "jahnavi",
)


def _mithi_cli(candidate_id: str, model_dir: str | Path) -> CommandTTSAdapter:
    """Shared CLI contract for Mithi Flash/Edge releases."""
    return CommandTTSAdapter(
        candidate_id, model_dir, MITHI_VOICES,
        lambda py, root, text_file, out, voice, text: [
            py, "run.py", "--lang", "hi", "--voice", voice,
            "--text", text, "--out", str(out),
        ],
    )


def mithi_v1_flash(model_dir: str | Path) -> CommandTTSAdapter:
    return CommandTTSAdapter(
        "mithi-v1-flash", model_dir, ("satvik", "charvi"),
        lambda py, root, text_file, out, voice, text: [
            py, "run.py", "--lang", "hi", "--voice", voice,
            "--text", text, "--out", str(out),
        ],
    )


def mithi_v2_flash(model_dir: str | Path) -> CommandTTSAdapter:
    return _mithi_cli("mithi-v2-flash", model_dir)


def mithi_v1_edge(model_dir: str | Path) -> CommandTTSAdapter:
    return _mithi_cli("mithi-v1-edge", model_dir)


class IndicVoiceTTSAdapter:
    """Adapter for Bindkushal/IndicVoice-82M's documented Python pipeline."""

    candidate_id = "indicvoice-82m"
    VOICES = ("af_heart", "af_bella", "am_adam")

    def __init__(self, model_id: str = "Bindkushal/IndicVoice-82M") -> None:
        if not isinstance(model_id, str) or not model_id.strip():
            raise ValueError("model_id is required")
        self.model_id = model_id
        self._pipeline = None

    def available_voices(self) -> tuple[str, ...]:
        return self.VOICES

    def _load(self):
        if self._pipeline is None:
            module = importlib.import_module("indicvoice")
            pipeline_type = getattr(module, "IndicPipeline")
            self._pipeline = pipeline_type(lang_code="hi", repo_id=self.model_id)
        return self._pipeline

    def synthesize(self, request: SpeechLineRequest, voice: str, output_path: str | Path) -> TTSResult:
        _validate_tts_request(request)
        if voice not in self.VOICES:
            raise ValueError(f"Unsupported IndicVoice voice: {voice}")
        output = _fresh_output_path(output_path)
        try:
            import numpy as np
        except ImportError as exc:
            raise RuntimeError("IndicVoice adapter requires NumPy") from exc
        chunks = [
            np.asarray(audio, dtype=np.float32).reshape(-1)
            for _graphemes, _phonemes, audio in self._load()(request.text, voice=voice)
        ]
        if not chunks:
            raise RuntimeError("IndicVoice returned no speech chunks")
        pcm = np.concatenate(chunks)
        if pcm.size == 0 or not np.isfinite(pcm).all():
            raise RuntimeError("IndicVoice returned empty or non-finite audio")
        pcm = np.clip(pcm, -1.0, 1.0)
        pcm16 = (pcm * 32767.0).astype("<i2")
        with wave.open(str(output), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(24000)
            wav.writeframes(pcm16.tobytes())
        return _inspect_output(self.candidate_id, voice, output)




class MossTTSReferenceAdapter:
    """Reference-audio voice cloning adapter for MOSS-TTS Hindi checkpoints.

    The model has no fixed built-in Hindi speaker roster. Each approved reference
    recording represents a separate comparison identity; callers must have the
    right to use that reference voice.
    """

    def __init__(
        self,
        model_id: str,
        candidate_id: str,
        *,
        device: str = "cuda",
        max_new_tokens: int = 4096,
    ) -> None:
        if not isinstance(model_id, str) or not model_id.strip():
            raise ValueError("model_id is required")
        if not isinstance(candidate_id, str) or not candidate_id.strip():
            raise ValueError("candidate_id is required")
        if not isinstance(device, str) or not device.strip():
            raise ValueError("device is required")
        if type(max_new_tokens) is not int or max_new_tokens <= 0:
            raise ValueError("max_new_tokens must be a positive integer")
        self.model_id = model_id
        self.candidate_id = candidate_id
        self.device = device
        self.max_new_tokens = max_new_tokens
        self._processor = None
        self._model = None

    def available_voices(self) -> tuple[str, ...]:
        return ()

    def _load(self):
        if self._model is None:
            import torch
            from transformers import AutoModel, AutoProcessor
            torch.backends.cuda.enable_cudnn_sdp(False)
            dtype = torch.bfloat16 if self.device.startswith("cuda") else torch.float32
            attention = "sdpa" if self.device.startswith("cuda") else "eager"
            self._processor = AutoProcessor.from_pretrained(
                self.model_id, trust_remote_code=True
            )
            self._processor.audio_tokenizer = self._processor.audio_tokenizer.to(self.device)
            self._model = AutoModel.from_pretrained(
                self.model_id,
                trust_remote_code=True,
                attn_implementation=attention,
                torch_dtype=dtype,
            ).to(self.device)
            self._model.eval()
        return self._processor, self._model

    def synthesize_with_reference(
        self,
        request: SpeechLineRequest,
        reference_audio: str | Path,
        output_path: str | Path,
    ) -> TTSResult:
        _validate_tts_request(request)
        import torch
        import torchaudio
        reference = Path(reference_audio).expanduser().resolve()
        if not reference.is_file():
            raise FileNotFoundError(f"Reference voice audio not found: {reference}")
        output = _fresh_output_path(output_path)
        processor, model = self._load()
        conversation = [[processor.build_user_message(
            text=request.text,
            language="Hindi",
            reference=[str(reference)],
        )]]
        batch = processor(conversation, mode="generation")
        input_ids = batch["input_ids"].to(self.device)
        attention_mask = batch["attention_mask"].to(self.device)
        with torch.no_grad():
            generated = model.generate(
                input_ids=input_ids,
                attention_mask=attention_mask,
                max_new_tokens=self.max_new_tokens,
            )
        decoded = processor.decode(generated)
        if not decoded or not decoded[0].audio_codes_list:
            raise RuntimeError(f"{self.candidate_id} returned no speech audio")
        audio = decoded[0].audio_codes_list[0].detach().cpu().float().unsqueeze(0)
        if audio.numel() == 0 or not bool(torch.isfinite(audio).all()):
            raise RuntimeError(f"{self.candidate_id} returned empty or non-finite speech audio")
        sample_rate = int(processor.model_config.sampling_rate)
        torchaudio.save(
            str(output), audio, sample_rate,
            encoding="PCM_S", bits_per_sample=16,
        )
        return _inspect_output(self.candidate_id, f"reference:{reference.name}", output)


def moss_tts_v15(*, device: str = "cuda") -> MossTTSReferenceAdapter:
    return MossTTSReferenceAdapter(
        "OpenMOSS-Team/MOSS-TTS-v1.5", "moss-tts-v1.5", device=device
    )


def moss_tts_local_v15(*, device: str = "cuda") -> MossTTSReferenceAdapter:
    return MossTTSReferenceAdapter(
        "OpenMOSS-Team/MOSS-TTS-Local-Transformer-v1.5",
        "moss-tts-local-v1.5",
        device=device,
    )


CANDIDATE_CAPABILITIES = {
    "indic-tiny-tts-hindi": {"voices": ("male", "female"), "language": "hi"},
    "laghu-tts-7m-hindi": {"voices": ("male", "female"), "language": "hi"},
    "maya2-native": {"voices": Maya2NativeTTSAdapter.VOICES, "language": "hi"},
    "tiny-voca-indic-30m": {"voices": ("female",), "language": "hi"},
    "mithi-tiny": {"voices": ("satvik", "charvi"), "voice_genders": {"satvik": "male", "charvi": "female"}, "language": "hi"},
    "mithi-v1-flash": {"voices": ("satvik", "charvi"), "language": "hi"},
    "mithi-v2-flash": {"voices": MITHI_VOICES, "language": "hi"},
    "mithi-v1-edge": {"voices": MITHI_VOICES, "language": "hi"},
    "indicvoice-82m": {"voices": IndicVoiceTTSAdapter.VOICES, "language": "hi"},
    "moss-tts-v1.5": {"voices": (), "language": "hi", "voice_mode": "reference_audio"},
    "moss-tts-local-v1.5": {"voices": (), "language": "hi", "voice_mode": "reference_audio"},
}
