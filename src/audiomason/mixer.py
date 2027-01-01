"""Timeline-aware PCM WAV mixer for voice, BGM and SFX stems."""
from __future__ import annotations

import array
import math
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True, slots=True)
class AudioClip:
    path: str | Path
    start_ms: int = 0
    gain: float = 1.0
    fade_in_ms: int = 0
    fade_out_ms: int = 0
    track: str = "voice"

    def __post_init__(self) -> None:
        if type(self.start_ms) is not int or self.start_ms < 0:
            raise ValueError("start_ms must be a non-negative integer")
        if isinstance(self.gain, bool) or not isinstance(self.gain, (int, float)) or not math.isfinite(self.gain) or self.gain < 0:
            raise ValueError("gain must be a finite non-negative number")
        if type(self.fade_in_ms) is not int or type(self.fade_out_ms) is not int:
            raise ValueError("fade durations must be non-negative integers")
        if self.fade_in_ms < 0 or self.fade_out_ms < 0:
            raise ValueError("fade durations must be non-negative")
        if not isinstance(self.track, str) or not self.track.strip():
            raise ValueError("track must be a non-empty string")


def _read_mono_pcm16(path: str | Path) -> tuple[int, list[int]]:
    with wave.open(str(path), "rb") as wav:
        if wav.getcomptype() != "NONE":
            raise ValueError("Only uncompressed PCM WAV is supported")
        if wav.getsampwidth() != 2 or wav.getnchannels() not in (1, 2):
            raise ValueError("Only 16-bit mono/stereo PCM WAV is supported")
        rate, channels = wav.getframerate(), wav.getnchannels()
        frames = wav.getnframes()
        if rate <= 0:
            raise ValueError("WAV sample rate must be positive")
        if frames <= 0:
            raise ValueError("WAV audio must contain at least one frame")
        raw = wav.readframes(frames)
        expected_bytes = frames * channels * 2
        if len(raw) != expected_bytes:
            raise ValueError("WAV payload is truncated or does not match its declared frame count")
        data = array.array("h")
        data.frombytes(raw)
        if channels == 2:
            data = array.array("h", ((data[i] + data[i + 1]) // 2 for i in range(0, len(data), 2)))
        return rate, list(data)


def mix_timeline(clips: Iterable[AudioClip], output_path: str | Path, *,
                 duration_ms: int | None = None, sample_rate: int | None = None,
                 peak_limit: float = 0.96, bgm_duck_gain: float = 0.38) -> Path:
    items = list(clips)
    if isinstance(bgm_duck_gain, bool) or not isinstance(bgm_duck_gain, (int, float)) or not math.isfinite(bgm_duck_gain) or not 0.0 <= bgm_duck_gain <= 1.0:
        raise ValueError("bgm_duck_gain must be finite and between 0 and 1")
    if isinstance(peak_limit, bool) or not isinstance(peak_limit, (int, float)) or not math.isfinite(peak_limit) or not 0.0 < peak_limit <= 1.0:
        raise ValueError("peak_limit must be finite, greater than 0 and at most 1")
    if sample_rate is not None and (type(sample_rate) is not int or sample_rate <= 0):
        raise ValueError("sample_rate must be a positive integer")
    if duration_ms is not None and (type(duration_ms) is not int or duration_ms <= 0):
        raise ValueError("duration_ms must be a positive integer")
    if not items:
        raise ValueError("At least one audio clip is required")
    decoded = []
    target_rate = sample_rate
    end_ms = 0
    for clip in items:
        rate, samples = _read_mono_pcm16(clip.path)
        if target_rate is None:
            target_rate = rate
        if rate != target_rate:
            raise ValueError("All clips must use the same sample rate; resample before mixing")
        start = int(clip.start_ms * rate / 1000)
        end = start + len(samples)
        end_ms = max(end_ms, int(end * 1000 / rate))
        decoded.append((clip, samples, start, rate))
    assert target_rate is not None
    total_ms = duration_ms if duration_ms is not None else end_ms
    if total_ms <= 0:
        raise ValueError("duration_ms must be positive")
    mix = [0.0] * int(total_ms * target_rate / 1000)
    # Merge voice intervals once. BGM samples are processed in ascending time,
    # so each BGM clip can advance through this list linearly instead of
    # scanning every voice clip for every sample.
    voice_ranges = sorted(
        (start, start + len(samples))
        for clip, samples, _start, _rate in decoded
        if clip.track == "voice" and samples
        for start in [_start]
    )
    merged_voice_ranges: list[tuple[int, int]] = []
    for range_start, range_end in voice_ranges:
        if merged_voice_ranges and range_start <= merged_voice_ranges[-1][1]:
            previous_start, previous_end = merged_voice_ranges[-1]
            merged_voice_ranges[-1] = (previous_start, max(previous_end, range_end))
        else:
            merged_voice_ranges.append((range_start, range_end))
    for clip, samples, start, rate in decoded:
        voice_range_index = 0
        for i, sample in enumerate(samples):
            pos = start + i
            if pos >= len(mix):
                break
            env = 1.0
            if clip.fade_in_ms:
                env = min(env, i / max(1, int(clip.fade_in_ms * rate / 1000)))
            remaining = len(samples) - i
            if clip.fade_out_ms:
                env = min(env, remaining / max(1, int(clip.fade_out_ms * rate / 1000)))
            if clip.track == "bgm":
                while (voice_range_index < len(merged_voice_ranges)
                       and merged_voice_ranges[voice_range_index][1] <= pos):
                    voice_range_index += 1
                in_voice = (
                    voice_range_index < len(merged_voice_ranges)
                    and merged_voice_ranges[voice_range_index][0] <= pos
                    < merged_voice_ranges[voice_range_index][1]
                )
                duck = bgm_duck_gain if in_voice else 1.0
            else:
                duck = 1.0
            mix[pos] += sample * clip.gain * env * duck
    peak = max((abs(x) for x in mix), default=0.0)
    scale = min(1.0, peak_limit * 32767 / peak) if peak else 1.0
    pcm = array.array("h", (max(-32768, min(32767, int(x * scale))) for x in mix))
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(target_rate)
        wav.writeframes(pcm.tobytes())
    return path
