# VoiceMason-TS

## Purpose

VoiceMason-TS is the modular voice-production engine in the TasavvurSmith automation ecosystem. It turns Director-approved dialogue and audio instructions into validated, synchronized speech and audio assets. It is not merely a thin wrapper around one text-to-speech (TTS) provider.

The architecture is provider-independent: model providers and processing backends sit behind replaceable adapters, while the orchestration, voice-profile, validation, timing, quality-control, and export contracts remain stable.

## System ownership and integration

- **HyperAutomation-TS** owns the Director, story/scene orchestration, immutable dialogue source, audio-mode decisions, and cross-engine timeline coordination.
- **VoiceMason-TS** owns voice production: speaker profiles, voice direction, language/pronunciation preparation, TTS routing, speech generation, alignment, audio enhancement, mixing, quality control, and export.
- **VideoMason-TS** consumes approved dialogue audio and timing metadata for animation and video synchronization.
- **PhotoMason-TS** has no direct runtime dependency on VoiceMason-TS.

The Director remains the authority for story and scene decisions. VoiceMason must not create a second Director or independently rewrite story content.

## High-level architecture

```text
HyperAutomation-TS Director
  └── Scene + immutable dialogue + speaker + emotion + timeline + audio mode
        │
        ▼
VoiceMason-TS Orchestrator
  ├── Voice Intake & Validation
  ├── Voice Profiles / Identity Registry
  ├── Voice Director
  ├── Language Frontend & Pronunciation
  ├── TTS Model Router
  │     └── Provider / Model Adapters
  ├── Speech Generation
  ├── Audio Intelligence
  │     ├── Word / Segment Alignment
  │     ├── ASR and Pronunciation QC
  │     ├── Speaker / Voice Consistency QC
  │     └── Audio Enhancement
  ├── Audio Mixer
  └── Export + Audio Manifest + QC Report
        │
        ▼
HyperAutomation-TS Director
  └── VideoMason-TS synchronization and final video assembly
```

## Core modules

| Module | Responsibility |
|---|---|
| `voice-intake` | Validate Director instructions, dialogue, speakers, language, audio mode, and timeline metadata. |
| `voice-profiles` | Store stable speaker identity, voice references, language capability, and profile settings. |
| `voice-director` | Convert approved emotion and delivery intent into model-neutral expression/prosody controls. |
| `language-frontend` | Handle Hindi, Urdu, and English text preparation, normalization, pronunciation lexicons, and language-specific grapheme-to-phoneme support. |
| `tts-router` | Select a compatible model based on language, voice identity, expression controls, runtime, and quality requirements. |
| `tts-adapters` | Provide replaceable, provider-specific interfaces for speech generation. |
| `voice-consistency` | Check that a speaker's identity remains stable across lines and scenes. |
| `audio-alignment` | Produce segment- and word-level timing metadata for synchronization. |
| `audio-enhancement` | Apply optional denoising and speech cleanup without damaging voice identity or pronunciation. |
| `audio-mixer` | Combine dialogue, approved narration, SFX, and optional BGM according to the Director's audio plan. |
| `audio-qc` | Validate pronunciation, content fidelity, clipping, silence, loudness, timing, and output integrity. |
| `audio-export` | Export production audio, timing metadata, voice metadata, and a machine-readable manifest. |

## Language and speech-generation strategy

The supported production languages are **Hindi, Urdu, and English**. A model is eligible for routing only after its actual language coverage, voice quality, expression controls, runtime requirements, and license have been checked.

Initial research candidates (not yet approved or integrated dependencies):

| Capability | Candidate direction | Validation notes |
|---|---|---|
| Hindi TTS | Indic-Speak; IndicF5 as a comparison candidate | Verify current model support, pronunciation quality, inference requirements, and model/weight license. |
| Urdu TTS | VoxCPM2-Indic evaluation | Urdu quality and script/pronunciation behavior must be tested directly; do not infer support from the model name. |
| English TTS | CosyVoice; Maya evaluation | Verify voice quality, expression controls, runtime, and license. |
| Voice identity / cloning | OpenVoice; GPT-SoVITS evaluation | Treat as optional identity adapters; test each target language and consent/safety requirements. |
| Pronunciation frontend | eSpeak NG plus language-specific Indic G2P/lexicons | Validate Urdu/Hindi phoneme mapping and difficult proper nouns with native-script test sets. |
| Word alignment | WhisperX; Montreal Forced Aligner evaluation | Compare word timing accuracy and language/model compatibility. |
| Speaker verification | SpeechBrain evaluation | Use as a QC signal, not as the sole authority for identity acceptance. |
| Noise reduction | DeepFilterNet evaluation | Enhancement must not alter phonemes, timbre, or intended expression. |
| Audio processing | Pedalboard; FFmpeg | Use for deterministic processing, mixing, conversion, and export. |

