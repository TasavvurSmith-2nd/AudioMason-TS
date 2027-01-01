"""Run the Hindi pronunciation suite through a MOSS reference-clone model."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from audiomason.contracts import SpeechLineRequest
from audiomason.tts import moss_tts_v15, moss_tts_local_v15

CASES = (
    ("consonant-contrast", "द ध ढ स श ज्ञ क्ष अं।"),
    ("nukta-contrast", "क़ ख़ ग़ फ़ ज़।"),
    ("loanwords", "ज़िंदगी क़रीब फ़रिश्ता।"),
    ("retroflex-aspirated", "छत के पास खिड़की है। पढ़ाई पूरी हुई।"),
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", required=True, choices=("delay-v1.5", "local-v1.5"))
    parser.add_argument("--reference-audio", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()

    adapter = (
        moss_tts_v15(device=args.device)
        if args.variant == "delay-v1.5"
        else moss_tts_local_v15(device=args.device)
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": "1.0",
        "candidate": adapter.candidate_id,
        "voice_mode": "reference_audio_clone",
        "reference_audio": str(args.reference_audio),
        "language": "hi",
        "effects_applied": False,
        "cases": [],
    }
    try:
        for case_id, text in CASES:
            output = args.output_dir / f"{case_id}.wav"
            request = SpeechLineRequest(f"moss-{case_id}", text, "narrator-male")
            result = adapter.synthesize_with_reference(request, args.reference_audio, output)
            manifest["cases"].append({
                "case_id": case_id,
                "text": text,
                "output": output.name,
                "sample_rate": result.sample_rate,
                "channels": result.channels,
                "duration_seconds": round(result.duration_seconds, 4),
            })
    finally:
        close = getattr(adapter, "close", None)
        if callable(close):
            close()

    manifest_path = args.output_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Rendered {len(manifest['cases'])} MOSS pronunciation samples to {args.output_dir}")
    print(f"Manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
