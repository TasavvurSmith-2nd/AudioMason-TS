# AudioMason-TS

## Five governing rules

1. **Original architecture from candidate research:** Study the methods, workflows and tools of every listed reference candidate, then design and implement our own independently written architecture and methods inspired by useful general ideas.
2. **No candidate integration:** Candidates are research references only. Do not integrate, depend on, fork, vendor, copy or ship candidate code, models, weights, packages or runtime adapters. No candidate is an implementation dependency.
3. **Phone and GitHub compatibility:** Keep code and architecture practical for the user's Android-phone workflow and GitHub-based development: lightweight, CPU-first where feasible, minimal setup, reproducible tests and GitHub Actions compatibility. Do not assume desktop GPU access.
4. **Consult on complications:** If a blocker, material trade-off, unclear requirement, licensing/copyright concern or architecture decision arises, pause the affected decision and ask the user. Do not silently expand scope or make a risky assumption.
5. **Verifiable progress reporting:** Report per-repository and overall progress percentages with milestone notes. Percentages must represent completed, verifiable work, identify blockers and pending decisions, and must not be presented as time estimates. Give realistic remaining-time ranges only when evidence supports them.

These rules govern planning, code, tests, dependencies, documentation and future integrations. Candidate lists are preserved as **REFERENCE ONLY**; their presence does not authorize integration.

**Architecture document:** [ARCHITECTURE.md](./ARCHITECTURE.md) is the current original, CPU-first design. It supersedes any older wording below that might imply candidate adapters, model routers, candidate benchmarking for adoption, or direct provider integration. Candidate tables remain preserved as research references only.


## Purpose

AudioMason-TS is the modular voice-production engine in the TasavvurSmith automation ecosystem. It turns Director-approved dialogue and audio instructions into validated, synchronized speech and audio assets. It is not merely a thin wrapper around one text-to-speech (TTS) provider.

The architecture is project-owned and provider-independent: internal contracts and processing methods are designed and implemented here; external candidate implementations are not dependencies.

## System ownership and integration

- **HyperAutomation-TS** owns the Director, story/scene orchestration, immutable dialogue source, audio-mode decisions, and cross-engine timeline coordination.
- **AudioMason-TS** owns voice production and final audio assembly: speaker profiles, voice direction, language/pronunciation preparation, TTS routing, speech generation, alignment, audio enhancement, mixing, quality control, and export.
- **SfxMason-TS** owns sound effects, Foley, ambience, procedural/Original procedural SFX synthesis, licensed sound sourcing, spatial treatment, and SFX-specific QC; it returns approved SFX stems and timing/provenance metadata to AudioMason-TS.
- **BgmMason-TS** owns background-music generation/sourcing, composition, scene mood, transitions, loops, and music-specific QC; it returns approved music stems and timing metadata to AudioMason-TS.
- **VideoMason-TS** consumes approved dialogue audio and timing metadata for animation and video synchronization.
- **PhotoMason-TS** has no direct runtime dependency on AudioMason-TS.

The Director remains the authority for story and scene decisions. VoiceMason must not create a second Director or independently rewrite story content.

## High-level architecture

