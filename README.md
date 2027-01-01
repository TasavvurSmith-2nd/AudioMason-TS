# AudioMason-TS

## Five governing rules

1. **Original design:** Study every listed candidate's methods as research inspiration, then independently design and implement our own architecture.
2. **No candidate integration:** Candidates are reference-only. Do not integrate, depend on, fork, vendor, copy or ship their code, models, weights, packages or runtime adapters.
3. **Android/GitHub compatibility:** Keep the workflow practical from an Android phone and GitHub, lightweight and CPU-first where feasible, with minimal setup, reproducible tests and GitHub Actions compatibility. Do not assume desktop GPU access.
4. **Ask before material decisions:** Pause and consult the user about blockers, trade-offs, unclear requirements, licensing concerns or risky assumptions. Do not silently expand scope.
5. **Verifiable progress:** Report per-repository and overall percentages based on completed, verifiable work, with milestone notes and blockers. Percentages are not time estimates; give time ranges only when evidence supports them.

These rules govern documentation, architecture, code, dependencies, tests and future integration. Preserve candidate lists as **REFERENCE ONLY**; their presence never authorizes integration.

**Architecture note:** The existing `ARCHITECTURE.md` is a prior draft and must be reconciled with this locked Phase 1 README before implementation relies on it.

## Purpose and ownership

AudioMason-TS generates AI voiceover and handles final audio assembly. HyperAutomation-TS remains the authority for story, scene, immutable dialogue, approvals and timeline. SfxMason-TS generates sound effects; BgmMason-TS generates instrumental background music. AudioMason receives their approved outputs and performs final mixing/QC/export.

## Locked Phase 1 specification

### Language and input
- **Hindi only** in Phase 1.
- **Devanagari is the primary/canonical input script.**
- Do not expand Phase 1 to Urdu, English or Roman-Hindi input without the user's approval.
- Preserve supplied dialogue exactly; do not translate, paraphrase, add, remove or rewrite words.

### Six fixed voice slots
| Slot | Role |
|---|---|
| Character Male 1 | Male character voice |
| Character Male 2 | Male character voice |
| Character Female 1 | Female character voice |
| Character Female 2 | Female character voice |
| Narrator Male | Dedicated narrator voice |
| Narrator Female | Dedicated narrator voice |

The four character voices are available for character roles. Narration must use one of the two dedicated narrator voices; narrator slots are not reassigned to characters. Each video with narration selects one narrator voice. Six slots are the approved roster; do not restore the previous 12-voice plan.

### Mandatory pronunciation coverage

Every voice must be evaluated against the same Hindi pronunciation suite. Required sound contrasts/targets:

- द, ध, ढ
- स, श
- ज्ञ, क्ष
- अं
- क़, ख़, ग़, फ़, ज़

Include word-level examples such as **ज़िंदगी, क़रीब, फ़रिश्ता, छत, खिड़की, पढ़ाई** and additional context-bearing words/sentences. Test aspirated/unaspirated and nukta distinctions rather than assuming Devanagari input guarantees correct output. A voice is not production-approved until listening review confirms intelligibility and the required sounds.

### Voice expression and performance controls

Controls are configurable per line and, where supported, within a line. They are not fixed personality traits of the six base voices.

| Category | Controls |
|---|---|
| Emotional/delivery | Confidence, whisper, stammer |
| Non-speech vocal events | Cough, whistle |
| Syllable shaping | Elongation/drag of a selected sound or syllable (e.g. Saagar → Saa-gaar); optional, never compulsory |
| Voice texture | Suppressed/muffled delivery; heavy/deep delivery |
| Pitch and rate | Independently controlled high/low pitch and fast/slow delivery |
| Timing | Short/long pauses, suspense pauses, dramatic pauses and silence |

Fast delivery is a valid expressive choice, including for horror urgency and panic. Horror must not be reduced to slow speech or elongation. Support contrast and transitions such as normal-to-whisper, sudden acceleration, fast-to-slow, pitch changes and deliberate silence. Elongation is optional and should target selected syllables, not uniformly slow the whole word.

Cough and whistle are non-speech vocal events, not words. Their generation path and voice identity must be validated; do not claim a backend supports them unless an actual output demonstrates it. Unsupported controls must be reported honestly, never silently ignored.

## Core pipeline and module responsibilities

1. Validate approved request, Hindi/Devanagari input, speaker slot, expression instructions and timeline.
2. Preserve immutable dialogue and prepare text/pronunciation without changing wording.
3. Resolve one of the six approved voice profiles.
4. Convert delivery instructions into model-neutral performance controls.
5. Generate AI speech through an independently implemented speech-generation boundary.
6. Validate pronunciation, dialogue fidelity, voice consistency and audio integrity.
7. Receive approved SFX and instrumental BGM handoffs.
8. Mix voice, SFX and optional BGM on the approved timeline.
9. Export audio, timing/voice metadata, provenance and QC report.

Suggested modules: request validation, text integrity, Hindi frontend, pronunciation lexicon/test suite, six-slot voice registry, expression planner, speech-generation engine boundary, vocal-event handling, speech QC, timeline mixer, manifest/export.

## Candidate research pool — reference only

Preserve and study the listed candidates for useful general methods only: Indic Tiny TTS Hindi, Laghu TTS, Mithi Tiny, Tiny Voca Indic, Maya 2 Native, Mithi v1 Flash, Mithi v2 Flash, Mithi v1 Edge, IndicVoice-82M, MOSS-TTS v1.5 and MOSS-TTS-Local-Transformer-v1.5. No candidate is approved or permitted as a runtime integration. Evaluate language fit, pronunciation, expression controls, naturalness, runtime, hardware and exact licensing before proposing an original implementation path.

## Audio handoff and output

- Accept approved SFX from SfxMason-TS and instrumental-only BGM from BgmMason-TS.
- AudioMason owns final mix, gain staging, dialogue-aware ducking, fades, master QC and export.
- Preserve source event/cue IDs, timing, format, generation provenance and QC status in versioned manifests.
- Use the agreed shared audio format only where the handoff contract confirms it; validate/resample explicitly rather than assuming formats match.

## Quality gates

A successful model call or valid WAV file is not proof of production quality. Require:
- Hindi pronunciation suite passed by listening review for each voice.
- Exact dialogue fidelity and stable voice identity.
- Demonstrated expression controls, including fast delivery, pitch/rate changes, pauses and silence.
- Non-speech event verification for cough/whistle when requested.
- No clipping/corruption and valid timing/mix/handoff metadata.
- Rights and license review for every dependency or asset.

## Current verified repository status

This README records the locked specification. The current reset branch contains documentation only; do not claim Python modules, contract tests, CI passes or real voice-generation outputs exist unless they are present and verified in the repository. Build the implementation against this README after reconciling the architecture draft.

**Phase 1 language:** Hindi. **Voice roster:** six fixed slots. **Voiceover:** AI-generated. **BGM:** instrumental only.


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
