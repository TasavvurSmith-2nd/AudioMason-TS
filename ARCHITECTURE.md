# SpeechMason-TS — Locked Phase 1 Architecture

## Status and governing rules

This document is synchronized with the locked Phase 1 scope in README. It describes an original architecture, not a completed implementation. Candidate projects listed in README are **REFERENCE ONLY**: study concepts where useful, but do not integrate, depend on, fork, vendor, copy, or ship their code, models, weights, packages, APIs, adapters, voices, or assets.

1. Study candidate methods only as inspiration for original design.
2. Do not integrate any candidate or candidate-derived implementation.
3. The entire architecture must be strictly local CPU-based—not merely the speech-generation step. Every runtime component and dependency must execute locally on CPU; no cloud runtime, hosted processing, remote inference or GPU requirement. Keep it lightweight, reproducible, Android-practical and GitHub Actions CPU-friendly.
4. Raise material blockers and decisions to the user; do not silently change locked requirements.
5. Report evidence-based progress per repository and overall. Percentages represent verified milestones, not time estimates.

No implementation, test suite, CI workflow, or production voice output is assumed to exist unless verified in the repository.

## Purpose and ownership

SpeechMason-TS generates and manages dialogue voiceover, validates speech quality, mixes approved dialogue with SFX and instrumental BGM, and exports the final audio master with timing and provenance manifests.

It does not own story decisions, rewrite dialogue, create unapproved dialogue or vocalizations, generate SFX, or compose BGM.

- HyperAutomation-TS / Director owns story intent, approved dialogue, speaker assignment, scene/event approvals, and the authoritative timeline.
- SpeechMason owns voiceover generation, speech QC, final mix, dialogue-aware music ducking, master QC, and export.
- SfxMason owns SFX/Foley/ambience generation and its stems.
- BgmMason owns instrumental-only music generation and its stems.

## Locked Phase 1 scope

### Six fixed voice slots

| Slot | Use |
|---|---|
| Character Male 1 | Character dialogue only |
| Character Male 2 | Character dialogue only |
| Character Female 1 | Character dialogue only |
| Character Female 2 | Character dialogue only |
| Narrator Male | Dedicated narration only |
| Narrator Female | Dedicated narration only |

The four character slots must not be silently repurposed as narrators, and narrator slots must not be assigned to characters. Each narrated video selects one of the two narrator voices. These are required voice identities, not a claim that six production-ready voices already exist.

### Language and script

- Phase 1 supports **Hindi only**.
- Canonical input script is **Devanagari**.
- Do not silently translate, transliterate, paraphrase, normalize away, add, remove, or rewrite supplied dialogue.
- Preserve nukta characters and meaningful orthographic distinctions through intake, hashing, pronunciation preparation, and export.
- Unsupported languages fail clearly rather than being silently routed through Hindi.

### Pronunciation acceptance suite

Every voice must pass a pronunciation test suite and human listening review. Devanagari input alone is not evidence of correct pronunciation.

The mandatory sound coverage is: `द, ध, ढ, स, श, ज्ञ, क्ष, अं, क़, ख़, ग़, फ़, ज़`.

Representative test words include: `ज़िंदगी`, `क़रीब`, `फ़रिश्ता`, `छत`, `खिड़की`, and `पढ़ाई`.

Tests must cover contrastive examples, word position, connected speech, and all six voice slots. Store expected pronunciation guidance and review outcomes as project-owned test data. A failed or unreviewed voice is not production-approved.

## Delivery and expressive controls

Speaker identity is stable; delivery is configured per line and, where a future speech engine genuinely supports it, within a line. Controls are capability-declared, not falsely promised by a backend.

Required expressive intents:
- confidence;
- whisper;
- cough and whistle as explicitly requested vocal events;
- stammer;
- optional elongation/drag of a selected sound or syllable (for example, `Saa-gaar`), never compulsory;
- suppressed/muffled horror delivery;
- heavy/deep authoritative delivery;
- independently controlled high/low pitch;
- independently controlled fast/slow delivery;
- short, long, suspense, dramatic, deliberate-silence, and phrase-boundary pauses.

