# AudioMason-TS

> **Phase 1 authority (2027-01-01):** The active scope is Hindi-only, Devanagari-first AI voice generation with a fixed six-role voice roster (two male character voices, two female character voices, and one fixed male plus one fixed female narrator voice), plus validated audio mixing, SFX/BGM handoff, and technical QC. TTS means speech/voice only; SFX and instrumental BGM belong to their own engines. The branch currently contains 11 TTS adapter paths (9 native-voice candidate adapters/releases and 2 reference-cloning paths), but model inference and listening/pronunciation acceptance are still pending. Voice-specific expression controls are fail-closed unless a backend demonstrates support. Historical multi-language/12-voice research below is reference material, not active Phase 1 scope. Older architecture tables describe future design directions unless explicitly listed in the current implementation section; they are not claims of completed modules. No model is production-approved solely because CI passes.


## Purpose

AudioMason-TS is the modular voice-production engine in the TasavvurSmith automation ecosystem. It turns Director-approved dialogue and audio instructions into validated, synchronized speech and audio assets. It is not merely a thin wrapper around one text-to-speech (TTS) provider.

The architecture is provider-independent: model providers and processing backends sit behind replaceable adapters, while the orchestration, voice-profile, validation, timing, quality-control, and export contracts remain stable.

## System ownership and integration

- **HyperAutomation-TS** owns the Director, story/scene orchestration, immutable dialogue source, audio-mode decisions, and cross-engine timeline coordination.
- **AudioMason-TS** owns Phase 1 voice request contracts, Hindi TTS candidate adapters, validated PCM WAV mixing, SFX/BGM handoff, and technical WAV QC. Word alignment, ASR, audio enhancement, speaker verification, and advanced voice editing remain future capabilities.
- **SfxMason-TS** owns sound effects, Foley, ambience, procedural/AI SFX generation, licensed sound sourcing, spatial treatment, and SFX-specific QC; it returns approved SFX stems and timing/provenance metadata to AudioMason-TS.
- **BgmMason-TS** owns background-music generation/sourcing, composition, scene mood, transitions, loops, and music-specific QC; it returns approved music stems and timing metadata to AudioMason-TS.
- **VideoMason-TS** consumes approved dialogue audio and timing metadata for animation and video synchronization.
- **PhotoMason-TS** has no direct runtime dependency on AudioMason-TS.

The Director remains the authority for story and scene decisions. AudioMason must not create a second Director or independently rewrite story content.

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
| `language-frontend` | Phase 1: Hindi Devanagari text validation and pronunciation challenge coverage. Multilingual normalization and grapheme-to-phoneme support are deferred. |
| `tts-router` | Select a compatible model based on language, voice identity, expression controls, runtime, and quality requirements. |
| `tts-adapters` | Provide replaceable, provider-specific interfaces for speech generation. |
| `voice-consistency` | Check that a speaker's identity remains stable across lines and scenes. |
| `audio-alignment` | Produce segment- and word-level timing metadata for synchronization. |
| `audio-enhancement` | Apply optional denoising and speech cleanup without damaging voice identity or pronunciation. |
| `audio-mixer` | Combine dialogue, approved narration, SfxMason-TS SFX stems, and BgmMason-TS music stems according to the Director's audio plan; own final gain staging, ducking, fades, bus routing, and master export. |
| `audio-qc` | Validate pronunciation, content fidelity, clipping, silence, loudness, timing, and output integrity. |
| `audio-export` | Export production audio, timing metadata, voice metadata, and a machine-readable manifest. |

## Language and speech-generation strategy

The initial voice roster contains **12 character-voice identities**: two male and two female voices for each supported production language. This is the starting roster, not a permanent limit; additional voices may be added in future roster revisions.

### Initial 12-voice candidate roster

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

No candidate in these tables should be treated as an integrated dependency until repository/model maintenance, code and model-weight licenses, supported languages, hardware/runtime, and output quality have been reviewed. The user's Gemini TTS Fola sample remains a quality benchmark; it is not automatically a required dependency.

### Voice Edit and expression controls

