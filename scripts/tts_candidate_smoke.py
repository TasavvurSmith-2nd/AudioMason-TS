"""Render one real voice-only TTS sample from an installed candidate."""
from __future__ import annotations

import argparse
from pathlib import Path

from audiomason.contracts import SpeechLineRequest
from audiomason.tts import (
    IndicTinyTTSAdapter, laghu_tts, maya2_native,
    mithi_tiny, tiny_voca_indic,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, choices=(
        "indic-tiny-tts-hindi", "laghu-tts-7m-hindi", "mithi-tiny",
        "tiny-voca-indic-30m", "maya2-native",
    ))
    parser.add_argument("--voice", required=True, help="Candidate-native voice ID")
    parser.add_argument("--text", help="Hindi text in Devanagari")
    parser.add_argument("--text-file", type=Path, help="UTF-8 Devanagari text file")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path, help="Local candidate checkout/model directory")
    parser.add_argument("--model-id", default="maya-research/maya2-native")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--style", default="neutral")
    args = parser.parse_args()

    if bool(args.text) == bool(args.text_file):
        parser.error("provide exactly one of --text or --text-file")
    text = args.text if args.text is not None else args.text_file.read_text(encoding="utf-8")
    if not text.strip():
        parser.error("speech text must not be empty")
    request = SpeechLineRequest("manual-tts-smoke", text, "narrator-male")

    if args.candidate == "indic-tiny-tts-hindi":
        adapter = IndicTinyTTSAdapter(device=args.device)
    elif args.candidate == "maya2-native":
        adapter = maya2_native(args.model_id)
    else:
        if args.model_dir is None:
            parser.error("--model-dir is required for this candidate")
        if args.candidate == "laghu-tts-7m-hindi":
            adapter = laghu_tts(args.model_dir)
        elif args.candidate == "mithi-tiny":
            adapter = mithi_tiny(args.model_dir, threads=args.threads)
        else:
            adapter = tiny_voca_indic(args.model_dir, style=args.style)

    result = adapter.synthesize(request, args.voice, args.output)
    print(
        f"candidate={result.candidate} voice={result.voice} "
        f"sample_rate={result.sample_rate} channels={result.channels} "
        f"duration_seconds={result.duration_seconds:.3f} output={result.output_path}"
    )
    close = getattr(adapter, "close", None)
    if callable(close):
        close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
