"""Generate a local CPU-only Hindi pronunciation review suite for all ten Mithi voices.

Generated WAVs are evidence for human review only; this script never auto-approves pronunciation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from speechmason_ts.contracts import DeliveryIntent, DialogueLine, VoiceSlot
from speechmason_ts.engine import SpeechRequest
from speechmason_ts.mithi_acquisition import acquire_mithi_snapshot
from speechmason_ts.mithi_adapter import MithiAdapter, MithiRuntimeConfig, MithiVoice, SAMPLE_RATE_HZ
from speechmason_ts.mithi_engine import MithiSpeechEngine


SUITE_VERSION = "hindi-pronunciation-review-v1"
SUITE_CASES = (
    ("dental_aspirated", "दादा धूप में ढोल बजाते हैं। दाल धीरे-धीरे पकती है।"),
    ("retroflex_sibilants", "ढलती धूप में सड़क के पास शशि खड़ा था।"),
    ("conjuncts_nasal", "ज्ञानी ने क्षमा माँगी; अंकुर ने ज्ञान की बात समझी।"),
    ("nukta_contrasts", "क़रीब की गली में ख़ुशबू आई। ग़रीब फ़रिश्ता ज़िंदगी बदलने आया।"),
    ("target_words", "छत की खिड़की के पास बैठकर पढ़ाई करो।"),
    ("aspirated_unaspirated", "कल खलिहान में गगन ने घड़े रखे; टोकरी ठेले पर रखी, डाली ढोई, ताला थामकर दादा धूप में चले।"),
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("mithi-pronunciation-suite"))
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    runner_temp = Path(os.environ.get("RUNNER_TEMP", "/tmp"))
    snapshot = acquire_mithi_snapshot(runner_temp / "speechmason-mithi-v2-flash")
    adapter = MithiAdapter(MithiRuntimeConfig(snapshot.model_dir, cpu_threads=args.threads))
    engine = MithiSpeechEngine(adapter, args.output)

    entries = []
    for voice in MithiVoice:
        male = voice.value in {"satvik", "anirban", "nakul", "vasant", "siddhant"}
        slot = VoiceSlot.CHARACTER_MALE_1 if male else VoiceSlot.CHARACTER_FEMALE_1
        for case_id, text in SUITE_CASES:
            line = DialogueLine(
                line_id=f"pronunciation-{voice.value}-{case_id}",
                scene_id=SUITE_VERSION,
                text=text,
                voice_slot=slot,
                start_ms=0,
                delivery=DeliveryIntent(pacing="normal"),
                voice_profile=voice.value,
            )
            artifact = engine.synthesize(SpeechRequest(line))
            with wave.open(str(artifact.path), "rb") as wav:
                if (wav.getframerate() != SAMPLE_RATE_HZ or wav.getnchannels() != 1
                        or wav.getsampwidth() != 2 or wav.getnframes() <= 0):
                    raise RuntimeError(f"invalid PCM16 WAV for {voice.value}/{case_id}")
                duration_ms = round(wav.getnframes() * 1000 / wav.getframerate())
            actual_hash = _sha256(artifact.path)
            if actual_hash != artifact.output_sha256:
                raise RuntimeError(f"output hash mismatch for {voice.value}/{case_id}")
            entries.append({
                "voice": voice.value,
                "role_slot": slot.value,
                "gender": "male" if male else "female",
                "case_id": case_id,
                "text": text,
                "file": artifact.path.name,
                "source_text_sha256": artifact.source_text_sha256,
                "output_sha256": actual_hash,
                "sample_rate_hz": SAMPLE_RATE_HZ,
                "duration_ms": duration_ms,
                "human_pronunciation_review": "pending",
            })

    manifest = {
        "suite_version": SUITE_VERSION,
        "engine": adapter.engine_id,
        "model_id": snapshot.repo_id,
        "model_revision": snapshot.revision,
        "license": snapshot.license,
        "execution_device": "cpu",
        "cpu_threads": args.threads,
        "sample_rate_hz": SAMPLE_RATE_HZ,
        "voice_count": len(MithiVoice),
        "case_count_per_voice": len(SUITE_CASES),
        "artifact_count": len(entries),
        "status": "generated_for_human_pronunciation_review_pending",
        "samples": entries,
    }
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
