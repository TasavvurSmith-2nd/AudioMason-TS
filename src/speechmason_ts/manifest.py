"""Versioned, hash-verified JSON manifest for SpeechMason master exports."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile

from .mixing import MasterArtifact, MixPlan
from .mixer import MixQCReport


SCHEMA_VERSION = "speechmason.master-manifest.v1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_mix_manifest(
    plan: MixPlan,
    artifact: MasterArtifact,
    qc_report: MixQCReport,
    output_path: Path,
) -> Path:
    """Write a reproducible manifest without exposing temporary absolute paths.

    A technically rendered master remains pending until the separate human
    listening gate has returned an approved MasterArtifact.
    """
    target = Path(output_path)
    if not target.is_absolute() or target.suffix.lower() != ".json":
        raise ValueError("manifest output must be an absolute .json path")
    if target.exists():
        raise FileExistsError(f"refusing to overwrite existing mix manifest: {target}")
    if target.resolve() == artifact.path.resolve():
        raise ValueError("manifest cannot overwrite the master audio")
    if not artifact.path.is_file():
        raise FileNotFoundError(f"master audio does not exist: {artifact.path}")
    if artifact.mix_id != plan.mix_id:
        raise ValueError("master mix_id does not match mix plan")
    if artifact.duration_ms != plan.timeline_duration_ms:
        raise ValueError("master duration does not match authoritative timeline")
    if artifact.sample_rate_hz != plan.sample_rate_hz or artifact.format != plan.output_format:
        raise ValueError("master export settings do not match mix plan")
    if qc_report.sample_rate_hz != plan.sample_rate_hz:
        raise ValueError("QC sample rate does not match mix plan")
    if qc_report.total_frames != round(plan.timeline_duration_ms * plan.sample_rate_hz / 1000):
        raise ValueError("QC frame count does not match authoritative timeline")
    if artifact.qc_status == "approved":
        if not qc_report.technical_passed:
            raise ValueError("a master cannot be listening-approved after failed technical QC")
        if not artifact.qc_note or not artifact.qc_note.strip():
            raise ValueError("approved master must include its human listening-review note")
    actual_hash = _sha256(artifact.path)
    if actual_hash != qc_report.output_sha256.lower():
        raise ValueError("master bytes do not match the QC output SHA-256")

    document = {
        "schema": SCHEMA_VERSION,
        "mix": {
            "mix_id": plan.mix_id,
            "timeline_duration_ms": plan.timeline_duration_ms,
            "sample_rate_hz": plan.sample_rate_hz,
            "output_format": plan.output_format,
        },
        "tracks": [
            {
                "track_id": track.track_id,
                "scene_id": track.scene_id,
                "kind": track.kind,
                "source_repository": track.source_repository,
                "source_engine_id": track.source_engine_id,
                "source_asset_id": track.source_asset_id,
                "source_license_or_permission": track.source_license_or_permission,
                "source_sha256": track.source_sha256,
                "source_asset_sha256": track.source_asset_sha256,
                "source_media": {
                    "codec_name": track.source_codec_name,
                    "container_format": track.source_container_format,
                    "sample_rate_hz": track.source_sample_rate_hz,
                    "channels": track.source_channels,
                    "size_bytes": track.source_size_bytes,
                },
                "source_provenance": {
                    "acquisition_route": track.source_acquisition_route,
                    "origin": track.source_origin,
                    "creator": track.source_creator,
                    "source_url": track.source_url,
                    "license_name": track.source_license_name,
                    "license_version": track.source_license_version,
                    "license_url": track.source_license_url,
                    "downloaded_on": track.source_downloaded_on,
                    "attribution": track.source_attribution,
                    "restrictions": track.source_restrictions,
                    "non_commercial_exception_approved": track.source_non_commercial_exception_approved,
                    "license_or_permission": track.source_license_or_permission,
                },
                "source_processing": {
                    "trim_start_ms": track.source_trim_start_ms,
                    "trim_end_ms": track.source_trim_end_ms,
                    "fade_in_ms": track.source_fade_in_ms,
                    "fade_out_ms": track.source_fade_out_ms,
                    "gain_db": track.source_gain_db,
                    "looped": track.source_looped,
                },
                "start_ms": track.start_ms,
                "duration_ms": track.duration_ms,
                "gain_db": track.gain_db,
                "pan": track.pan,
                "duck_under_speech": track.duck_under_speech,
                "fade_in_ms": track.fade_in_ms,
                "fade_out_ms": track.fade_out_ms,
            }
            for track in plan.tracks
        ],
        "master": {
            "file_name": artifact.path.name,
            "sha256": actual_hash,
            "duration_ms": artifact.duration_ms,
            "sample_rate_hz": artifact.sample_rate_hz,
            "format": artifact.format,
            "qc_status": artifact.qc_status,
        },
        "technical_qc": {
            "passed": qc_report.technical_passed,
            "total_frames": qc_report.total_frames,
            "peak_dbfs": qc_report.peak_dbfs,
            "rms_dbfs": qc_report.rms_dbfs,
            "nonzero_sample_count": qc_report.nonzero_sample_count,
            "clipped_sample_count": qc_report.clipped_sample_count,
            "silent_frame_count": qc_report.silent_frame_count,
            "notes": list(qc_report.notes),
        },
        "human_listening_review": {
            "status": "approved" if artifact.qc_status == "approved" else "pending",
            "note": artifact.qc_note if artifact.qc_status == "approved" else None,
        },
        "ducking": {
            "enabled": plan.ducking.enabled,
            "attenuation_db": plan.ducking.attenuation_db,
            "attack_ms": plan.ducking.attack_ms,
            "release_ms": plan.ducking.release_ms,
        },
    }

    target.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n",
            prefix=f".{target.stem}.", suffix=".tmp",
            dir=target.parent, delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            json.dump(document, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, target)
        temporary_path = None
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass
    return target.resolve()
