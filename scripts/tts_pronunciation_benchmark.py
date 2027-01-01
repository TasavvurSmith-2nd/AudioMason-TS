"""Render a repeatable Hindi pronunciation suite through one native TTS voice."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from audiomason.contracts import SpeechLineRequest
from audiomason.tts import (
    IndicTinyTTSAdapter, IndicVoiceTTSAdapter, laghu_tts, maya2_native,
    mithi_tiny, mithi_v1_flash, mithi_v2_flash, mithi_v1_edge, tiny_voca_indic,
)

CASES = (
    ("consonant-contrast", "द ध ढ स श ज्ञ क्ष अं।"),
    ("nukta-contrast", "क़ ख़ ग़ फ़ ज़।"),
    ("loanwords", "ज़िंदगी क़रीब फ़रिश्ता।"),
    ("retroflex-aspirated", "छत के पास खिड़की है। पढ़ाई पूरी हुई।"),
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, choices=(
        "indic-tiny-tts-hindi", "laghu-tts-7m-hindi", "mithi-tiny",
        "tiny-voca-indic-30m", "maya2-native", "mithi-v1-flash",
        "mithi-v2-flash", "mithi-v1-edge", "indicvoice-82m",
    ))
    parser.add_argument("--voice", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path)
    parser.add_argument("--model-id", default="maya-research/maya2-native")
    parser.add_argument("--indicvoice-model-id", default="Bindkushal/IndicVoice-82M")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--style", default="neutral")
    args = parser.parse_args()

    if args.candidate == "indic-tiny-tts-hindi":
        adapter = IndicTinyTTSAdapter(device=args.device)
    elif args.candidate == "maya2-native":
        adapter = maya2_native(args.model_id)
    elif args.candidate == "indicvoice-82m":
        adapter = IndicVoiceTTSAdapter(args.indicvoice_model_id)
    else:
        if args.model_dir is None:
            parser.error("--model-dir is required for this candidate")
        if args.candidate == "laghu-tts-7m-hindi":
            adapter = laghu_tts(args.model_dir)
        elif args.candidate == "mithi-tiny":
            adapter = mithi_tiny(args.model_dir, threads=args.threads)
        elif args.candidate == "mithi-v1-flash":
            adapter = mithi_v1_flash(args.model_dir)
        elif args.candidate == "mithi-v2-flash":
            adapter = mithi_v2_flash(args.model_dir)
        elif args.candidate == "mithi-v1-edge":
            adapter = mithi_v1_edge(args.model_dir)
        else:
            adapter = tiny_voca_indic(args.model_dir, style=args.style)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": "1.0",
        "candidate": args.candidate,
        "voice": args.voice,
        "language": "hi",
        "effects_applied": False,
        "cases": [],
    }
    try:
        for case_id, text in CASES:
            output = args.output_dir / f"{case_id}.wav"
            request = SpeechLineRequest(f"pronunciation-{case_id}", text, "narrator-male")
            result = adapter.synthesize(request, args.voice, output)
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
    print(f"Rendered {len(manifest['cases'])} pronunciation samples to {args.output_dir}")
    print(f"Manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