Horror delivery is not restricted to slow, deep, or elongated speech. Valid patterns include fast urgency, sudden acceleration, fast-to-slow transitions, normal-to-whisper transitions, pitch changes, and silence. The planner must preserve explicit timing and line intent rather than applying a single horror preset.

If a requested control is unsupported, report it as unsupported or degraded. Never claim the effect was applied when it was not.

## Original pipeline

```text
Director-approved Hindi dialogue + authoritative timeline
        |
        v
Request / Approval Guard
        |
        +--> immutable dialogue snapshot + source hash
        |
        v
Hindi Devanagari Frontend
        |
        +--> non-destructive Unicode validation
        +--> tokenization and pronunciation hints
        +--> project-owned pronunciation dictionary
        |
        v
Six-Slot Voice Resolver
        |
        v
Line Delivery Planner
        |
        +--> expression / pitch / speed / pause / timing
        +--> backend capability validation
        |
        v
Replaceable Speech Engine Boundary
        |
        +--> independently developed / approved generation path
        +--> explicit failure and unsupported-control reporting
        |
        v
Measured Audio + Alignment Evidence
        |
        v
Pronunciation / Speech QC + Human Listening Gate
        |
        +--> approved dialogue stems
        |
        v
Final Mixer <--- approved SfxMason stems
        ^       <--- approved BgmMason instrumental stems
        |
        +--> dialogue-aware ducking / gain / fades
        |
        v
Master QC -> export -> manifest -> downstream handoff
```

## Original module boundaries

| Module | Responsibility | Initial design |
|---|---|---|
| `request_guard` | Validate approval, Hindi-only mode, timeline, voice slot, and required fields. | Pure Python contracts. |
| `text_integrity` | Preserve exact supplied dialogue. | Immutable source snapshot, exact comparison, stable hash. |
| `hindi_frontend` | Validate Devanagari and preserve nukta/orthographic distinctions. | Non-destructive Unicode handling and explicit token boundaries. |
| `pronunciation_suite` | Store mandatory sound/word cases and review evidence. | Versioned project-owned test corpus. |
| `pronunciation_map` | Apply user-approved pronunciation hints and proper-name overrides. | Explicit dictionary; unknown tokens remain unchanged and flagged. |
| `voice_registry` | Enforce the six fixed, role-restricted slots. | Versioned JSON profiles and stable IDs. |
| `delivery_planner` | Plan per-line expression, pitch, speed, pauses, and optional local changes. | Transparent declarative intent; no fake backend capabilities. |
| `speech_engine_contract` | Isolate speech generation behind a replaceable boundary. | Internal protocol and capability report only until a path is approved. |
| `audio_evidence` | Record measured duration, sample properties, and alignment confidence. | Measurements from actual generated audio only. |
| `speech_qc` | Check integrity, clipping, silence, duration, pronunciation review, and human approval. | Deterministic checks plus explicit review state. |
| `mixer` | Combine approved dialogue, SFX, and BGM; apply gain, fades, and dialogue-aware ducking. | Implemented bounded-memory PCM16 WAV block renderer; source hash checks, timeline placement, stereo export, technical QC, and explicit listening approval gate. FLAC and implicit resampling remain disabled. |
| `master_qc` | Validate final master and required stems. | Technical checks plus listening approval. |
| `manifest_export` | Record text/asset hashes, voice, settings, timing, QC, and provenance. | Versioned JSON and documented audio format. |

## Implemented DSP mixer boundary

The current `phase-1-foundation` branch includes an original standard-library PCM16 WAV renderer in `src/speechmason_ts/mixer.py`. It reads source WAVs in bounded blocks, verifies each source SHA-256, places tracks on the authoritative timeline, applies per-track gain and fades, performs dialogue-aware BGM ducking, and writes a stereo WAV master. It reports measured peak level, pre-limiter clipping count, silence-frame count, output hash, and technical-QC status.

