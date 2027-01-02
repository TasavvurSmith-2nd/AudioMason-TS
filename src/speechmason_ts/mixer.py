"""Bounded-memory PCM WAV timeline mixer for SpeechMason-TS.

The renderer performs technical mixing only. It never marks a master as
human-approved; listening review remains a separate release gate.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import math
import os
from pathlib import Path
import struct
import tempfile
import wave

from .mixing import MasterArtifact, MixPlan, MixTrack, validate_master_artifact


@dataclass(frozen=True)
class MixQCReport:
    output_sha256: str
    total_frames: int
    sample_rate_hz: int
    peak_dbfs: float
    rms_dbfs: float
    nonzero_sample_count: int
    clipped_sample_count: int
    silent_frame_count: int
    technical_passed: bool
    notes: tuple[str, ...] = ()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_source(track: MixTrack, sample_rate_hz: int):
    path = track.asset_path
    if not path.is_file():
        raise FileNotFoundError(f"audio source does not exist: {path}")
    actual_hash = _sha256(path)
    if actual_hash.lower() != track.source_sha256.lower():
        raise ValueError(f"source SHA-256 mismatch for track {track.track_id}")

    reader = wave.open(str(path), "rb")
    if reader.getcomptype() != "NONE" or reader.getsampwidth() != 2:
        reader.close()
        raise ValueError(f"track {track.track_id} must be uncompressed 16-bit PCM WAV")
    if reader.getnchannels() not in (1, 2):
        reader.close()
        raise ValueError(f"track {track.track_id} must be mono or stereo")
    actual_rate = reader.getframerate()
    if actual_rate != sample_rate_hz:
        reader.close()
        raise ValueError(
            f"track {track.track_id} sample rate {actual_rate} does not "
            f"match master rate {sample_rate_hz}; resampling is not implicit"
        )
    frames = reader.getnframes()
    expected = round(track.duration_ms * sample_rate_hz / 1000)
    if abs(frames - expected) > 1:
        reader.close()
        raise ValueError(
            f"track {track.track_id} file duration does not match declared duration"
        )
    return reader, frames


def _merge_speech_intervals(tracks: tuple[MixTrack, ...], rate: int):
    intervals = sorted(
        (
            round(track.start_ms * rate / 1000),
            round((track.start_ms + track.duration_ms) * rate / 1000),
        )
        for track in tracks
        if track.kind == "speech"
    )
    merged: list[list[int]] = []
    for start, end in intervals:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return tuple((start, end) for start, end in merged)


def _duck_envelope(frame: int, intervals, attack_frames: int, release_frames: int) -> float:
    envelope = 0.0
    for start, end in intervals:
        if start <= frame < end:
            # The attack ramp is deliberately completed before speech begins.
            # Do not restart it at `start`, or the BGM level jumps back up.
            envelope = 1.0
        elif attack_frames and start - attack_frames < frame < start:
            value = (frame - (start - attack_frames)) / attack_frames
            envelope = max(envelope, value)
        elif release_frames and end <= frame < end + release_frames:
            value = 1.0 - (frame - end) / release_frames
            envelope = max(envelope, value)
    return min(1.0, envelope)


def render_mix(
    plan: MixPlan,
    output_path: Path,
    *,
    block_frames: int = 4096,
) -> tuple[MasterArtifact, MixQCReport]:
    """Render an approved mix plan to PCM16 WAV using bounded block buffers.

    FLAC is intentionally rejected until a separately approved encoder exists.
    Source WAVs must already match the requested master sample rate.
    """
    if plan.output_format != "wav":
        raise ValueError("the built-in renderer currently supports WAV only; FLAC is not enabled")
    if block_frames <= 0:
        raise ValueError("block_frames must be positive")

    target = Path(output_path)
    if not target.is_absolute():
        raise ValueError("output_path must be absolute")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(f"refusing to overwrite existing master: {target}")
    if any(track.asset_path.resolve() == target.resolve() for track in plan.tracks):
        raise ValueError("output_path cannot overwrite a source track")

    rate = plan.sample_rate_hz
    total_frames = round(plan.timeline_duration_ms * rate / 1000)
    if total_frames <= 0:
        raise ValueError("timeline is shorter than one output sample")
    opened = []
    temp_path = None
    notes: list[str] = []
    try:
        sources = []
        for track in plan.tracks:
            reader, frames = _read_source(track, rate)
            opened.append(reader)
            sources.append((track, reader, frames))
        speech_intervals = _merge_speech_intervals(plan.tracks, rate)
        attack_frames = round(plan.ducking.attack_ms * rate / 1000)
        release_frames = round(plan.ducking.release_ms * rate / 1000)
        attenuation = 10 ** (-plan.ducking.attenuation_db / 20)

        with tempfile.NamedTemporaryFile(
            prefix=f".{target.stem}.", suffix=".tmp.wav", dir=target.parent, delete=False
        ) as temporary:
            temp_path = Path(temporary.name)

        peak = 0.0
        sum_squares = 0.0
        nonzero_samples = 0
        clipped = 0
        silent = 0
        with wave.open(str(temp_path), "wb") as writer:
            writer.setnchannels(2)
            writer.setsampwidth(2)
            writer.setframerate(rate)

            for block_start in range(0, total_frames, block_frames):
                block_end = min(total_frames, block_start + block_frames)
                count = block_end - block_start
                left = [0.0] * count
                right = [0.0] * count

                for track, reader, source_frames in sources:
                    track_start = round(track.start_ms * rate / 1000)
                    track_end = track_start + source_frames
                    overlap_start = max(block_start, track_start)
                    overlap_end = min(block_end, track_end)
                    if overlap_start >= overlap_end:
                        continue

                    source_offset = overlap_start - track_start
                    overlap_frames = overlap_end - overlap_start
                    reader.setpos(source_offset)
                    raw = reader.readframes(overlap_frames)
                    channels = reader.getnchannels()
                    sample_count = overlap_frames * channels
                    samples = struct.unpack("<" + "h" * sample_count, raw)
                    gain = 10 ** (track.gain_db / 20)
                    fade_in_frames = round(track.fade_in_ms * rate / 1000)
                    fade_out_frames = round(track.fade_out_ms * rate / 1000)

                    if channels == 1:
                        pan_angle = (track.pan + 1.0) * math.pi / 4.0
                        pan_left, pan_right = math.cos(pan_angle), math.sin(pan_angle)
                    else:
                        pan_left = 1.0 - max(0.0, track.pan)
                        pan_right = 1.0 + min(0.0, track.pan)

                    destination_offset = overlap_start - block_start
                    for index in range(overlap_frames):
                        absolute_frame = overlap_start + index
                        source_frame = source_offset + index
                        fade_gain = 1.0
                        if fade_in_frames and source_frame < fade_in_frames:
                            fade_gain *= min(1.0, (source_frame + 1) / fade_in_frames)
                        if fade_out_frames and source_frame >= source_frames - fade_out_frames:
                            fade_gain *= min(1.0, (source_frames - source_frame) / fade_out_frames)

                        duck_gain = fade_gain
                        if (
                            plan.ducking.enabled
                            and track.kind == "bgm"
                            and track.duck_under_speech
                            and speech_intervals
                        ):
                            env = _duck_envelope(
                                absolute_frame, speech_intervals, attack_frames, release_frames
                            )
                            duck_gain *= 1.0 + (attenuation - 1.0) * env

                        if channels == 1:
                            sample = samples[index] * gain * duck_gain
                            l_value, r_value = sample * pan_left, sample * pan_right
                        else:
                            sample_index = index * 2
                            l_value = samples[sample_index] * gain * duck_gain * pan_left
                            r_value = samples[sample_index + 1] * gain * duck_gain * pan_right

                        destination = destination_offset + index
                        left[destination] += l_value
                        right[destination] += r_value

                packed = bytearray()
                for index in range(count):
                    l_value, r_value = left[index], right[index]
                    peak = max(peak, abs(l_value), abs(r_value))
                    sum_squares += l_value * l_value + r_value * r_value
                    nonzero_samples += int(l_value != 0) + int(r_value != 0)
                    if abs(l_value) > 32767:
                        clipped += 1
                    if abs(r_value) > 32767:
                        clipped += 1
                    if l_value == 0 and r_value == 0:
                        silent += 1
                    l_sample = max(-32768, min(32767, round(l_value)))
                    r_sample = max(-32768, min(32767, round(r_value)))
                    packed.extend(struct.pack("<hh", l_sample, r_sample))
                writer.writeframesraw(packed)

        os.replace(temp_path, target)
        temp_path = None
        output_hash = _sha256(target)
        peak_dbfs = 20 * math.log10(peak / 32768) if peak > 0 else float("-inf")
        total_samples = total_frames * 2
        rms = math.sqrt(sum_squares / total_samples) if total_samples else 0.0
        rms_dbfs = 20 * math.log10(rms / 32768) if rms > 0 else float("-inf")
        if clipped:
            notes.append("Hard limiting was required; inspect the mix and reduce source gains.")
        if nonzero_samples == 0:
            notes.append("Rendered master is digitally silent.")
        elif rms_dbfs <= -60.0:
            notes.append("Rendered master is below the minimum -60 dBFS technical signal floor.")
        notes.append("Technical render only; human listening approval is still required.")
        qc = MixQCReport(
            output_sha256=output_hash,
            total_frames=total_frames,
            sample_rate_hz=rate,
            peak_dbfs=peak_dbfs,
            rms_dbfs=rms_dbfs,
            nonzero_sample_count=nonzero_samples,
            clipped_sample_count=clipped,
            silent_frame_count=silent,
            technical_passed=(clipped == 0 and nonzero_samples > 0 and rms_dbfs > -60.0),
            notes=tuple(notes),
        )
        artifact = MasterArtifact(
            path=target,
            mix_id=plan.mix_id,
            duration_ms=plan.timeline_duration_ms,
            sample_rate_hz=rate,
            format="wav",
            qc_status="pending",
            qc_note="Technical render complete; human listening review required.",
        )
        return artifact, qc
    finally:
        for reader in opened:
            reader.close()
        if temp_path is not None:
            try:
                temp_path.unlink()
            except FileNotFoundError:
                pass


def approve_master_after_listening(
    plan: MixPlan,
    artifact: MasterArtifact,
    qc_report: MixQCReport,
    review_note: str,
) -> MasterArtifact:
    """Approve only a technically passing render with an explicit listening note."""
    if not qc_report.technical_passed:
        raise ValueError("technical QC failed; master cannot be approved")
    if qc_report.sample_rate_hz != plan.sample_rate_hz:
        raise ValueError("QC sample rate does not match the mix plan")
    if qc_report.total_frames != round(plan.timeline_duration_ms * plan.sample_rate_hz / 1000):
        raise ValueError("QC frame count does not match the authoritative timeline")
    if not artifact.path.is_file() or _sha256(artifact.path) != qc_report.output_sha256:
        raise ValueError("QC report does not match the rendered master file")
    if not isinstance(review_note, str) or not review_note.strip():
        raise ValueError("a non-empty human listening review note is required")
    approved = MasterArtifact(
        path=artifact.path,
        mix_id=artifact.mix_id,
        duration_ms=artifact.duration_ms,
        sample_rate_hz=artifact.sample_rate_hz,
        format=artifact.format,
        qc_status="approved",
        qc_note=review_note.strip(),
    )
    validate_master_artifact(plan, approved)
    return approved