```text
HyperAutomation-TS Director
  └── Scene + immutable dialogue + speaker + emotion + timeline + audio mode
        │
        ▼
AudioMason-TS Orchestrator
  ├── Voice Intake & Validation
  ├── Voice Profiles / Identity Registry
  ├── Voice Director
  ├── Language Frontend & Pronunciation
  ├── Original Speech Engine Boundary
  │     └── Original internal speech engine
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
| `speech-engine-boundary` | Expose the project-owned speech engine contract and capability reporting; no candidate model routing. |
| `speech-engine` | Implement original speech-generation methods without candidate runtime dependencies. |
| `voice-consistency` | Check that a speaker's identity remains stable across lines and scenes. |
| `audio-alignment` | Produce segment- and word-level timing metadata for synchronization. |
| `audio-enhancement` | Apply optional denoising and speech cleanup without damaging voice identity or pronunciation. |
| `audio-mixer` | Combine dialogue, approved narration, SfxMason-TS SFX stems, and BgmMason-TS music stems according to the Director's audio plan; own final gain staging, ducking, fades, bus routing, and master export. |
| `audio-qc` | Validate pronunciation, content fidelity, clipping, silence, loudness, timing, and output integrity. |
| `audio-export` | Export production audio, timing metadata, voice metadata, and a machine-readable manifest. |

## Language and speech-generation strategy

The initial voice roster contains **12 character-voice identities**: two male and two female voices for each supported production language. This is the starting roster, not a permanent limit; additional voices may be added in future roster revisions.

### Initial 12-voice reference roster

These are research candidates, not yet approved or integrated production voices. The age of a character is **not locked into the roster**: age/voice-type shaping belongs in the Voice Edit controls where the selected provider supports it. Per-line expression controls independently shape emotion, delivery, pace, and intensity while preserving the character's base voice identity.

| Language | Gender | Candidate voice identities | Candidate engine / source |
|---|---|---|---|
| Urdu | Male | Nawa Male; Zaid | [Nawa-TTS](https://huggingface.co/mahwizzzz/Nawa-TTS); [Indic-Speak](https://huggingface.co/bodhan-ai/indic-speak) |
| Urdu | Female | Nawa Female; Saba | [Nawa-TTS](https://huggingface.co/mahwizzzz/Nawa-TTS); [Indic-Speak](https://huggingface.co/bodhan-ai/indic-speak) |
| Hindi | Male | Ritvik; Shaunak | [Maya 2 Native](https://github.com/MayaResearch/maya2-native) |
| Hindi | Female | Ishwari; Vrinda | [Maya 2 Native](https://github.com/MayaResearch/maya2-native) |
| English | Male | Abhay; Sreekar | [Maya 2 Native](https://github.com/MayaResearch/maya2-native) |
| English | Female | Nivedita; Tanushree | [Maya 2 Native](https://github.com/MayaResearch/maya2-native) |

**Urdu candidate notes:** Nawa-TTS provides one Urdu male and one Urdu female voice. Indic-Speak lists Zaid (male) and Saba (female) for Urdu. These provide four initial identity candidates across two model families; their naturalness, accent, pronunciation, expression range, and consistency still require listening evaluation. A further Urdu comparison candidate is [tiny-voca-urdu](https://huggingface.co/oddadmix/tiny-voca-urdu), which currently documents one male and one female voice.

**Hindi and English candidate notes:** Maya 2 Native documents named voices and language-specific training coverage. The selected Hindi and English identities above have Hindi and/or English training coverage; language coverage and quality must be checked per voice rather than assumed equal.

### Supporting model and processing candidates

| Capability | Candidate direction | Validation notes |
|---|---|---|
| Urdu TTS comparison | Nawa-TTS; Indic-Speak; tiny-voca-urdu; VoxCPM2-Indic evaluation | Compare native-script pronunciation, naturalness, accent, runtime, voice identity separation, and expression control. |
| Hindi / English TTS | Maya 2 Native | Verify voice quality per selected identity, expression controls, runtime, hardware requirements, and license. |
| Voice identity / cloning | OpenVoice; GPT-SoVITS evaluation | Optional identity adapters only; test each target language and consent/safety requirements. |
| Pronunciation frontend | eSpeak NG plus language-specific Indic G2P/lexicons | Validate Urdu/Hindi phoneme mapping and difficult proper nouns with native-script test sets. |
| Word alignment | WhisperX; Montreal Forced Aligner evaluation | Compare word timing accuracy and language/model compatibility. |
| Speaker verification | SpeechBrain evaluation | Use as a QC signal, not as the sole authority for identity acceptance. |
| Noise reduction | DeepFilterNet evaluation | Enhancement must not alter phonemes, timbre, or intended expression. |
| Audio processing | Pedalboard; FFmpeg | Use for deterministic processing, mixing, conversion, and export. |

All candidates in these tables are reference-only and are never eligible for direct integration. Study general techniques only; implement original code independently. The user's Gemini TTS Fola sample remains a quality benchmark; it is not automatically a required dependency.

### Voice Edit and expression controls

- Keep the 12 base voice identities stable and addressable by profile ID.
- Do not hard-code a character's age into the initial roster. Expose age/voice-type shaping as an editable control, analogous to a provider's voice-type setting, when supported.
- Expose expression controls separately for per-line emotion and delivery (for example: calm, excited, sad, angry, whispering, authoritative), with project-owned values interpreted by the original speech engine.
- Provider-specific controls may differ. If a provider cannot support a requested control, the adapter must report that limitation rather than silently pretending it was applied.
- Voice editing must not change, rewrite, or add to immutable dialogue.

## Vocalizations and non-speech expressions

Character performance must support natural vocal reactions in addition to ordinary scripted speech. This capability extends the existing 12 voice identities; it does **not** require a separate roster or extra character slots.

### Event categories

| Category | Examples | Routing type |
|---|---|---|
| Laughter | laugh, giggle, chuckle, snicker, belly laugh | Non-speech vocalization |
| Breathing / reaction | sigh, gasp, inhale, exhale, shaky breath | Non-speech vocalization |
| Pain / effort | groan, grunt, strain | Non-speech vocalization |
| Crying | sob, sniffle, weeping | Non-speech vocalization |
| Other bodily sounds | cough, throat-clear, yawn | Non-speech vocalization |
| Spoken interjections | “Huh?!”, “Hmm…”, “Oh!”, “Ah!” | Spoken text / TTS |

Spoken interjections are words or linguistic utterances and must remain on the speech path. Laughs, sighs, gasps, groans, and similar sounds are non-speech events and must use the vocalization path. Do not silently convert one type into the other.

### Vocalization router and generation strategy

Use a hybrid, provider-neutral router for each event:

1. **Native TTS event support (preferred):** If the selected voice/model supports a documented non-speech marker or event control, generate the vocalization through that same voice profile. This is the preferred path because it offers the best chance of preserving character identity.
2. **Dedicated vocalization generation (fallback):** If native support is unavailable, route the event to a compatible vocalization model or approved voice-matched asset. Treat generated or sourced sounds as separate audio events, not as ordinary dialogue.
3. **Voice matching and QC:** Compare the result with the character's approved voice reference and surrounding dialogue. Check timbre, perceived speaker identity, language/accent where relevant, loudness, duration, clipping, and transition quality. If identity confidence is inadequate, flag the event for review rather than presenting it as a confirmed match.
4. **Timeline and mixing:** Return each event with speaker ID, event type, scene/line reference, start/end timing, generation source, and QC status. Mix it only when permitted by the active audio mode and Director plan.

### Model research candidates

The following are **research candidates only**, not approved or integrated dependencies:

| Candidate | Reported capability | Important limitation / evaluation |
|---|---|---|
| [Mira Piper](https://huggingface.co/BTimber/piper-en_US-mira) | English voice with non-verbal markers such as laugh, sigh, gasp, groan, and throat-clear | English-specific candidate; validate marker behavior, voice quality, licensing, and integration. |
| [Dia TTS](https://github.com/jasonsturges/tts-experiments) | Experiment notes describe inline tags for events such as laughs, sighs, whispers, gasps, coughs, and pauses | English-focused research path; verify the underlying model, reproducibility, and license for research only. |
| [Goldfinch](https://huggingface.co/flockspeech/goldfinch) | Reports tags for laugh, giggle, chuckle, breath, sigh, throat and other vocal events | Small English model with a limited voice offering; not a multilingual roster solution. |
| [Chatterbox-Turbo](https://github.com/resemble-ai/chatterbox) | Reported support for selected paralinguistic markers, including laugh and cough | Verify exact marker set, language coverage, identity stability, runtime, and license against the chosen release. |
| [Bark](https://github.com/suno-ai/bark) | Can produce a range of expressive and non-speech audio | Output may be less script-deterministic; test voice consistency and language coverage for research only; direct integration is prohibited. |

English-only or single-voice candidates must not be treated as solutions for Urdu and Hindi. Every candidate requires separate listening tests in the target language, with the target voice identity, before adoption. The router must report unsupported event/language combinations honestly and must not imply that a fallback sound is the same character's voice unless QC supports that conclusion.

### Event contract and dialogue protection

- Represent a vocalization as a typed event, not as invented dialogue. Keep spoken interjections in the immutable text field.
- A vocalization event should carry: `event_id`, `speaker_id`, `event_type`, `scene_id`, optional `line_id`, timing/placement, intensity or delivery hints, language/context where relevant, selected route, source/model version, and QC result.
- Allow expression shaping such as subtle, restrained, nervous, breathless, loud, or prolonged only where the selected generator supports it.
- Do not infer or insert vocalizations into user-supplied dialogue automatically. The Director or creator must explicitly authorize the event.
- Preserve the existing 12 base voice identities. Voice Edit and per-event expression controls may shape delivery, but must not silently replace a character's identity.
- In **Visual Only** mode, vocalizations are disabled along with dialogue, narration, and SFX; optional BGM remains the only permitted audio layer. In **Story Audio** mode, vocalizations require an approved event in the Director's audio plan.

## Voice and dialogue rules

1. **Dialogue is immutable.** User- or Director-supplied dialogue must be spoken exactly as supplied. Do not rewrite, paraphrase, translate, add, remove, or invent dialogue.
2. Preserve the supplied script's punctuation and line breaks as delivery cues. Pauses and emphasis may be controlled through the approved text formatting and model-neutral expression metadata; do not silently alter wording.
3. Keep age/voice-type shaping in editable Voice Edit controls rather than fixing character ages in the 12-voice roster. Apply expression controls per line without changing the base speaker identity.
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
5. Route each line through the project-owned speech-engine boundary.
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

AudioMason-TS is not considered production-ready merely because a TTS model returns audio. A production path must demonstrate:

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


## Specialist audio-engine handoffs

AudioMason-TS is the final audio assembly and mixing authority, not the owner of every audio-generation domain.

- **SfxMason-TS → AudioMason-TS:** approved SFX stems, scene/event IDs, start/end timing, spatial metadata, source/model provenance, license/attribution records, and SFX QC report.
- **BgmMason-TS → AudioMason-TS:** approved music stems, scene/mood markers, transition and loop metadata, source/model provenance, license/attribution records, and music QC report.
- **HyperAutomation-TS Director → all audio engines:** authoritative audio mode, approved event/music instructions, immutable dialogue, scene timeline, and final approval state.
- **AudioMason-TS → HyperAutomation-TS:** final mixed master, optional separated stems, synchronized timing manifest, and master QC report.

AudioMason must not independently invent SFX or BGM events. It mixes only the stems and events authorized by the Director. In Visual Only mode, the existing policy remains authoritative: no dialogue, narration, vocalizations, or SFX; optional BGM only when explicitly enabled. In Story Audio mode, SFX and BGM are included only when approved by the Director.
