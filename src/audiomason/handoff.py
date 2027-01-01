"""Adapters for the versioned SfxMason/BgmMason scene handoff manifests."""
from __future__ import annotations

import json
import math
import wave
from pathlib import Path
from typing import Any

from .mixer import AudioClip


def _load_manifest(path: str | Path, expected_engine: str, expected_collection: str) -> tuple[dict[str, Any], Path]:
    manifest_path = Path(path)
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError("handoff manifest must be valid UTF-8 JSON") from exc
    if not isinstance(data, dict):
        raise ValueError("handoff manifest root must be a JSON object")
    if data.get("schema_version") != "1.0":
        raise ValueError("unsupported audio handoff schema_version")
    if data.get("engine") != expected_engine:
        raise ValueError(f"expected {expected_engine} manifest")
    if not isinstance(data.get(expected_collection), list):
        raise ValueError(f"manifest must contain a {expected_collection} list")
    for identifier in ("scene_id", "timeline_id"):
        value = data.get(identifier)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"manifest {identifier} is required")
    audio = data.get("audio")
    if not isinstance(audio, dict) or audio.get("format") != "wav_pcm_s16le_mono":
        raise ValueError("unsupported or missing handoff audio format")
    if type(audio.get("sample_rate")) is not int or audio["sample_rate"] != 24000:
        raise ValueError("handoff audio sample_rate must be integer 24000 Hz")
    if not isinstance(audio.get("path"), str) or not audio["path"].strip():
        raise ValueError("manifest audio.path is required")
    audio_path = Path(audio["path"])
    if not audio_path.is_absolute():
        audio_path = manifest_path.parent / audio_path
    if not audio_path.is_file():
        raise FileNotFoundError(f"handoff audio file does not exist: {audio_path}")
    try:
        with wave.open(str(audio_path), "rb") as wav:
            if (
                wav.getcomptype() != "NONE"
                or wav.getnchannels() != 1
                or wav.getsampwidth() != 2
                or wav.getframerate() != 24000
                or wav.getnframes() <= 0
            ):
                raise ValueError("handoff WAV must be non-empty 24 kHz mono PCM16")
            expected_bytes = wav.getnframes() * wav.getnchannels() * wav.getsampwidth()
            payload = wav.readframes(wav.getnframes())
            if len(payload) != expected_bytes:
                raise ValueError("handoff WAV payload is truncated")
    except (wave.Error, EOFError) as exc:
        raise ValueError(f"handoff audio is not a valid PCM WAV: {audio_path}") from exc
    return data, audio_path


def _validate_gain(value: float, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite non-negative number")


def clips_from_handoffs(
    *,
    sfx_manifest: str | Path | None = None,
    bgm_manifest: str | Path | None = None,
    sfx_gain: float = 1.0,
    bgm_gain: float = 1.0,
) -> list[AudioClip]:
    """Create scene-level SFX/BGM clips; scene IDs must match when both are supplied."""
    _validate_gain(sfx_gain, "sfx_gain")
    _validate_gain(bgm_gain, "bgm_gain")
    clips: list[AudioClip] = []
    scene_ids: list[str] = []
    timeline_ids: list[str] = []
    if sfx_manifest is not None:
        data, audio_path = _load_manifest(sfx_manifest, "SfxMason-TS", "events")
        scene_ids.append(data["scene_id"])
        timeline_ids.append(data["timeline_id"])
        clips.append(AudioClip(audio_path, gain=sfx_gain, track="sfx"))
    if bgm_manifest is not None:
        data, audio_path = _load_manifest(bgm_manifest, "BgmMason-TS", "cues")
        scene_ids.append(data["scene_id"])
        timeline_ids.append(data["timeline_id"])
        clips.append(AudioClip(audio_path, gain=bgm_gain, track="bgm"))
    if len(scene_ids) == 2 and scene_ids[0] != scene_ids[1]:
        raise ValueError("SFX and BGM handoff scene_id values must match")
    if len(timeline_ids) == 2 and timeline_ids[0] != timeline_ids[1]:
        raise ValueError("SFX and BGM handoff timeline_id values must match")
    return clips
