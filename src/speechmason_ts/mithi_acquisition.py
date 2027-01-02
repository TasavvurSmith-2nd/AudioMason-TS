"""Pinned, runner-local acquisition of the approved Mithi v2 Flash snapshot."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Callable

MODEL_ID = "Oomni/mithi-v2-flash"
MODEL_REVISION = "0b13bfeb47bf1b5c71f5130f9733568d8c59f74d"
MODEL_LICENSE = "Apache-2.0"
EXPECTED_VOICES = frozenset({
    "satvik", "anirban", "nakul", "vasant", "siddhant",
    "charvi", "ahana", "vaidehi", "malini", "jahnavi",
})
REQUIRED_FILES = (
    "run.py", "config.json", "LICENSE",
    "decoder.safetensors", "writer.safetensors", "voices.safetensors",
    "indic_encoder/config.json", "indic_encoder/model.safetensors",
    "indic_encoder/old2new.npy", "indic_encoder/spiece.model",
)
ALLOW_PATTERNS = list(REQUIRED_FILES)


@dataclass(frozen=True)
class MithiSnapshot:
    model_dir: Path
    repo_id: str
    revision: str
    license: str
    voices: frozenset[str]
    sample_rate_hz: int


def _verify_snapshot(model_dir: Path) -> MithiSnapshot:
    missing = [name for name in REQUIRED_FILES if not (model_dir / name).is_file()]
    if missing:
        raise RuntimeError("Mithi snapshot is incomplete: " + ", ".join(missing))
    config = json.loads((model_dir / "config.json").read_text(encoding="utf-8"))
    voices = frozenset(config.get("voices", []))
    if voices != EXPECTED_VOICES:
        raise RuntimeError("Mithi snapshot voice registry does not match the approved ten voices")
    sample_rate = config.get("sample_rate")
    if sample_rate != 24000:
        raise RuntimeError(f"unexpected Mithi sample rate: {sample_rate}")
    license_text = (model_dir / "LICENSE").read_text(encoding="utf-8")
    if "Apache License" not in license_text or "Version 2.0" not in license_text:
        raise RuntimeError("Mithi snapshot does not contain the expected Apache-2.0 license")
    return MithiSnapshot(model_dir, MODEL_ID, MODEL_REVISION, MODEL_LICENSE, voices, sample_rate)


def acquire_mithi_snapshot(
    destination: Path,
    *,
    snapshot_downloader: Callable[..., str] | None = None,
) -> MithiSnapshot:
    """Download only required runtime files into a temporary/local runner folder.

    The immutable upstream commit is pinned. No inference API or remote runtime
    is used; all synthesis is performed later by the local CPU adapter.
    """
    destination = Path(destination)
    if all((destination / name).is_file() for name in REQUIRED_FILES):
        return _verify_snapshot(destination)
    if snapshot_downloader is None:
        try:
            from huggingface_hub import snapshot_download
        except ImportError as exc:
            raise RuntimeError("huggingface_hub is required to acquire Mithi weights") from exc
        snapshot_downloader = snapshot_download
    destination.mkdir(parents=True, exist_ok=True)
    snapshot_downloader(
        repo_id=MODEL_ID,
        revision=MODEL_REVISION,
        local_dir=str(destination),
        allow_patterns=ALLOW_PATTERNS,
    )
    return _verify_snapshot(destination)
