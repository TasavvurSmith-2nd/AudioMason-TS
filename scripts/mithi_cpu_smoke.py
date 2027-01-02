"""Generate non-evaluative CPU smoke samples for every Mithi voice."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import wave

# The script is executed by path from the repository root; expose the src-layout
# package explicitly instead of importing a non-existent top-level "src" package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from speechmason_ts.mithi_acquisition import acquire_mithi_snapshot
from speechmason_ts.contracts import DeliveryIntent, DialogueLine, VoiceSlot
from speechmason_ts.engine import SpeechRequest
from speechmason_ts.mithi_adapter import MithiAdapter, MithiRuntimeConfig, MithiVoice, SAMPLE_RATE_HZ
from speechmason_ts.mithi_engine import MithiSpeechEngine


TEXT = "नमस्ते। यह एक परीक्षण वाक्य है।"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("mithi-smoke-output"))
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    runner_temp = Path(os.environ.get("RUNNER_TEMP", "/tmp"))
    snapshot_dir = runner_temp / "speechmason-mithi-v2-flash"
    snapshot = acquire_mithi_snapshot(snapshot_dir)
    adapter = MithiAdapter(MithiRuntimeConfig(snapshot.model_dir, cpu_threads=args.threads))
    speech_engine = MithiSpeechEngine(adapter, args.output)

    entries = []
    for voice in MithiVoice:
        male = voice.value in {"satvik", "anirban", "nakul", "vasant", "siddhant"}
        role = VoiceSlot.CHARACTER_MALE_1 if male else VoiceSlot.CHARACTER_FEMALE_1
        line = DialogueLine(
            line_id=f"cpu-smoke-{voice.value}",
            scene_id="mithi-cpu-smoke",
            text=TEXT,
            voice_slot=role,
            start_ms=0,
            voice_profile=voice.value,
        )
        artifact = speech_engine.synthesize(SpeechRequest(line))
        target = artifact.path
        with wave.open(str(target), "rb") as wav:
            if wav.getframerate() != SAMPLE_RATE_HZ or wav.getnframes() <= 0:
                raise RuntimeError(f"invalid WAV generated for {voice.value}")
            if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
                raise RuntimeError(f"unexpected WAV format for {voice.value}")
            duration_ms = round(wav.getnframes() * 1000 / wav.getframerate())
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        if digest != artifact.output_sha256:
            raise RuntimeError(f"SpeechEngine output hash mismatch for {voice.value}")
        entries.append({
            "voice": voice.value,
            "role_slot": role.value,
            "gender": "male" if male else "female",
            "file": target.name,
            "source_text_sha256": artifact.source_text_sha256,
            "output_sha256": artifact.output_sha256,
            "sample_rate_hz": SAMPLE_RATE_HZ,
            "duration_ms": duration_ms,
            "applied_controls": sorted(artifact.applied_controls),
            "text": TEXT,
            "listening_review": "pending",
        })

    pacing_entries = []
    for pace in ("slow", "fast"):
        line = DialogueLine(
            line_id=f"cpu-smoke-satvik-{pace}",
            scene_id="mithi-cpu-pacing-smoke",
            text=TEXT,
            voice_slot=VoiceSlot.CHARACTER_MALE_1,
            start_ms=0,
            voice_profile="satvik",
            delivery=DeliveryIntent(pacing=pace),
        )
        artifact = speech_engine.synthesize(SpeechRequest(line))
        with wave.open(str(artifact.path), "rb") as wav:
            if wav.getframerate() != SAMPLE_RATE_HZ or wav.getnframes() <= 0:
                raise RuntimeError(f"invalid {pace} pacing WAV")
            if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
                raise RuntimeError(f"unexpected {pace} pacing WAV format")
            duration_ms = round(wav.getnframes() * 1000 / wav.getframerate())
        digest = hashlib.sha256(artifact.path.read_bytes()).hexdigest()
        if digest != artifact.output_sha256 or "pacing" not in artifact.applied_controls:
            raise RuntimeError(f"{pace} pacing artifact integrity/control check failed")
        pacing_entries.append({
            "voice": "satvik",
            "role_slot": VoiceSlot.CHARACTER_MALE_1.value,
            "pacing": pace,
            "file": artifact.path.name,
            "output_sha256": artifact.output_sha256,
            "sample_rate_hz": SAMPLE_RATE_HZ,
            "duration_ms": duration_ms,
            "applied_controls": sorted(artifact.applied_controls),
            "listening_review": "pending",
        })

    manifest = {
        "engine": adapter.engine_id,
        "model_id": snapshot.repo_id,
        "model_revision": snapshot.revision,
        "license": snapshot.license,
        "execution_device": "cpu",
        "cpu_threads": args.threads,
        "sample_rate_hz": SAMPLE_RATE_HZ,
        "voice_count": len(entries),
        "pacing_smoke_count": len(pacing_entries),
        "status": "generated_voice_and_pacing_smoke_samples_pending_human_listening_review",
        "samples": entries,
        "pacing_samples": pacing_entries,
    }
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
