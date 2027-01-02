# SpeechMason-TS

## Five governing rules

1. Study candidate methods as inspiration and implement an original architecture.
2. Candidates are reference-only: no integration, dependencies, forks, vendoring, copying or shipping candidate code/models/weights/packages/adapters.
3. Keep development practical on Android and GitHub, lightweight and CPU-first where feasible, reproducible and GitHub Actions-friendly.
4. Pause and ask the user about material blockers, trade-offs, unclear requirements and licensing concerns.
5. Report verifiable per-repository and overall progress with milestone notes; percentages are not time estimates.

Candidate lists remain preserved as REFERENCE ONLY. ARCHITECTURE.md has been synchronized with this locked README.

## Purpose and ownership

SpeechMason-TS generates AI voiceover and owns final audio mixing, QC and export. HyperAutomation-TS owns story, scenes, immutable dialogue, approvals and timeline. SfxMason-TS generates sound effects; BgmMason-TS generates instrumental BGM. SpeechMason combines only approved handoffs.

## Locked Phase 1 language and input

- Hindi only.
- Devanagari is the primary/canonical input script.
- No Urdu, English or Roman-Hindi expansion in Phase 1 without approval.
- Dialogue is immutable: do not translate, paraphrase, add, remove or rewrite supplied words.

## Locked six-voice roster

| Voice slot | Role |
|---|---|
| Character Male 1 | Male character voice |
| Character Male 2 | Male character voice |
| Character Female 1 | Female character voice |
| Character Female 2 | Female character voice |
| Narrator Male | Dedicated narrator voice |
| Narrator Female | Dedicated narrator voice |

The four character voices are for characters. Narration must use one of the two dedicated narrator voices; narrator voices are not assigned to character roles. Each narrated video selects one narrator voice. The approved roster is six, not twelve.

## Mandatory Hindi pronunciation suite

Every voice must be tested against द, ध, ढ, स, श, ज्ञ, क्ष, अं, क़, ख़, ग़, फ़ and ज़, including contrasts and contextual word/sentence tests. Include ज़िंदगी, क़रीब, फ़रिश्ता, छत, खिड़की and पढ़ाई. Test aspirated/unaspirated and nukta distinctions; Devanagari input alone does not guarantee correct pronunciation. Require listening review for every voice before production approval.

## Voice expression and performance controls

Controls are configurable per line and, where supported, within a line; they are not fixed personalities of the six base voices.

| Category | Controls |
|---|---|
| Delivery | Confidence, whisper, stammer |
| Non-speech vocal events | Cough, whistle |
| Syllable shaping | Optional elongation/drag of a selected sound or syllable (e.g. Saagar → Saa-gaar); never compulsory |
| Voice texture | Suppressed/muffled; heavy/deep |
| Pitch and rate | Independently controlled high/low pitch and fast/slow delivery |
| Timing | Short/long, suspense and dramatic pauses; deliberate silence |

Fast delivery is valid for horror urgency and panic. Horror is not limited to slow speech or elongation. Support contrast and transitions such as normal-to-whisper, sudden acceleration, fast-to-slow, pitch changes and silence. Elongation is optional and targets selected syllables, not uniform word slowing. Cough and whistle are non-speech events; validate their generation and identity, and never claim unsupported controls are applied.

## Pipeline

1. Validate approved request, Hindi/Devanagari input, speaker, controls and timeline.
2. Preserve dialogue and prepare pronunciation without changing wording.
3. Resolve one of the six voice profiles.
4. Convert delivery instructions into model-neutral controls.
5. Generate AI speech through an independently implemented speech-generation engine boundary.
6. Validate pronunciation, dialogue fidelity, voice consistency and audio integrity.
7. Receive approved SFX and instrumental BGM.
8. Mix voice, SFX and optional BGM on the approved timeline.
9. Export audio, timing/voice metadata, provenance and QC report.

Suggested modules: request validation, text integrity, Hindi frontend, pronunciation lexicon/test suite, six-slot voice registry, expression planner, speech engine, vocal-event handling, speech QC, timeline mixer and manifest/export.

## Candidate research pool — reference only

Preserve and study: Indic Tiny TTS Hindi, Laghu TTS, Mithi Tiny, Tiny Voca Indic, Maya 2 Native, Mithi v1 Flash, Mithi v2 Flash, Mithi v1 Edge, IndicVoice-82M, MOSS-TTS v1.5 and MOSS-TTS-Local-Transformer-v1.5. None is approved as a runtime integration. Evaluate pronunciation, expression, naturalness, runtime, hardware and exact licensing as research only.

## Handoff and quality gates

SpeechMason owns final gain staging, dialogue-aware ducking, fades, master QC and export. Preserve source event/cue IDs, timing, format, provenance and QC status in versioned manifests. Validate formats explicitly. A successful model call or valid WAV is not production proof: require listening-verified Hindi pronunciation, exact dialogue fidelity, stable voices, demonstrated controls, non-speech event verification, technical integrity and rights review.

## Verified repository status

The phase-1-foundation branch contains the initial request/voice contracts, Hindi Devanagari validation, mandatory pronunciation-suite constants, and a bounded-memory PCM16 WAV timeline mixer. The mixer supports timeline placement, mono/stereo input, per-track gain and fades, dialogue-aware BGM ducking, source SHA-256 verification, stereo WAV export, technical QC reporting, and an explicit human-listening approval gate. It currently requires source WAV files to match the master sample rate and rejects FLAC rather than mislabelling WAV output. The new mixer tests and the existing contract suite passed in GitHub Actions (33 tests). This is a real DSP/mixing milestone, not a speech-generation milestone: no Hindi speech engine or production voice-generation output is implemented or approved yet.

**Phase 1: Hindi / Devanagari / six voice slots / AI-generated voiceover / instrumental BGM.**

## Additional speech, vocal-event and audio-processing candidates — reference only

Preserve these research directions; none is approved for integration:
- Voice identity/cloning research: OpenVoice; GPT-SoVITS.
- Hindi/Indic pronunciation frontend: eSpeak NG and language-specific G2P/lexicon research.
- Word alignment: WhisperX; Montreal Forced Aligner.
- Speaker verification: SpeechBrain.
- Noise reduction: DeepFilterNet.
- Audio processing: Pedalboard; FFmpeg.
- Non-speech vocal events / expressive speech: Mira Piper, Dia TTS, Goldfinch, Chatterbox-Turbo and Bark.
- Additional Urdu comparison references from the earlier research list (Nawa-TTS, Indic-Speak and tiny-voca-urdu) remain historical research references only; they do not expand Phase 1 beyond Hindi.

These names are retained for research traceability only. Do not integrate their code, models, weights, packages or APIs. Validate exact licensing, language coverage, hardware needs and capabilities before using any general idea in an independently written implementation.