The renderer intentionally does not silently resample mismatched inputs or write a WAV file with a FLAC extension. Current source and master sample rates must match, and FLAC output is rejected until an explicitly approved encoder is implemented. The render remains `pending`; only a technically passing QC report plus a non-empty human listening-review note can create an approved master artifact. A green CI run verifies code behaviour, not listening quality.

## Strictly local CPU architecture

The complete SpeechMason architecture must operate locally on CPU. This applies to the speech engine and every supporting runtime component, processing stage, dependency, QC step, mixer, and asset-acquisition mechanism—not just to the final speech-generation call. Do not require cloud services, hosted APIs, remote inference, GPU acceleration, or a continuously available external runtime. External sources may be used only for approved asset acquisition where applicable; the actual processing and execution must remain local. Any proposed dependency or design that violates this rule is out of scope unless the user explicitly changes the requirement.

## Speech-engine boundary and asset acquisition

Natural, intelligible Hindi speech with the required pronunciation and expressive range is a real engineering requirement, not something a procedural tone/formant demo can satisfy. The speech engine remains a replaceable boundary while original approaches are researched and measured. Candidate backends are not integrated by this architecture document.

SpeechMason must own its voice-asset acquisition path: generate voice assets through an independently implemented and approved AI generation route that runs locally on CPU and/or acquire assets from approved external sources where applicable. Downloading an approved asset does not permit cloud-based processing or remote inference. Each route needs explicit rights, provenance, reproducibility, and cleanup rules. Do not put audio assets or model weights in StorageMason-TS. Use temporary bounded caching and clean temporary files after packaging or failure.

Do not select a speech backend or promise quality until the user has reviewed material tradeoffs and the route has demonstrated real Hindi output on the mandatory test suite.

## Contracts and handoff

Each dialogue line carries request ID, scene/line ID, exact source text, Hindi language tag, fixed voice-slot ID, delivery intent, authoritative timeline reference, and approval evidence.

A generated speech result records actual output metadata, measured duration, engine/build identifier, configuration hash, source-text hash, pronunciation-suite result, QC state, and human review state. Unknown timing stays unknown; word alignment is never fabricated.

The final package includes approved dialogue stems, approved SFX/BGM inputs, mix/master, timing evidence, ducking/mix settings, asset provenance, warnings, and QC manifest. SFX and BGM remain instrumental/effect stems; dialogue ownership stays with SpeechMason.

## Build order

1. Lock and test request, immutable-text, six-slot voice, Hindi/Devanagari, and timeline contracts.
2. Implement the pronunciation suite and non-destructive Hindi frontend.
3. Implement delivery-intent contracts and capability validation.
4. Research original speech-generation routes that satisfy the strict local CPU-only architecture; present material tradeoffs before choosing one.
5. Implement only the approved local CPU generation path and validate real output within CPU/resource constraints.
6. Add measured alignment, speech QC, and human listening review.
7. Complete and verify the bounded-memory WAV mixer, timeline placement, fades, dialogue-aware ducking, technical QC, and explicit human-listening approval gate. Extend format handling, manifests, and downstream handoff only through separately verified implementation.

## Acceptance gates

- Exactly six role-restricted voice slots are represented.
- Phase 1 rejects unsupported languages and preserves canonical Devanagari input.
- Supplied dialogue remains immutable.
- Every voice passes the mandatory pronunciation suite and listening review.
- Delivery controls are capability-checked; unsupported controls are reported honestly.
- Horror delivery supports dynamic speed, pitch, whisper, urgency, and silence; elongation remains optional.
- Only actual measured audio and alignment evidence are reported.
- The complete runtime architecture executes locally on CPU, with no cloud/hosted processing, remote inference or GPU requirement.
- No candidate implementation, package, model, API, voice, or asset is integrated.
- Audio assets/model weights are not stored in StorageMason-TS.
- Production approval requires human listening, not merely passing CI.
