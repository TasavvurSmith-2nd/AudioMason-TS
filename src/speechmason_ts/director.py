"""Versioned HATS Director intake for approved Hindi speech jobs.

This is an instruction/validation boundary only; it does not synthesize audio.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .contracts import DeliveryIntent, DialogueLine, VoiceSlot
from .engine import SpeechRequest


ISSUER = "HyperAutomation-TS/Director"
SCHEMA_VERSION = "1.0"


def _required_text(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} is required")
    return value


def _positive_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


@dataclass(frozen=True)
class DirectorSpeechJob:
    request_id: str
    instruction_id: str
    timeline_duration_ms: int
    requests: tuple[SpeechRequest, ...]


def parse_director_instruction(payload: dict[str, Any]) -> DirectorSpeechJob:
    """Convert one HATS speech instruction packet into validated line requests."""
    if not isinstance(payload, dict):
        raise ValueError("Director instruction must be a JSON object")
    if payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("unsupported Director instruction schema_version")
    if payload.get("issued_by") != ISSUER:
        raise ValueError("instruction must be issued by HyperAutomation-TS/Director")
    if payload.get("approved") is not True:
        raise ValueError("unapproved Director speech jobs cannot be accepted")

    request_id = _required_text(payload, "request_id")
    instruction_id = _required_text(payload, "instruction_id")
    timeline_ms = _positive_int(payload.get("timeline_duration_ms"), "timeline_duration_ms")
    output = payload.get("output", {})
    if not isinstance(output, dict):
        raise ValueError("output must be an object")
    output_format = output.get("format", "wav")
    sample_rate = output.get("sample_rate_hz", 24000)
    lines = payload.get("lines")
    if not isinstance(lines, list) or not lines:
        raise ValueError("lines must be a non-empty array")

    requests: list[SpeechRequest] = []
    seen: set[str] = set()
    voice_by_slot: dict[VoiceSlot, str] = {}
    expression_by_slot: dict[VoiceSlot, str] = {}
    for item in lines:
        if not isinstance(item, dict):
            raise ValueError("each line must be an object")
        line_id = _required_text(item, "line_id")
        if line_id in seen:
            raise ValueError(f"duplicate line_id: {line_id}")
        seen.add(line_id)
        delivery_data = item.get("delivery", {})
        if not isinstance(delivery_data, dict):
            raise ValueError("delivery must be an object")
        delivery = DeliveryIntent(**delivery_data)
        voice_profile = _required_text(item, "voice_profile")
        line = DialogueLine(
            line_id=line_id,
            scene_id=_required_text(item, "scene_id"),
            text=_required_text(item, "text"),
            voice_slot=VoiceSlot(_required_text(item, "voice_slot")),
            start_ms=item.get("start_ms"),
            duration_ms=item.get("duration_ms"),
            delivery=delivery,
            language=item.get("language", "hi-IN"),
            is_narration=item.get("is_narration", False),
            voice_profile=voice_profile,
        )
        if line.start_ms >= timeline_ms or (
            line.duration_ms is not None and line.start_ms + line.duration_ms > timeline_ms
        ):
            raise ValueError(f"line {line_id} falls outside the authoritative timeline")
        previous_voice = voice_by_slot.setdefault(line.voice_slot, voice_profile)
        if previous_voice != voice_profile:
            raise ValueError(f"voice_profile for {line.voice_slot.value} cannot change within one video")
        expression = (
            line.delivery.narrator_tone or "crisp_confident"
            if line.is_narration
            else line.delivery.character_tone or "neutral"
        )
        previous_expression = expression_by_slot.setdefault(line.voice_slot, expression)
        if previous_expression != expression:
            raise ValueError(f"expression for {line.voice_slot.value} cannot change within one video")
        requests.append(SpeechRequest(line, output_format, sample_rate))

    return DirectorSpeechJob(request_id, instruction_id, timeline_ms, tuple(requests))
