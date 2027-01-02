# SpeechMason-TS

## Five governing rules

1. Study candidate methods as inspiration and implement an original architecture.
2. Candidates are reference-only: no integration, dependencies, forks, vendoring, copying or shipping candidate code/models/weights/packages/adapters.
3. The entire SpeechMason architecture—not merely its speech-generation step—must be strictly local CPU-based. Design every component and dependency for local CPU execution; no cloud runtime, hosted processing, remote inference or GPU requirement.
4. Speech generation must run strictly locally on CPU. No hosted TTS APIs, cloud inference or external speech-generation services. Keep the implementation lightweight, reproducible, Android-practical and GitHub Actions CPU-friendly.
5. Pause and ask the user about material blockers, trade-offs, unclear requirements and licensing concerns. Report verifiable per-repository and overall progress with milestone notes; percentages are not time estimates.

Candidate lists remain preserved as REFERENCE ONLY. ARCHITECTURE.md must stay synchronized with this locked README.

## Purpose and ownership

SpeechMason-TS generates speech/voiceover and owns speech processing, final audio mixing, QC and export. HyperAutomation-TS owns story, scenes, immutable dialogue, approvals and timeline. SfxMason-TS generates sound effects; BgmMason-TS generates instrumental BGM. SpeechMason combines only approved handoffs.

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

## Approved Phase 1 expression scope

Keep expressive controls deliberately limited. Do not add advanced expression features in the name of perfection or expand this scope without the user's explicit approval.

### Four character voices

1. Neutral voice.
2. Pauses placed according to script requirements.
3. Calm voice.
4. Voice fade-in and fade-out according to script requirements.
5. Pacing according to script requirements.

### Two narrator voices

1. Crisp and confident delivery.
2. Soft and calm delivery.
3. Pacing according to script requirements.

Apply character and narrator controls only to their respective voice groups. Do not silently introduce additional emotion labels, vocal effects, pitch controls or other expression features.

## Mandatory pronunciation — non-negotiable

Pronunciation accuracy is mandatory with no compromise. Every one of the six voices must pass the required Hindi pronunciation suite and human listening review before production approval.

Test these sounds and distinctions: द, ध, ढ, स, श, ज्ञ, क्ष, अं, क़, ख़, ग़, फ़ and ज़. Include contextual word/sentence tests and the words ज़िंदगी, क़रीब, फ़रिश्ता, छत, खिड़की and पढ़ाई. Test aspirated/unaspirated and nukta distinctions. Devanagari input alone does not guarantee correct pronunciation.

A voice that fails pronunciation review must not be marked as passed or production-ready. Do not trade pronunciation accuracy for speed, convenience or expressive effects.

## Pipeline

1. Validate the approved request, Hindi/Devanagari input, speaker, approved expression controls and timeline.
2. Preserve dialogue exactly and prepare pronunciation without changing wording.
3. Resolve one of the six approved voice profiles.
4. Apply only the expression controls allowed for that voice group.
5. Generate speech through an independently implemented, strictly local CPU-based speech-generation engine. No hosted or cloud speech generation.
6. Verify pronunciation, dialogue fidelity, voice consistency and audio integrity through technical checks and human listening.
7. Receive approved SFX and instrumental BGM.
8. Mix voice, SFX and optional BGM on the approved timeline.
9. Export audio, timing/voice metadata, provenance and QC report.

Suggested modules: request validation, text integrity, Hindi frontend, pronunciation lexicon/test suite, six-slot voice registry, limited expression planner, local CPU speech engine, speech QC, timeline mixer and manifest/export.

## Candidate research pool — reference only

Preserve and study: Indic Tiny TTS Hindi, Laghu TTS, Mithi Tiny, Tiny Voca Indic, Maya 2 Native, Mithi v1 Flash, Mithi v2 Flash, Mithi v1 Edge, IndicVoice-82M, MOSS-TTS v1.5 and MOSS-TTS-Local-Transformer-v1.5. None is approved as a runtime integration. Evaluate pronunciation, naturalness, CPU feasibility, runtime, hardware and exact licensing as research only. Any chosen implementation must independently satisfy the strict local CPU requirement.

## Handoff and quality gates

SpeechMason owns speech output, final gain staging, dialogue-aware ducking, approved fades, master QC and export. Preserve source event/cue IDs, timing, format, provenance and QC status in versioned manifests. Validate formats explicitly.

A successful generation call or valid WAV is not production proof. Production approval requires:
- Exact dialogue fidelity.
- Pronunciation pass for every voice, including human listening review.
- Demonstrated implementation of the approved expression controls.
- Technical audio integrity and rights/provenance review.

## Verified repository status

The phase-1-foundation branch contains the initial request/voice contracts, Hindi Devanagari validation, mandatory pronunciation-suite constants, and a bounded-memory PCM16 WAV timeline mixer. The mixer supports timeline placement, mono/stereo input, per-track gain and fades, dialogue-aware BGM ducking, source SHA-256 verification, stereo WAV export, technical QC reporting, and an explicit human-listening approval gate. It currently requires source WAV files to match the master sample rate and rejects FLAC rather than mislabelling WAV output. The mixer tests and existing contract suite passed in GitHub Actions (44 tests). The default master sample rate is aligned to the shared 24 kHz PCM16 handoff baseline; callers may select another supported rate only when every source matches it.

A preliminary non-destructive Hindi frontend now tokenizes Devanagari and maps common graphemes, nukta forms, aspirated consonants and selected conjuncts to explicit phone symbols; it is a starter G2P layer, not a complete pronunciation model or speech synthesizer. This is a real DSP/mixing and frontend milestone, not a speech-generation milestone: no Hindi speech engine or production voice-generation output is implemented or approved yet. Strict local CPU-based speech generation and the narrowed expression scope remain implementation requirements, not completed features.

**Phase 1: Hindi / Devanagari / six voice slots / strictly local CPU speech generation / limited approved expressions / mandatory pronunciation accuracy.**

## Additional speech and audio-processing candidates — reference only

Preserve these research directions; none is approved for integration:
- Voice identity/cloning research: OpenVoice; GPT-SoVITS.
- Hindi/Indic pronunciation frontend: eSpeak NG and language-specific G2P/lexicon research.
- Word alignment: WhisperX; Montreal Forced Aligner.
- Speaker verification: SpeechBrain.
- Noise reduction: DeepFilterNet.
- Audio processing: Pedalboard; FFmpeg.
- Non-speech vocal events / expressive speech: Mira Piper, Dia TTS, Goldfinch, Chatterbox-Turbo and Bark.
- Additional Urdu comparison references from the earlier research list (Nawa-TTS, Indic-Speak and tiny-voca-urdu) remain historical research references only; they do not expand Phase 1 beyond Hindi.

These names are retained for research traceability only. Do not integrate their code, models, weights, packages or APIs. Validate exact licensing, language coverage, CPU feasibility and capabilities before using any general idea in an independently written implementation.
