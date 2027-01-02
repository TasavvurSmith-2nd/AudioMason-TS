"""Final audio mix planning contracts; no DSP renderer is implied."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
from typing import Optional

from .engine import SpeechArtifact


@dataclass(frozen=True)
class MixTrack:
    track_id: str
    scene_id: str
    kind: str  # speech, sfx, bgm
    source_repository: str
    asset_path: Path
    source_sha256: str
    start_ms: int
    duration_ms: int
    gain_db: float = 0.0
    pan: float = 0.0
    duck_under_speech: bool = False
    fade_in_ms: int = 0
    fade_out_ms: int = 0
    source_engine_id: Optional[str] = None
    source_asset_id: Optional[str] = None
    source_license_or_permission: Optional[str] = None
    source_asset_sha256: Optional[str] = None
    source_codec_name: Optional[str] = None
    source_container_format: Optional[str] = None
    source_sample_rate_hz: Optional[int] = None
    source_channels: Optional[int] = None
    source_size_bytes: Optional[int] = None
    source_acquisition_route: Optional[str] = None
    source_origin: Optional[str] = None
    source_creator: Optional[str] = None
    source_url: Optional[str] = None
    source_license_name: Optional[str] = None
    source_license_version: Optional[str] = None
    source_license_url: Optional[str] = None
    source_downloaded_on: Optional[str] = None
    source_attribution: Optional[str] = None
    source_restrictions: Optional[str] = None
    source_non_commercial_exception_approved: Optional[bool] = None
    source_trim_start_ms: int = 0
    source_trim_end_ms: Optional[int] = None
    source_fade_in_ms: int = 0
    source_fade_out_ms: int = 0
    source_gain_db: float = 0.0
    source_looped: bool = False

    def __post_init__(self) -> None:
        for name in ("track_id", "scene_id", "source_repository"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if self.kind not in {"speech", "sfx", "bgm"}:
            raise ValueError("track kind must be speech, sfx, or bgm")
        if not self.asset_path.is_absolute():
            raise ValueError("track asset path must be absolute")
        if not re.fullmatch(r"[0-9a-fA-F]{64}", self.source_sha256):
            raise ValueError("source_sha256 must be a SHA-256 digest")
        if not isinstance(self.start_ms, int) or self.start_ms < 0:
            raise ValueError("start_ms must be a non-negative integer")
        if not isinstance(self.duration_ms, int) or self.duration_ms <= 0:
            raise ValueError("duration_ms must be positive")
        if not -60.0 <= self.gain_db <= 24.0:
            raise ValueError("gain_db is outside the supported safe planning range")
        if not -1.0 <= self.pan <= 1.0:
            raise ValueError("pan must be between -1.0 and 1.0")
        if self.duck_under_speech and self.kind != "bgm":
            raise ValueError("only BGM tracks may be ducked under speech")
        if self.fade_in_ms < 0 or self.fade_out_ms < 0:
            raise ValueError("fade durations must be non-negative")
        if self.fade_in_ms + self.fade_out_ms > self.duration_ms:
            raise ValueError("fade-in and fade-out cannot exceed the track duration")
        for name in ("source_engine_id", "source_asset_id", "source_license_or_permission",
                     "source_origin", "source_creator", "source_url", "source_license_name",
                     "source_codec_name", "source_container_format",
                     "source_license_version", "source_license_url", "source_downloaded_on",
                     "source_attribution", "source_restrictions"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name} must be omitted or contain non-empty text")
        if self.source_asset_sha256 is not None and not re.fullmatch(
            r"[0-9a-fA-F]{64}", self.source_asset_sha256
        ):
            raise ValueError("source_asset_sha256 must be a SHA-256 digest")
        for name in ("source_url", "source_license_url"):
            value = getattr(self, name)
            if value is not None and not re.match(r"^https?://", value, flags=re.IGNORECASE):
                raise ValueError(f"{name} must be an HTTP(S) URL")
        if self.source_acquisition_route is not None and self.source_acquisition_route not in (
            "user_provided", "approved_external"
        ):
            raise ValueError("source_acquisition_route must be user_provided or approved_external")
        if (self.source_non_commercial_exception_approved is not None
                and not isinstance(self.source_non_commercial_exception_approved, bool)):
            raise ValueError("source_non_commercial_exception_approved must be a boolean")
        for name in ("source_sample_rate_hz", "source_channels", "source_size_bytes"):
            value = getattr(self, name)
            if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value <= 0):
                raise ValueError(f"{name} must be a positive integer")
        if self.source_channels is not None and self.source_channels not in (1, 2):
            raise ValueError("source_channels must be mono or stereo")
        for name in ("source_trim_start_ms", "source_fade_in_ms", "source_fade_out_ms"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.source_trim_end_ms is not None and (
            isinstance(self.source_trim_end_ms, bool)
            or not isinstance(self.source_trim_end_ms, int)
            or self.source_trim_end_ms <= self.source_trim_start_ms
        ):
            raise ValueError("source_trim_end_ms must be greater than source_trim_start_ms")
        if not -60.0 <= self.source_gain_db <= 12.0:
            raise ValueError("source_gain_db is outside the supported processing range")
        if not isinstance(self.source_looped, bool):
            raise ValueError("source_looped must be a boolean")


def speech_artifact_to_mix_track(
    artifact: SpeechArtifact,
    *,
    gain_db: float = 0.0,
    pan: float = 0.0,
    fade_in_ms: int = 0,
    fade_out_ms: int = 0,
) -> MixTrack:
    """Create a mixer track only from an intact, hash-verified speech artifact."""
    path = artifact.path.resolve()
    if not path.is_file():
        raise FileNotFoundError(f"speech artifact does not exist: {path}")
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != artifact.output_sha256.lower():
        raise ValueError("speech artifact changed before mixer handoff")
    return MixTrack(
        track_id=f"speech-{artifact.line_id}",
        scene_id=artifact.scene_id,
        kind="speech",
        source_repository="SpeechMason-TS",
        asset_path=path,
        source_sha256=artifact.output_sha256,
        start_ms=artifact.start_ms,
        duration_ms=artifact.duration_ms,
        gain_db=gain_db,
        pan=pan,
        fade_in_ms=fade_in_ms,
        fade_out_ms=fade_out_ms,
        source_engine_id=artifact.engine_id,
        source_asset_id=f"speech-{artifact.line_id}-{artifact.output_sha256[:12]}",
        source_asset_sha256=artifact.output_sha256,
    )


@dataclass(frozen=True)
class DuckingPolicy:
    enabled: bool = True
    attenuation_db: float = 8.0
    attack_ms: int = 80
    release_ms: int = 450

    def __post_init__(self) -> None:
        if not 0.0 <= self.attenuation_db <= 24.0:
            raise ValueError("attenuation_db must be between 0 and 24")
        if self.attack_ms < 0 or self.release_ms < 0:
            raise ValueError("ducking attack/release must be non-negative")


@dataclass(frozen=True)
class MixPlan:
    mix_id: str
    timeline_duration_ms: int
    tracks: tuple[MixTrack, ...]
    ducking: DuckingPolicy = DuckingPolicy()
    output_format: str = "wav"
    sample_rate_hz: int = 24000

    def __post_init__(self) -> None:
        if not self.mix_id.strip():
            raise ValueError("mix_id is required")
        if self.timeline_duration_ms <= 0:
            raise ValueError("timeline_duration_ms must be positive")
        if not self.tracks:
            raise ValueError("mix plan must contain at least one track")
        if self.output_format not in {"wav", "flac"}:
            raise ValueError("master output must be wav or flac")
        if self.sample_rate_hz not in {22050, 24000, 44100, 48000}:
            raise ValueError("unsupported master sample rate")
        ids = [track.track_id for track in self.tracks]
        if len(ids) != len(set(ids)):
            raise ValueError("track_id values must be unique")
        for track in self.tracks:
            if track.start_ms + track.duration_ms > self.timeline_duration_ms:
                raise ValueError(f"track {track.track_id} extends beyond the authoritative timeline")
        if self.ducking.enabled and not any(
            track.kind == "bgm" and track.duck_under_speech for track in self.tracks
        ):
            raise ValueError("ducking is enabled but no BGM track is marked for speech ducking")


@dataclass(frozen=True)
class MasterArtifact:
    path: Path
    mix_id: str
    duration_ms: int
    sample_rate_hz: int
    format: str
    qc_status: str
    qc_note: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.path.is_absolute() or not self.mix_id:
            raise ValueError("absolute master path and mix_id are required")
        if self.duration_ms <= 0 or self.sample_rate_hz <= 0:
            raise ValueError("master duration and sample rate must be positive")
        if self.format not in {"wav", "flac"}:
            raise ValueError("master format must be wav or flac")
        if self.qc_status not in {"pending", "approved", "rejected"}:
            raise ValueError("qc_status must be pending, approved, or rejected")
        if self.qc_status == "approved" and not (self.qc_note and self.qc_note.strip()):
            raise ValueError("approved master requires a QC review note")


def validate_master_artifact(plan: MixPlan, artifact: MasterArtifact) -> None:
    """Ensure a rendered master is tied to the requested plan and export settings."""
    if artifact.mix_id != plan.mix_id:
        raise ValueError("master mix_id does not match plan")
    if artifact.duration_ms != plan.timeline_duration_ms:
        raise ValueError("master duration does not match authoritative timeline")
    if artifact.sample_rate_hz != plan.sample_rate_hz or artifact.format != plan.output_format:
        raise ValueError("master export settings do not match plan")
    if artifact.qc_status != "approved":
        raise ValueError("master cannot be handed off before QC approval")


def _verified_reviewed_asset(
    artifact: object,
    *,
    review_status: str,
) -> tuple[Path, str]:
    """Validate a reviewed cross-repository artifact without importing its package."""
    review = getattr(artifact, "review", None)
    if review is None or getattr(review, "status", None) != review_status:
        raise ValueError("audio artifact must pass its repository listening-review gate")
    provenance = getattr(artifact, "provenance", None)
    expected_hash = getattr(provenance, "content_sha256", None)
    if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_hash):
        raise ValueError("audio artifact provenance must contain a SHA-256 digest")
    path_value = getattr(artifact, "path", None)
    if not isinstance(path_value, Path):
        raise ValueError("audio artifact path must be a pathlib.Path")
    path = path_value.resolve()
    if not path.is_file():
        raise FileNotFoundError(f"audio artifact does not exist: {path}")
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    actual_hash = digest.hexdigest()
    if actual_hash != expected_hash.lower():
        raise ValueError("audio artifact bytes do not match provenance SHA-256")
    return path, actual_hash


def sfx_artifact_to_mix_track(
    artifact: object,
    *,
    gain_db: float = 0.0,
    pan: float = 0.0,
    fade_in_ms: int = 0,
    fade_out_ms: int = 0,
) -> MixTrack:
    """Convert an approved SFX artifact without coupling SpeechMason to SfxMason."""
    path, digest = _verified_reviewed_asset(
        artifact, review_status="approved"
    )
    review = artifact.review
    if (getattr(review, "event_matches", None) is not True
            or getattr(review, "naturalness_acceptable", None) is not True
            or getattr(review, "unwanted_artifacts", None) is not False
            or not getattr(review, "reviewer_note", "").strip()):
        raise ValueError("SFX handoff requires a complete positive human listening review")
    event_id = getattr(artifact, "event_id", None)
    scene_id = getattr(artifact, "scene_id", None)
    provenance = artifact.provenance
    engine_id = getattr(artifact, "engine_id", None)
    asset_id = getattr(provenance, "asset_id", None)
    license_text = getattr(provenance, "license_or_permission", None)
    source_asset_hash = getattr(artifact, "source_asset_sha256", digest)
    if not isinstance(source_asset_hash, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", source_asset_hash):
        raise ValueError("SFX handoff must preserve the original source asset SHA-256")
    start_ms = getattr(artifact, "start_ms", None)
    duration_ms = getattr(artifact, "duration_ms", None)
    if not all((isinstance(event_id, str) and event_id.strip(),
                isinstance(scene_id, str) and scene_id.strip())):
        raise ValueError("SFX event_id and scene_id are required")
    if not all(isinstance(value, str) and value.strip() for value in (engine_id, asset_id, license_text)):
        raise ValueError("SFX handoff requires engine ID, asset ID and license/provenance text")
    return MixTrack(
        track_id=f"sfx-{event_id}",
        scene_id=scene_id,
        kind="sfx",
        source_repository="SfxMason-TS",
        asset_path=path,
        source_sha256=digest,
        start_ms=start_ms,
        duration_ms=duration_ms,
        gain_db=gain_db,
        pan=pan,
        fade_in_ms=fade_in_ms,
        fade_out_ms=fade_out_ms,
        source_engine_id=engine_id,
        source_asset_id=asset_id,
        source_license_or_permission=license_text,
        source_asset_sha256=source_asset_hash,
        source_codec_name=getattr(artifact, "source_codec_name", None),
        source_container_format=getattr(artifact, "source_container_format", None),
        source_sample_rate_hz=getattr(artifact, "source_sample_rate_hz", None),
        source_channels=getattr(artifact, "source_channels", None),
        source_size_bytes=getattr(artifact, "source_size_bytes", None),
        source_acquisition_route=getattr(provenance, "acquisition_route", None),
        source_origin=getattr(provenance, "source", None),
        source_creator=getattr(provenance, "creator", None),
        source_url=getattr(provenance, "source_url", None),
        source_license_name=getattr(provenance, "license_name", None),
        source_license_version=getattr(provenance, "license_version", None),
        source_license_url=getattr(provenance, "license_url", None),
        source_downloaded_on=getattr(provenance, "downloaded_on", None),
        source_attribution=getattr(provenance, "attribution", None),
        source_restrictions=getattr(provenance, "restrictions", None),
        source_non_commercial_exception_approved=getattr(
            provenance, "non_commercial_exception_approved", None
        ),
        source_trim_start_ms=getattr(artifact, "trim_start_ms", 0),
        source_trim_end_ms=getattr(artifact, "trim_end_ms", None),
        source_fade_in_ms=getattr(artifact, "fade_in_ms", 0),
        source_fade_out_ms=getattr(artifact, "fade_out_ms", 0),
        source_gain_db=getattr(artifact, "gain_db", 0.0),
        source_looped=getattr(artifact, "looped", False),
    )


def bgm_artifact_to_mix_track(
    artifact: object,
    *,
    gain_db: float = 0.0,
    pan: float = 0.0,
    duck_under_speech: bool = True,
    fade_in_ms: int = 0,
    fade_out_ms: int = 0,
) -> MixTrack:
    """Convert an approved instrumental BGM artifact and enable speech ducking by default."""
    path, digest = _verified_reviewed_asset(
        artifact, review_status="approved"
    )
    review = artifact.review
    if (not getattr(review, "reviewer_note", "").strip() or any(
        getattr(review, field, None) is not False for field in (
            "contains_vocals", "contains_lyrics", "contains_speech", "contains_sfx"
        )
    )):
        raise ValueError("BGM handoff requires explicit clean instrumental-content checks")
    cue_id = getattr(artifact, "cue_id", None)
    scene_id = getattr(artifact, "scene_id", None)
    provenance = artifact.provenance
    engine_id = getattr(artifact, "engine_id", None)
    asset_id = getattr(provenance, "asset_id", None)
    license_text = getattr(provenance, "license_or_permission", None)
    source_asset_hash = getattr(artifact, "source_asset_sha256", digest)
    if not isinstance(source_asset_hash, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", source_asset_hash):
        raise ValueError("BGM handoff must preserve the original source asset SHA-256")
    start_ms = getattr(artifact, "start_ms", None)
    duration_ms = getattr(artifact, "duration_ms", None)
    if not all((isinstance(cue_id, str) and cue_id.strip(),
                isinstance(scene_id, str) and scene_id.strip())):
        raise ValueError("BGM cue_id and scene_id are required")
    if not all(isinstance(value, str) and value.strip() for value in (engine_id, asset_id, license_text)):
        raise ValueError("BGM handoff requires engine ID, asset ID and license/provenance text")
    return MixTrack(
        track_id=f"bgm-{cue_id}",
        scene_id=scene_id,
        kind="bgm",
        source_repository="BgmMason-TS",
        asset_path=path,
        source_sha256=digest,
        start_ms=start_ms,
        duration_ms=duration_ms,
        gain_db=gain_db,
        pan=pan,
        duck_under_speech=duck_under_speech,
        fade_in_ms=fade_in_ms,
        fade_out_ms=fade_out_ms,
        source_engine_id=engine_id,
        source_asset_id=asset_id,
        source_license_or_permission=license_text,
        source_asset_sha256=source_asset_hash,
        source_codec_name=getattr(artifact, "source_codec_name", None),
        source_container_format=getattr(artifact, "source_container_format", None),
        source_sample_rate_hz=getattr(artifact, "source_sample_rate_hz", None),
        source_channels=getattr(artifact, "source_channels", None),
        source_size_bytes=getattr(artifact, "source_size_bytes", None),
        source_acquisition_route=getattr(provenance, "acquisition_route", None),
        source_origin=getattr(provenance, "source", None),
        source_creator=getattr(provenance, "creator", None),
        source_url=getattr(provenance, "source_url", None),
        source_license_name=getattr(provenance, "license_name", None),
        source_license_version=getattr(provenance, "license_version", None),
        source_license_url=getattr(provenance, "license_url", None),
        source_downloaded_on=getattr(provenance, "downloaded_on", None),
        source_attribution=getattr(provenance, "attribution", None),
        source_restrictions=getattr(provenance, "restrictions", None),
        source_non_commercial_exception_approved=getattr(
            provenance, "non_commercial_exception_approved", None
        ),
        source_trim_start_ms=getattr(artifact, "trim_start_ms", 0),
        source_trim_end_ms=getattr(artifact, "trim_end_ms", None),
        source_fade_in_ms=getattr(artifact, "fade_in_ms", 0),
        source_fade_out_ms=getattr(artifact, "fade_out_ms", 0),
        source_gain_db=getattr(artifact, "gain_db", 0.0),
        source_looped=getattr(artifact, "looped", False),
    )
