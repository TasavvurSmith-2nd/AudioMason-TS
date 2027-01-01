"""Technical quality checks for rendered PCM WAV assets."""
from __future__ import annotations

from dataclasses import dataclass
import math
import wave
from pathlib import Path


@dataclass(frozen=True, slots=True)
class AudioQCReport:
    sample_rate: int
    channels: int
    duration_seconds: float
    peak_dbfs: float
    rms_dbfs: float
    clipping_samples: int
    clipping_ratio: float
    silence_ratio: float
    passed: bool
    warnings: tuple[str, ...]


def inspect_wav(
    path: str | Path,
    *,
    min_sample_rate: int = 16000,
    max_clipping_ratio: float = 0.0001,
    max_silence_ratio: float = 0.98,
) -> AudioQCReport:
    """Inspect PCM WAV technical integrity; this does not assess speech quality."""
    if type(min_sample_rate) is not int or min_sample_rate <= 0:
        raise ValueError("min_sample_rate must be a positive integer")
    for name, value in (("max_clipping_ratio", max_clipping_ratio), ("max_silence_ratio", max_silence_ratio)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0.0 <= value <= 1.0:
            raise ValueError(f"{name} must be a finite number between 0 and 1")
    with wave.open(str(path), "rb") as wav:
        channels = wav.getnchannels()
        width = wav.getsampwidth()
        sample_rate = wav.getframerate()
        frames = wav.getnframes()
        raw = wav.readframes(frames)

    if width not in (1, 2, 3, 4):
        raise ValueError(f"unsupported PCM sample width: {width}")
    if channels < 1 or sample_rate <= 0:
        raise ValueError("invalid WAV channel count or sample rate")
    frame_width = width * channels
    expected_bytes = frames * frame_width
    if len(raw) != expected_bytes:
        raise ValueError("WAV payload is truncated or does not match its declared frame count")
    if len(raw) % frame_width:
        raise ValueError("WAV payload is not aligned to complete frames")

    if width == 1:
        values = [byte - 128 for byte in raw]
        peak_limit = 127
    else:
        values = [
            int.from_bytes(raw[offset:offset + width], "little", signed=True)
            for offset in range(0, len(raw), width)
        ]
        peak_limit = (1 << (8 * width - 1)) - 1

    total = len(values)
    peak = max((abs(value) for value in values), default=0)
    mean_square = sum(value * value for value in values) / total if total else 0.0
    rms = math.sqrt(mean_square)
    peak_dbfs = 20 * math.log10(peak / peak_limit) if peak else float("-inf")
    rms_dbfs = 20 * math.log10(rms / peak_limit) if rms else float("-inf")
    clipping = sum(1 for value in values if abs(value) >= peak_limit)
    silence = sum(1 for value in values if abs(value) <= max(1, int(peak_limit * 0.001)))
    clipping_ratio = clipping / total if total else 0.0
    silence_ratio = silence / total if total else 1.0
    duration = frames / sample_rate

    warnings: list[str] = []
    if not frames:
        warnings.append("empty_audio")
    if sample_rate < min_sample_rate:
        warnings.append("sample_rate_below_minimum")
    if clipping_ratio > max_clipping_ratio:
        warnings.append("clipping_detected")
    if silence_ratio > max_silence_ratio:
        warnings.append("mostly_silent")
    return AudioQCReport(
        sample_rate, channels, duration, peak_dbfs, rms_dbfs,
        clipping, clipping_ratio, silence_ratio, not warnings, tuple(warnings),
    )
