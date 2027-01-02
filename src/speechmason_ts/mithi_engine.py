"""SpeechEngine implementation for the pinned local-CPU Mithi adapter."""
from __future__ import annotations

from array import array
import hashlib
import math
import os
from pathlib import Path
import re
import sys
import wave

from .contracts import VoiceSlot, dialogue_sha256
from .engine import (
    SpeechArtifact,
    SpeechCapabilities,
    SpeechEngine,
    SpeechRequest,
    requested_delivery_controls,
    validate_speech_artifact,
    validate_speech_request,
)
from .mithi_adapter import MithiAdapter, SAMPLE_RATE_HZ


class MithiSpeechEngine:
    """Turn Director dialogue lines into verified Mithi WAV artifacts.

    Mithi's voice profile is fixed for the whole line/video assignment. This
    adapter does not pretend to implement dynamic expression. It supports
    modest pitch-preserving script pacing plus pauses/fades using local PCM DSP.
    """

    engine_id = MithiAdapter.engine_id
    _slots = frozenset(VoiceSlot)
    _controls = frozenset({"script_pauses", "fade_in", "fade_out", "pacing"})

    def __init__(self, adapter: MithiAdapter, output_dir: Path) -> None:
        self.adapter = adapter
        self.output_dir = Path(output_dir).resolve()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._capabilities = SpeechCapabilities(
            engine_id=self.engine_id,
            languages=frozenset({"hi-IN"}),
            voice_slots=self._slots,
            delivery_controls=self._controls,
            supports_exact_text_input=True,
            execution_device="cpu",
            execution_location="local",
        )

    @property
    def capabilities(self) -> SpeechCapabilities:
        return self._capabilities

    @staticmethod
    def _wsola_time_stretch(samples: array, speed: float) -> array:
        """Pitch-preserving WSOLA time stretch for the narrow Phase 1 pace controls.

        Speed above 1 shortens speech; speed below 1 lengthens it. The modest
        factors used by Phase 1 avoid aggressive artefacts and add no dependency.
        """
        if not samples:
            return array("h")
        if not 0.80 <= speed <= 1.20:
            raise ValueError("speech pacing stretch factor is outside the safe Phase 1 range")
        if abs(speed - 1.0) < 1e-9:
            return array("h", samples)

        source_count = len(samples)
        frame_size = min(960, source_count)
        if frame_size < 96:
            raise ValueError("speech segment is too short for pitch-preserving pacing")
        synthesis_hop = max(48, frame_size // 2)
        search_radius = min(120, max(8, frame_size // 8))
        target_count = max(1, round(source_count / speed))
        output_count = target_count + frame_size
        output = array("d", [0.0]) * output_count
        weights = array("d", [0.0]) * output_count
        previous_source = 0
        output_position = 0
        first = True

        while output_position < target_count:
            if first:
                source_position = 0
                first = False
            else:
                expected = previous_source + round(synthesis_hop * speed)
                lower = max(0, expected - search_radius)
                upper = min(source_count - frame_size, expected + search_radius)
                if upper < lower:
                    source_position = max(0, min(source_count - frame_size, expected))
                else:
                    best_score = float("-inf")
                    source_position = max(lower, min(upper, expected))
                    overlap = min(synthesis_hop, target_count - output_position)
                    for candidate in range(lower, upper + 1, 2):
                        score = 0.0
                        for offset in range(0, overlap, 8):
                            weight = weights[output_position + offset]
                            if weight:
                                existing = output[output_position + offset] / weight
                                score += existing * samples[candidate + offset]
                        if score > best_score:
                            best_score = score
                            source_position = candidate

            for offset in range(frame_size):
                destination = output_position + offset
                if destination >= output_count:
                    break
                source_index = source_position + offset
                sample = samples[source_index] if source_index < source_count else 0
                window = 0.5 - 0.5 * math.cos(
                    2.0 * math.pi * offset / max(1, frame_size - 1)
                )
                output[destination] += sample * window
                weights[destination] += window

            previous_source = source_position
            output_position += synthesis_hop

        stretched = array("h")
        for index in range(target_count):
            value = output[index] / weights[index] if weights[index] else 0.0
            stretched.append(max(-32768, min(32767, round(value))))
        return stretched

    @staticmethod
    def _postprocess_wav(path: Path, line) -> frozenset[str]:
        requested = requested_delivery_controls(line)
        controls = requested & MithiSpeechEngine._controls
        if not controls:
            return frozenset()
        with wave.open(str(path), "rb") as reader:
            if reader.getcomptype() != "NONE" or reader.getsampwidth() != 2:
                raise ValueError("Mithi output must be uncompressed PCM16 WAV")
            if reader.getnchannels() != 1 or reader.getframerate() != SAMPLE_RATE_HZ:
                raise ValueError("Mithi output must be mono 24 kHz WAV")
            params = reader.getparams()
            samples = array("h")
            samples.frombytes(reader.readframes(reader.getnframes()))
        if sys.byteorder != "little":
            samples.byteswap()

        if line.delivery.pacing == "slow":
            samples = MithiSpeechEngine._wsola_time_stretch(samples, 0.92)
        elif line.delivery.pacing == "fast":
            samples = MithiSpeechEngine._wsola_time_stretch(samples, 1.08)

        count = len(samples)
        fade_in = min(count, round(line.delivery.fade_in_ms * SAMPLE_RATE_HZ / 1000))
        fade_out = min(count, round(line.delivery.fade_out_ms * SAMPLE_RATE_HZ / 1000))
        if fade_in:
            for i in range(fade_in):
                samples[i] = round(samples[i] * (i + 1) / fade_in)
        if fade_out:
            start = count - fade_out
            for i in range(fade_out):
                samples[start + i] = round(samples[start + i] * (fade_out - i) / fade_out)

        before = round(line.delivery.pause_before_ms * SAMPLE_RATE_HZ / 1000)
        after = round(line.delivery.pause_after_ms * SAMPLE_RATE_HZ / 1000)
        if before or after:
            samples = array("h", [0]) * before + samples + array("h", [0]) * after
        if sys.byteorder != "little":
            samples.byteswap()

        temporary = path.with_name(path.stem + ".processed.wav")
        try:
            with wave.open(str(temporary), "wb") as writer:
                writer.setparams(params)
                writer.writeframes(samples.tobytes())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
        return controls

    def synthesize(self, request: SpeechRequest) -> SpeechArtifact:
        validate_speech_request(request, self.capabilities)
        if request.output_format != "wav":
            raise ValueError("Mithi Phase 1 engine currently exports WAV only")
        if request.sample_rate_hz != SAMPLE_RATE_HZ:
            raise ValueError(f"Mithi output is fixed at {SAMPLE_RATE_HZ} Hz; resampling is not implicit")
        line = request.line
        if not line.voice_profile:
            raise ValueError("Director line must include an explicit fixed Mithi voice_profile")

        safe_id = re.sub(r"[^A-Za-z0-9._-]+", "_", line.line_id).strip("._-")[:48] or "line"
        digest = dialogue_sha256(line.text)
        target = self.output_dir / f"{safe_id}-{digest[:12]}-{line.voice_profile}.wav"
        raw = self.output_dir / f".{safe_id}-{digest[:12]}.raw.wav"
        if target.exists() or raw.exists():
            raise FileExistsError(f"refusing to overwrite existing speech artifact: {target}")
        try:
            self.adapter.save_wav(line.text, line.voice_profile, raw)
            applied = self._postprocess_wav(raw, line)
            os.replace(raw, target)
        finally:
            raw.unlink(missing_ok=True)

        with wave.open(str(target), "rb") as wav:
            if (
                wav.getcomptype() != "NONE"
                or wav.getsampwidth() != 2
                or wav.getframerate() != request.sample_rate_hz
                or wav.getnchannels() != 1
                or wav.getnframes() <= 0
            ):
                target.unlink(missing_ok=True)
                raise RuntimeError("Mithi WAV must be non-empty mono PCM16 at the SpeechMason sample rate")
            duration_ms = round(wav.getnframes() * 1000 / wav.getframerate())
        output_digest = hashlib.sha256()
        with target.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                output_digest.update(block)
        artifact = SpeechArtifact(
            path=target,
            engine_id=self.engine_id,
            voice_slot=line.voice_slot,
            line_id=line.line_id,
            scene_id=line.scene_id,
            start_ms=line.start_ms,
            source_text_sha256=digest,
            sample_rate_hz=request.sample_rate_hz,
            duration_ms=duration_ms,
            applied_controls=applied,
            output_sha256=output_digest.hexdigest(),
            voice_profile=line.voice_profile,
        )
        validate_speech_artifact(request, artifact, self.capabilities)
        return artifact