- Keep the 12 base voice identities stable and addressable by profile ID.
- Do not hard-code a character's age into the initial roster. Expose age/voice-type shaping as an editable control, analogous to a provider's voice-type setting, when supported.
- Expose expression controls separately for per-line emotion and delivery (for example: calm, excited, sad, angry, whispering, authoritative), with provider-neutral values mapped by each TTS adapter.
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
| [Dia TTS](https://github.com/jasonsturges/tts-experiments) | Experiment notes describe inline tags for events such as laughs, sighs, whispers, gasps, coughs, and pauses | English-focused research path; verify the underlying model, reproducibility, and license before adoption. |
| [Goldfinch](https://huggingface.co/flockspeech/goldfinch) | Reports tags for laugh, giggle, chuckle, breath, sigh, throat and other vocal events | Small English model with a limited voice offering; not a multilingual roster solution. |
| [Chatterbox-Turbo](https://github.com/resemble-ai/chatterbox) | Reported support for selected paralinguistic markers, including laugh and cough | Verify exact marker set, language coverage, identity stability, runtime, and license against the chosen release. |
| [Bark](https://github.com/suno-ai/bark) | Can produce a range of expressive and non-speech audio | Output may be less script-deterministic; test voice consistency and language coverage before considering it for production. |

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


## Phase 1 locked scope (2027-01-01)

This section supersedes the earlier multi-language and 12-voice research roster above.

### Language and input
- Hindi only in Phase 1; canonical script is Devanagari.
- Pronunciation accuracy is a release requirement, not a best-effort enhancement.
- Mandatory sound tests include द, ध, ढ, स, श, ज्ञ, क्ष, अं, क़, ख़, ग़, फ़ and ज़, plus words such as ज़िंदगी, क़रीब, फ़रिश्ता, छत, खिड़की, पढ़ाई and पिता जी.
- Every selected voice must pass the same pronunciation suite. A provider's Hindi label alone is not evidence of correct pronunciation.

### Fixed six-voice roster
- Character voices: two male and two female.
- Dedicated narrator voices: one male and one female. Narration always uses one of these two profiles; character profiles are not narrator fallbacks.
- Voice identities remain stable; delivery controls do not replace the underlying identity.

### Model-neutral expression controls
- Delivery/emotion: confidence, whisper and stammer.
- Vocal texture: heavy/authoritative and suppressed/muffled delivery.
- Prosody: independently configurable pitch and speed; fast delivery is valid for urgency and horror.
- Timing: short, long, suspense and dramatic pauses; silence is an intentional option.
- Elongation is optional and span-specific, never a mandatory horror effect.
- Non-speech events: cough and whistle are typed events, not text substitutions.
- Unsupported controls must be reported by an adapter; never pretend an effect was applied.

### Ownership and current implementation boundary
- AudioMason owns Hindi speech generation, voice identity, pronunciation checks and final mixing/master export.
- SfxMason owns SFX generation; BgmMason owns instrumental BGM generation.
- The first code foundation defines the roster, speech/expression contracts and adapter boundary. No TTS provider is selected or claimed integrated yet.


## Executable prototype status

The Phase 1 branch now includes a PCM WAV timeline mixer with clip offsets, gain, fades, voice-priority BGM ducking and peak limiting. It currently accepts prepared WAV clips; the Hindi TTS backend remains unselected. The six-voice roster and expression fields are control contracts, not proof that a TTS model can realize every effect. Provider selection requires native-speaker pronunciation and expressive-quality evaluation.


## Hindi TTS backend evaluation shortlist (not yet integrated)

The following are research candidates only. No model is approved until the same Devanagari pronunciation suite and six-voice role tests pass.

1. **Indic Tiny TTS Hindi** — 22.5M parameters, Devanagari, male/female voices, 24 kHz, CPU/ONNX option. Its published evaluation reports strong intelligibility, but the two built-in voices do not by themselves satisfy the fixed six-identity roster. Evaluate whether stable additional character identities can be obtained without harming pronunciation. License: CC-BY-4.0. https://huggingface.co/sulabhkatiyar/indic-tiny-tts-hindi
2. **Laghu TTS 7M Hindi** — very small Devanagari model with streaming and voice cloning; useful low-resource candidate. Its own evaluation reports weaker intelligibility than Indic Tiny/Piper on the listed test set, so it must pass our pronunciation tests before consideration. License: CC-BY-4.0. https://huggingface.co/Abhay2310/laghu-tts-7m-hindi
3. **Maya 2 Native** — 20 built-in voices, Hindi and other Indian languages, streaming and voice cloning; roster breadth makes it interesting. The reference engine documents Linux + CUDA 12.8 and a 9.2 GB loading peak (12 GB+ GPU recommended), so it is not assumed compatible with CPU-only CI or low-resource devices. License review must include upstream component notices. https://huggingface.co/maya-research/maya2-native

Evaluation order: pronunciation accuracy first (including nukta letters and the exact user-specified word set), then voice distinctness/consistency, then controllability for whisper, cough, whistle, stammer, pitch, speed, pauses and optional elongation. Never claim a control is supported unless the adapter can demonstrate it.


## Phase 1 implementation clarification

The earlier broad-language/12-voice sections are superseded by the locked Phase 1 Hindi-only, Devanagari, fixed six-voice scope below. The current branch contains the six-role speech request contracts, PCM WAV timeline mixer, and technical WAV QC inspection (sample rate, duration, peak/RMS, clipping and silence). It does not yet contain a TTS adapter or prove that any provider can realize all expression controls. The fixed roster and pronunciation challenge set are contracts; actual pronunciation acceptance still requires rendered samples and native-speaker review.


## Additional Hindi TTS candidates — research update (2027-01-01)

Two small candidates have been added for evaluation; neither is selected or integrated:

- **Tiny Voca Indic 30M** — 29.5M parameters, 14 Indian languages including Hindi, CPU-oriented C++ engine and eight speaking styles; model card describes one female voice per language. It is a useful style-control/low-resource comparison, but one voice does not satisfy the six-identity roster. Check the exact code, model and training-data notices before commercial use. https://huggingface.co/RL10x/tiny-voca-indic-30m
- **Mithi Tiny** — 13.2M parameters, under 10 MB weights, Hindi and ten other languages, two built-in voices, 24 kHz mono, Apache-2.0 according to its model card. It is an attractive low-resource and permissively licensed baseline, but two voices alone do not meet the fixed six-voice requirement. https://huggingface.co/Oomni/mithi-tiny

Candidate evaluation remains gated on the complete Devanagari/nukta pronunciation suite, voice identity stability, narrator separation and demonstrable expression controls. Small model size or a speaking-style label is not evidence that all required effects (whisper, cough, whistle, stammer, pitch, speed, pauses and optional elongation) work.


## Specialist handoff adapter status

AudioMason now has a version-1 manifest adapter for SfxMason-TS and BgmMason-TS. It reads their scene-level WAV paths, resolves relative paths against each manifest location, validates the engine/schema/audio format, and creates separate `sfx` and `bgm` mixer tracks. When both are supplied, scene IDs must match. Voice stems remain independent inputs to the same mixer. This is a first local contract adapter; it does not yet prove an end-to-end cross-repository render.



## Voice-only TTS candidate implementation (2027-01-01)

This section supersedes any earlier wording that grouped TTS with voice effects, vocalizations, SFX or BGM. **TTS here means speech/voice generation only:** supplied Devanagari text in, spoken WAV audio out. The adapter does not rewrite dialogue and does not generate coughs, whistles, laughs, breaths, Foley, sound effects, background music, whisper filters, pitch effects or other post-processing.

Five Hindi candidates now have adapter entry points on `phase-1-foundation`:

| Candidate | Adapter | Exposed native voices | Notes |
|---|---|---|---|
| Indic Tiny TTS Hindi | `IndicTinyTTSAdapter` | `male`, `female` | Python API adapter; lazy-loads the model and supports CPU by default. |
| Laghu TTS 7M Hindi | `laghu_tts(model_dir)` | `male`, `female` plus explicitly supplied clone IDs | Runs the model's documented `speak.py` CLI. |
| Maya 2 Native | `maya2_native(model_id=...)` | 20 named native voices | Uses the documented `maya3.Maya3TTS` Python API; reference runtime requires Linux, CUDA 12.8 and an NVIDIA GPU. |
| Tiny Voca Indic 30M | `tiny_voca_indic(model_dir)` | `hi` (Hindi language selector) | Runs the documented CLI; it has one female voice per language and eight upstream styles. |
| Mithi Tiny | `mithi_tiny(model_dir)` | `satvik`, `charvi` | Runs documented Hindi CLI on CPU with a configurable thread count. |

Every adapter accepts a `SpeechLineRequest`, an explicit candidate-native voice ID and an output WAV path. It returns candidate/voice identity, sample rate, channel count and duration after validating that a non-empty PCM WAV was actually created. Model runtimes are optional and are not installed as mandatory dependencies of the core package; install each candidate's own documented requirements in its isolated environment.

The adapters intentionally expose only voices the candidate documents. A candidate with one or two native voices is **not** represented as six distinct voices. Mapping the six project speaker slots onto these candidates is a separate listening-test decision; duplicated male/female identities must be recorded as such, not disguised as separate characters. Maya 2's runtime has substantial hardware requirements (Linux, CUDA 12.8, NVIDIA GPU; 12 GB+ VRAM recommended) and must be tested on compatible hardware. Tiny Voca's CLI uses the language code as its voice selector; its one Hindi voice is female. Mithi and Laghu CLI arguments follow their current upstream quick-start examples.

The first tests validate adapter contracts, candidate voice counts, Devanagari text preservation and WAV output validation without downloading model weights. They do not claim that model inference, pronunciation quality or the six-identity roster has passed. The next test stage must render the same pronunciation script through each installed candidate and listen to the WAV outputs. All five candidates remain comparison candidates until that test is complete.


### Render a real candidate voice sample

The optional smoke-test runner produces one WAV without applying any voice effects:

```bash
PYTHONPATH=src python scripts/tts_candidate_smoke.py \
  --candidate indic-tiny-tts-hindi --voice female \
  --text "क़रीब एक फ़रिश्ता खड़ा था।" --output samples/indic-female.wav

PYTHONPATH=src python scripts/tts_candidate_smoke.py \
  --candidate laghu-tts-7m-hindi --model-dir ./laghu-tts-7m-hindi \
  --voice male --text-file ./pronunciation.txt --output samples/laghu-male.wav

PYTHONPATH=src python scripts/tts_candidate_smoke.py \
  --candidate mithi-tiny --model-dir ./mithi-tiny --voice charvi \
  --text "क़रीब एक फ़रिश्ता खड़ा था।" --output samples/mithi-charvi.wav

PYTHONPATH=src python scripts/tts_candidate_smoke.py \
  --candidate tiny-voca-indic-30m --model-dir ./tiny-voca-indic-30m \
  --voice hi --style neutral --text "क़रीब एक फ़रिश्ता खड़ा था।" \
  --output samples/tiny-voca-hi.wav

PYTHONPATH=src python scripts/tts_candidate_smoke.py \
  --candidate maya2-native --voice Ritvik \
  --text "क़रीब एक फ़रिश्ता खड़ा था।" --output samples/maya-ritvik.wav
```

Install each candidate's upstream dependencies in its own isolated Python environment. Model weights are intentionally not downloaded by core CI. The runner reports the actual output WAV's sample rate, channels and duration, and does not silently convert or post-process the speech.


### Candidate runtime setup notes

Use a separate virtual environment per upstream model; their Python/PyTorch requirements are not intended to be combined into one installation.

- **Indic Tiny:** install the model card's CPU dependencies (`torch`, `numpy`, `safetensors`, `huggingface_hub`), then the adapter loads `sulabhkatiyar/indic-tiny-tts-hindi` by model ID. Its ONNX alternative uses `onnxruntime` and `numpy`.
- **Laghu:** clone/download `Abhay2310/laghu-tts-7m-hindi`, install its own `requirements.txt`, and pass that directory as `--model-dir`.
- **Mithi Tiny:** download `Oomni/mithi-tiny` into a local directory, install the model card's listed dependencies, then pass that directory as `--model-dir`. The documented CPU path is supported.
- **Tiny Voca:** clone/download `RL10x/tiny-voca-indic-30m`, install its `requirements.txt`, then pass that directory as `--model-dir`. Its weights are CC BY 4.0, so commercial use requires attribution and compliance with the model/data notices.
- **Maya 2 Native:** install the official `maya2-native` engine with its CUDA 12.8 instructions. This is not a practical Android/CPU candidate; it remains in the comparison set but requires a compatible NVIDIA GPU host.

Model IDs and upstream install instructions can change. Follow the linked model card/repository release that you actually install, and retain its license/NOTICE files with any redistributed model bundle.


### Run the same pronunciation suite on every candidate

The suite emits four separate WAV files plus a JSON manifest. Reuse the same text, then change only candidate and native voice to make listening comparisons fair:

```bash
PYTHONPATH=src python scripts/tts_pronunciation_benchmark.py \
  --candidate indic-tiny-tts-hindi --voice female \
  --output-dir samples/indic-female

PYTHONPATH=src python scripts/tts_pronunciation_benchmark.py \
  --candidate mithi-tiny --model-dir ./mithi-tiny --voice charvi \
  --output-dir samples/mithi-charvi
```

Repeat for Laghu, Tiny Voca and Maya 2 on compatible hardware. The generated manifest records the exact test text, voice ID, WAV format and duration; it intentionally does not score pronunciation automatically because that requires a trusted Hindi reference transcript/ASR or human listening review.


## Expanded Hindi voice comparison pool (2027-01-01)

This section extends the original five-candidate table above. The current comparison pool now contains **nine model/release adapters and 52 model-specific voice choices**. Repeated voice names across model versions are intentionally counted as separate candidate outputs because their acoustic models differ. This is an evaluation pool, not a final roster.

### Newly added adapters

| Candidate | Model ID | Hindi voices exposed | Runtime / notes |
|---|---|---:|---|
| Mithi v1 Flash | `Oomni/mithi-v1-flash` | 2 (Satvik, Charvi) | Local `run.py` CLI; CPU-capable. |
| Mithi v2 Flash | `Oomni/mithi-v2-flash` | 10 (5 male, 5 female) | Local `run.py` CLI; 99.1M parameters; CPU-capable. |
| Mithi v1 Edge | `Oomni/mithi-v1-edge` | 10 (5 male, 5 female) | Local `run.py` CLI; 47.6M parameters; int8/int4 weights; designed for phones and small devices. |
| IndicVoice 82M | `Bindkushal/IndicVoice-82M` | 3 style voices (`af_heart`, `af_bella`, `am_adam`) | Python `IndicPipeline`; 82M parameters; Hindi/Devanagari support. |

The Mithi Flash/Edge voices are the model's own documented IDs. The adapters do not fabricate additional voices or treat a style prompt as a separate speaker. IndicVoice's three voice tensors are style choices and still need listening review for gender perception, identity stability and Hindi pronunciation.

### Candidate count and selection policy

- Existing five adapters: Indic Tiny Hindi, Laghu 7M Hindi, Maya 2 Native, Tiny Voca Indic 30M and Mithi Tiny.
- Added four release/model adapters: Mithi v1 Flash, Mithi v2 Flash, Mithi v1 Edge and IndicVoice 82M.
- Total: **9 adapters / 52 model-specific voice choices**.
- Keep all candidates available for evaluation; do not force the final six-voice roster at implementation time.
- During listening evaluation, compare voice naturalness, Hindi phoneme/nukta accuracy, character separation, consistency across lines, speed, memory/runtime and output stability. Retain the strongest distinct voices; remove weak or duplicate-sounding choices after review.
- The two narrator slots can be assigned only after the same voice has passed long-form consistency and pronunciation tests.

### Candidate filtering

Only permissively usable candidates with a sufficiently clear model/repository license are being added to the implementation pool. Models with custom/gated terms or unclear upstream rights are skipped rather than bundled. In particular, Indic-Speak is not added because its model card identifies a separate Indic Open Model License and gated access conditions; it also depends on upstream model/component terms that would need separate acceptance and review. This is an intentional exclusion, not a quality judgment.

Permissive model licenses do not prove output quality. Preserve each model's own LICENSE/NOTICE and dependency notices in its isolated runtime; no third-party model weights are committed to this repository.

### New runtime setup

- **Mithi v1 Flash:** download `Oomni/mithi-v1-flash`; install the model card's Python dependencies; run through `mithi_v1_flash(model_dir)`.
- **Mithi v2 Flash:** download `Oomni/mithi-v2-flash`; install the model card's Python dependencies; run through `mithi_v2_flash(model_dir)`. It documents ten native voices and CPU inference.
- **Mithi v1 Edge:** download `Oomni/mithi-v1-edge`; install the model card's Python dependencies; run through `mithi_v1_edge(model_dir)`. Its compressed weights are the most promising phone/small-device candidate in this expanded set.
- **IndicVoice 82M:** install the upstream `indic-g2p` and `indic-voice` packages, then use `IndicVoiceTTSAdapter()`. The default model ID is `Bindkushal/IndicVoice-82M`.

The smoke and pronunciation benchmark scripts now expose these candidates. Core CI validates adapters and command contracts only; it does not download weights or claim inference quality. Actual WAV generation and listening remain the next verification gate.




## Additional Hindi reference-clone candidates (2027-01-01)

Two more Apache-2.0 Hindi-capable models are now exposed as optional reference-cloning candidates:

| Candidate | Model | Voice mode | Hardware note |
|---|---|---|---|
| MOSS-TTS v1.5 | `OpenMOSS-Team/MOSS-TTS-v1.5` | Zero-shot reference-audio cloning; no fixed preset roster | 8B model; treat as remote-GPU evaluation only. |
| MOSS-TTS Local v1.5 | `OpenMOSS-Team/MOSS-TTS-Local-Transformer-v1.5` | Same reference-audio cloning workflow | 4B model; still a heavyweight GPU candidate. |

Both model cards document Hindi among the supported languages and use the Apache-2.0 license. The adapter uses the upstream `AutoProcessor` / `AutoModel` generation API, passes Hindi explicitly, and writes a 16-bit PCM WAV. These are **not counted as extra built-in voices**: each candidate clones a supplied reference recording, so the comparison identity comes from the reference audio. Only use reference recordings for which the user has the necessary permission.

Run the same four-case pronunciation benchmark with a permitted reference voice recording:

```bash
PYTHONPATH=src python scripts/moss_tts_reference_benchmark.py \
  --variant local-v1.5 \
  --reference-audio ./reference-voice.wav \
  --output-dir samples/moss-local-reference
```

Use `--variant delay-v1.5` to compare the 8B checkpoint. Both variants default to CUDA because their memory requirements make them unsuitable for the Android/CPU-first path. Model weights are not downloaded by core CI. No inference quality is claimed until real samples have been rendered and listened to.

### Current candidate inventory

- **11 TTS adapters:** 9 native-voice model/release adapters plus 2 reference-cloning model adapters.
- **52 native model-specific voice choices:** kept separate from the two reference-cloning paths.
- **Hindi-only evaluation:** every candidate must pass the same Devanagari pronunciation suite, including nukta and retroflex/aspirated contrasts.
- The final six fixed production voices are selected only after listening tests. No model is retained merely because it has more voice IDs.



---

## Phase 1 authoritative implementation status — 2027-01-01

This section supersedes older roadmap, roster, language, and status statements above wherever they conflict with the locked Phase 1 scope.

### Locked Phase 1 scope

- Hindi only; Devanagari is the production input script.
- Six fixed production identities are the target roster: two male character voices, two female character voices, and two fixed narrator voices (one male, one female). The final six are selected only after listening tests.
- TTS candidates are voice-generation engines only. They do not generate SFX/BGM, apply sound effects, or rewrite dialogue.
- Preserve supplied dialogue exactly. Pronunciation evaluation explicitly covers nukta sounds and Hindi consonant contrasts, including क़, ख़, ग़, फ़, ज़, द, ध, ढ, स, श, ज्ञ, क्ष, अं, and retroflex/aspirated examples.
- AudioMason owns voice generation, audio QC, timeline mixing, BGM ducking under dialogue, and final audio export. SfxMason and BgmMason own their specialist generation and return versioned handoff manifests.

### Current implementation

- PCM WAV timeline mixer, fade/gain controls, voice-priority BGM ducking, WAV QC, and SFX/BGM manifest intake are implemented with tests.
- Eleven Hindi TTS candidate adapters are present: nine native-voice model/release adapters and two reference-audio cloning adapters (MOSS-TTS v1.5 and MOSS-TTS Local v1.5).
- The native candidate registry exposes 52 model-specific voice choices in aggregate. These are not 52 unique human identities and are not all quality-tested. The two MOSS reference pathways require a permitted reference recording and are not counted as native voices.
- Four-case Devanagari pronunciation benchmark scripts and candidate smoke-test tooling are present. They generate evidence only when run in a compatible environment; automated pronunciation scoring and human listening are still required.
- Core CI deliberately does not download large model weights or claim successful model inference.

### Acceptance gate / current limitations

The fixed six-voice roster is not yet selected. No TTS candidate is production-approved until actual Hindi samples pass pronunciation, naturalness, identity consistency, delivery-control, dialogue-fidelity, timing, licensing, and hardware checks. Model adapters and passing unit tests are not proof of listening quality. Voice effects are exposed only where the selected backend documents and demonstrates support.

Current implementation includes a validated WAV mixer and tested adapter contracts; real model inference, voice selection, alignment/ASR quality validation, and final production master acceptance remain open.


## TTS expression capability guard — 2027-01-01

The Phase 1 voice adapters now fail closed when a request contains expression controls or non-speech vocalization events that the candidate has not explicitly demonstrated. Unsupported whisper, pitch, speed, stammer, pauses, elongation, cough, or whistle requests are not silently discarded or falsely reported as applied. The current candidate adapters accept neutral speech requests only until a backend-specific capability mapping and listening tests are implemented. Non-speech events remain outside the ordinary TTS speech path.