No candidate in this table should be treated as an integrated dependency until repository/model maintenance, code and model-weight licenses, supported languages, hardware/runtime, and output quality have been reviewed. The user's Gemini TTS Fola sample remains a quality benchmark; it is not automatically a required dependency.

## Voice and dialogue rules

1. **Dialogue is immutable.** User- or Director-supplied dialogue must be spoken exactly as supplied. Do not rewrite, paraphrase, translate, add, remove, or invent dialogue.
2. Preserve the supplied script's punctuation and line breaks as delivery cues. Pauses and emphasis may be controlled through the approved text formatting and model-neutral expression metadata; do not silently alter wording.
3. Keep each character's voice identity consistent across scenes. Emotion, intensity, pace, and delivery may vary per line without changing the underlying identity.
4. Voice prompts and expression controls guide delivery; they do not authorize changing the dialogue.
5. TTS output must be checked against the source text through ASR/pronunciation QC and human-review escalation where confidence is insufficient.

## Audio modes and production behavior

### Story Audio

- Generate only the dialogue and narration explicitly approved by the creator/Director.
- Narration is optional and requires creator listening approval.
- Produce SFX according to the approved scene/audio plan.
- BGM is optional and may be creator-supplied or appropriately licensed.
- Mix and export all approved layers with timing metadata.

### Visual Only

- No narration.
- No character dialogue.
- Zero SFX.
- Optional BGM only, when explicitly enabled.

The audio mode is an authoritative Director instruction and must be enforced at intake, generation, mixing, and final QC.

## End-to-end production pipeline

1. Validate the Director request, audio mode, language, speakers, timeline, and immutable dialogue.
2. Resolve each speaker's stable voice profile and permitted reference assets.
3. Prepare language-specific text and pronunciation without changing the source dialogue.
4. Resolve voice direction and per-line expression controls.
5. Route each line to a compatible TTS adapter.
6. Generate speech and retain model/version/configuration metadata.
7. Align speech to segments and words; run ASR and pronunciation checks.
8. Run speaker-consistency, audio-integrity, and content-fidelity QC.
9. Apply optional enhancement, then mix only the layers allowed by the audio mode.
10. Export audio files, timing data, voice metadata, and QC results.
11. Return the package to HyperAutomation-TS for Director review and VideoMason synchronization.

## Output contract

A completed production package should contain:

- Dialogue/narration audio stems as applicable (lossless master preferred).
- Final mixed audio when mixing is requested.
- Segment- and word-level timing metadata with speaker IDs.
- Stable voice-profile references and generation metadata.
- Audio-mode and layer manifest (dialogue, narration, SFX, BGM).
- QC report with passed checks, warnings, and unresolved review items.
- Reproducibility metadata: adapter/model versions, processing settings, and asset hashes.

The exact machine-readable schema will be versioned with the implementation; this README describes the intended contract, not a claim that the API is already implemented.

## Acceptance criteria

VoiceMason-TS is not considered production-ready merely because a TTS model returns audio. A production path must demonstrate:

- Correct Hindi, Urdu, and English routing with language-specific pronunciation tests.
- Exact dialogue fidelity, with no unapproved additions or omissions.
- Stable character voice identity across multiple lines and scenes.
- Meaningful delivery variation from emotion/expression instructions without changing words.
- Reliable word/segment timing for downstream animation synchronization.
- Correct enforcement of Story Audio and Visual Only rules.
- Audio QC, reproducible export, and a complete manifest.
- Successful handoff to HyperAutomation-TS and synchronization with VideoMason-TS.

## Current status

**Architecture plan only.** The modules, contracts, and model choices above describe the intended design and research direction. They do not claim that these modules, model adapters, or production workflows have been implemented, integrated, or validated.
