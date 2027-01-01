# AudioMason-TS — Original Architecture v0.1

## Status and design constraints

This document defines an independently designed architecture. All projects named in the README candidate tables are **reference material only**. Their code, models, weights, packages, APIs, adapters and assets are not runtime dependencies and must not be copied, forked or vendored.

The implementation target is Android-phone-friendly development and GitHub Actions: small Python modules, deterministic CPU tests, no assumed desktop GPU, no model-weight downloads in CI, and explicit manifests. The shared delivery baseline is 24 kHz mono PCM16 WAV where required by the downstream contract; internal calculations must not be forced to use that format if a later verified need justifies another representation.

## Responsibility boundary

AudioMason owns:
- immutable dialogue intake and language-aware text preparation;
- speaker profiles and per-line delivery intent;
- speech-generation orchestration, alignment evidence and speech QC;
- vocalization event handling where explicitly approved;
- final assembly of approved dialogue, SFX and BGM;
- export, manifests and handoff to HyperAutomation-TS / VideoMason-TS.

It does not own story decisions, rewrite dialogue, create unapproved vocal events, compose BGM or design SFX.

## Original pipeline

```text
Director-approved request
        |
        v
Request Validator ----> immutable source-text hash
        |
        v
Language Frontend
  |-- script / Unicode normalization (non-destructive)
  |-- pronunciation dictionary + rule pipeline
  |-- language and token segmentation
  v
Voice Profile Resolver
        |
        v
Prosody Planner
  |-- emotion / delivery intent
  |-- pause and phrase boundaries
  |-- pace / emphasis / intensity plan
  v
Speech Engine Boundary
  |-- backend capability declaration
  |-- speech generation (implementation decision pending)
  v
Audio Evidence + Alignment
  |-- measured duration / segment timing
  |-- alignment confidence (never fabricated)
  v
Speech QC --> human review when evidence is insufficient
        |
        v
Audio Mixer <--- approved SFX stems / BGM stems
        |
        v
Master QC -> export -> manifest -> handoff
```

## Original modules

| Module | Responsibility | Initial implementation shape |
|---|---|---|
| `request_guard` | Validate audio mode, speaker IDs, text, timeline and approval. | Pure Python contracts and strict validation. |
| `text_integrity` | Preserve exact source dialogue and prove no silent rewriting. | Unicode-safe source hash plus exact text comparison. |
| `language_frontend` | Normalize only safe formatting; segment Hindi, Urdu and English; preserve nukta and script distinctions. | Explicit rules and editable lexicons; unknown words remain unchanged. |
| `pronunciation_map` | Store user-approved grapheme/phoneme hints and proper-name overrides. | Project-owned data format; no dependency on candidate G2P tools. |
| `voice_registry` | Keep stable speaker identity separate from line-level emotion. | Small versioned JSON profiles. |
| `prosody_planner` | Convert delivery intent into phrase, pause, pace and emphasis instructions. | Deterministic rule engine with transparent outputs. |
| `speech_engine_contract` | Define input, capability report, output and failure states for a future speech synthesizer. | Abstract internal protocol only; no provider/model adapter. |
| `alignment_evidence` | Record measured segment timing and confidence. | Use actual generated audio measurements; never invent word timings. |
| `speech_qc` | Check source-text fidelity evidence, clipping, silence, duration and file integrity. | Deterministic signal checks plus explicit human-review flags. |
| `mixer` | Combine approved stems, apply gain, fades and ducking, export master. | Small block-based PCM processing; bounded memory. |
| `manifest` | Record source hashes, voice profile version, settings, timing, QC and asset provenance. | Versioned JSON contract. |

## Voice and delivery model

The 12 proposed speaker slots remain profile slots, not a claim that 12 natural voices already exist. A profile contains a stable ID, language/script coverage, voice description, pronunciation overrides and supported delivery controls. Emotion, speed, emphasis and pauses are line-level instructions; they must not silently mutate the speaker identity or dialogue.

Vocalizations are typed events. Spoken interjections remain immutable speech text. Laughs, gasps, sighs and similar events require explicit Director approval and must be reported separately from dialogue. If identity matching cannot be demonstrated, the result is marked uncertain rather than represented as the character's confirmed voice.

## Candidate-inspired research map (reference only)

The README candidate roster covers native TTS, voice identity, pronunciation, alignment, speaker verification, enhancement and vocalization. Research ideas may inform:
- streaming/chunk scheduling and explicit pause controls;
- pronunciation frontends and language-specific lexicons;
- stable speaker profiles separated from per-line prosody;
- segment alignment and confidence reporting;
- audio integrity and speaker-consistency evidence;
- typed non-speech event handling.

These are general design ideas, not imported implementations. No candidate package, API, model, tokenizer, voice, checkpoint or code may be used.

## Critical feasibility gate: natural speech generation

Text normalization, pronunciation planning, voice profiles, prosody planning, mixing and QC can be implemented independently with lightweight code. **Natural, intelligible Hindi/Urdu/English speech generation is a separate unresolved engineering problem.** A procedural tone/formant demonstration is not equivalent to production TTS. This architecture deliberately leaves the speech engine boundary honest and unimplemented until the user chooses an acceptable path. No fake voice output will be labelled as completed TTS.

## Contracts and output

Every line carries a request ID, scene/line ID, immutable text, language, speaker profile ID, delivery plan and timeline reference. A speech result must include actual file metadata, measured duration, engine build identifier, configuration hash and QC state. A master package includes stems, mix, timing evidence, mode/layer manifest, provenance and warnings.

## Build order

1. Lock request, immutable-text, speaker-profile and timeline contracts.
2. Implement language frontend, pronunciation map and prosody planner with unit tests.
3. Resolve the natural speech-generation feasibility gate with the user.
4. Implement only the approved speech path; test on CPU and measure memory/time.
5. Implement measured alignment and speech QC.
6. Implement bounded-memory mixer and handoff manifests.
7. Validate end-to-end with real listening review; CI success alone is not audio-quality approval.

## Acceptance gates

- Dialogue is byte/text faithful after the explicitly defined Unicode handling.
- Nukta-bearing Urdu/Hindi test words are preserved and have explicit pronunciation records where needed.
- Unsupported language or delivery requests fail clearly.
- Timing is measured or marked unknown; no fabricated word alignment.
- No candidate code/model/package/API is imported.
- CPU tests are deterministic, lightweight and runnable in GitHub Actions.
- Naturalness and speaker identity require human listening approval.
