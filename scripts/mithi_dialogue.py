"""Generate one user-supplied Hindi dialogue line with a selected Mithi voice.

The dialogue is read from a local UTF-8 text file and is never rewritten.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from speechmason_ts.contracts import DialogueLine, VoiceSlot
from speechmason_ts.engine import SpeechRequest
from speechmason_ts.mithi_acquisition import acquire_mithi_snapshot
from speechmason_ts.mithi_adapter import MithiAdapter, MithiRuntimeConfig, MithiVoice, SAMPLE_RATE_HZ
from speechmason_ts.mithi_engine import MithiSpeechEngine


MALE_VOICES = {"satvik", "anirban", "nakul", "vasant", "siddhant"}
DEVANAGARI_RE = re.compile(r"[\\u0900-\\u097F]")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a single immutable Devanagari dialogue line using Mithi v2 Flash on local CPU."
    )
    parser.add_argument("--text-file", type=Path, required=True, help="UTF-8 file containing the exact dialogue")
    parser.add_argument("--voice", choices=[voice.value for voice in MithiVoice], required=True)
    parser.add_argument("--output", type=Path, default=Path("mithi-dialogue-output"))
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()

    if args.threads < 1 or args.threads > 8:
        parser.error("--threads must be between 1 and 8")

    text = args.text_file.read_text(encoding="utf-8")
    if not text.strip():
        parser.error("dialogue file is empty")
    if len(text) > 5000:
        parser.error("dialogue exceeds the 5000-character Phase 1 limit")
    if not DEVANAGARI_RE.search(text):
        parser.error("dialogue must contain Devanagari text")
    if re.search(r"[A-Za-z]", text):
        parser.error("Latin-script text is outside the Hindi-only Phase 1 input contract")

    voice = MithiVoice(args.voice)
    male = voice.value in MALE_VOICES
    role = VoiceSlot.CHARACTER_MALE_1 if male else VoiceSlot.CHARACTER_FEMALE_1

    args.output.mkdir(parents=True, exist_ok=True)
    runner_temp = Path(os.environ.get("RUNNER_TEMP", "/tmp"))
    snapshot = acquire_mithi_snapshot(runner_temp / "speechmason-mithi-v2-flash")
    adapter = MithiAdapter(MithiRuntimeConfig(snapshot.model_dir, cpu_threads=args.threads))
    engine = MithiSpeechEngine(adapter, args.output)

    line = DialogueLine(
        line_id="custom-dialogue",
        scene_id="custom-dialogue",
        text=text,
        voice_slot=role,
        start_ms=0,
        voice_profile=voice.value,
    )
    artifact = engine.synthesize(SpeechRequest(line))

    with wave.open(str(artifact.path), "rb") as wav:
        if wav.getframerate() != SAMPLE_RATE_HZ or wav.getnframes() <= 0:
            raise RuntimeError("generated WAV has an invalid sample rate or no audio frames")
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise RuntimeError("generated WAV is not mono PCM16")
        duration_ms = round(wav.getnframes() * 1000 / wav.getframerate())

    output_hash = hashlib.sha256(artifact.path.read_bytes()).hexdigest()
    if output_hash != artifact.output_sha256:
        raise RuntimeError("generated WAV SHA-256 does not match the SpeechEngine artifact")

    manifest = {
        "engine": adapter.engine_id,
        "model_id": snapshot.repo_id,
        "model_revision": snapshot.revision,
        "license": snapshot.license,
        "execution_device": "cpu",
        "voice": voice.value,
        "role_slot": role.value,
        "source_text_sha256": artifact.source_text_sha256,
        "output_file": artifact.path.name,
        "output_sha256": output_hash,
        "sample_rate_hz": SAMPLE_RATE_HZ,
        "channels": 1,
        "sample_format": "PCM16",
        "duration_ms": duration_ms,
        "applied_controls": sorted(artifact.applied_controls),
        "dialogue_text_included": False,
        "human_listening_review": "pending",
    }
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Generated: {artifact.path}")
    print(f"Manifest: {args.output / 'manifest.json'}")
    print(f"Voice: {voice.value} | {SAMPLE_RATE_HZ} Hz | mono PCM16 | {duration_ms} ms")


if __name__ == "__main__":
    main()
