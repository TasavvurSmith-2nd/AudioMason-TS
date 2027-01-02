# SpeechMason-TS

## Five governing rules

1. Study candidate methods as inspiration and implement an original architecture.
2. Candidate research remains reference-only except the user's explicit Phase 1 approval of Mithi v2 Flash as the sole runtime model; no other candidate code/models/weights/packages/adapters may be integrated, forked, vendored, copied or shipped.
3. The entire SpeechMason architecture—not merely its speech-generation step—must be strictly local CPU-based. Design every component and dependency for local CPU execution; no cloud runtime, hosted processing, remote inference or GPU requirement.
4. Speech generation must run strictly locally on CPU. No hosted TTS APIs, cloud inference or external speech-generation services. Keep the implementation lightweight, reproducible, Android-practical and GitHub Actions CPU-friendly.
5. Pause and ask the user about material blockers, trade-offs, unclear requirements and licensing concerns. Report verifiable per-repository and overall progress with milestone notes; percentages are not time estimates.

All unselected candidate lists remain REFERENCE ONLY. Mithi v2 Flash is the explicitly approved Phase 1 runtime exception. ARCHITECTURE.md must stay synchronized with this locked README.

## Purpose and ownership

SpeechMason-TS generates speech/voiceover and owns speech processing, final audio mixing, QC and export. HyperAutomation-TS owns story, scenes, immutable dialogue, approvals and timeline. SfxMason-TS curates and selects approved sound-effect library assets; BgmMason-TS curates and selects user-approved instrumental library tracks. SpeechMason combines only approved handoffs.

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

Each recurring character/narrator keeps one assigned voice profile and expression throughout the entire video. No per-line voice switching or adaptive expression is allowed in Phase 1. The exact voice-to-expression mapping will be finalized only after the planned human listening evaluation.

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
3. Resolve one of the six role slots and its explicitly assigned Mithi profile from the ten-profile registry; keep that profile fixed for the entire video.
4. Apply only the expression controls allowed for that voice group.
5. Generate speech through an independently implemented, strictly local CPU-based speech-generation engine. No hosted or cloud speech generation.
6. Verify pronunciation, dialogue fidelity, voice consistency and audio integrity through technical checks and human listening.
7. Receive approved SFX and instrumental BGM.
8. Mix voice, SFX and optional BGM on the approved timeline.
9. Export audio, timing/voice metadata, provenance and QC report.

Suggested modules: request validation, text integrity, Hindi frontend, pronunciation lexicon/test suite, six-slot voice registry, limited expression planner, local CPU speech engine, speech QC, timeline mixer and manifest/export.

## Candidate research pool — reference only

Preserve and study: Indic Tiny TTS Hindi, Laghu TTS, Mithi Tiny, Tiny Voca Indic, Maya 2 Native, Mithi v1 Flash, Mithi v1 Edge, IndicVoice-82M, MOSS-TTS v1.5 and MOSS-TTS-Local-Transformer-v1.5. Mithi v2 Flash is separately selected below as the sole approved runtime. None is approved as a runtime integration. Evaluate pronunciation, naturalness, CPU feasibility, runtime, hardware and exact licensing as research only. Any chosen implementation must independently satisfy the strict local CPU requirement.

## Handoff and quality gates

SpeechMason owns speech output, final gain staging, dialogue-aware ducking, approved fades, master QC and export. Preserve source event/cue IDs, timing, format, provenance and QC status in versioned manifests. Validate formats explicitly.

A successful generation call or valid WAV is not production proof. Production approval requires:
- Exact dialogue fidelity.
- Pronunciation pass for every voice, including human listening review.
- Demonstrated implementation of the approved expression controls.
- Technical audio integrity and rights/provenance review.

## Verified repository status

The phase-1-foundation branch now includes the immutable Hindi/Devanagari dialogue contracts, six role slots, ten Mithi voice profiles with role-gender validation, fixed per-video voice/expression consistency validation, a preliminary non-destructive Hindi frontend, and the bounded-memory PCM16 timeline mixer. The mixer supports timeline placement, mono/stereo input, gain/fades, dialogue-aware BGM ducking, source SHA-256 checks, stereo WAV export, technical QC (including a non-silence/-60 dBFS signal floor), and a separate human-listening approval gate. Source WAVs must match the master sample rate; FLAC and implicit resampling remain disabled.

### Custom dialogue generation (local CPU)

Generate one exact user-supplied Hindi/Devanagari dialogue line with any registered Mithi voice profile. The script does not translate, paraphrase or rewrite the input. It writes a mono PCM16 WAV at 24 kHz and a provenance manifest; the manifest stores the source-text hash rather than copying the dialogue text.

1. Save the exact dialogue in a UTF-8 text file, for example `dialogue.txt`.
2. Install the pinned CPU dependencies from `requirements-mithi-cpu.txt`.
3. Run:

```bash
python scripts/mithi_dialogue.py --text-file dialogue.txt --voice nakul --output mithi-dialogue-output --threads 2
```

Replace `nakul` with one of the ten registered profiles when needed. Phase 1 accepts Devanagari Hindi only, rejects Latin-script letters, and limits a single line to 5,000 characters. The model snapshot is acquired into a temporary local cache; it is not committed to the repository. Human listening and pronunciation approval remain separate from successful WAV generation.

This local CLI is intentionally not wired to a public workflow input or public issue/comment trigger: arbitrary dialogue must not be exposed through this public repository's Actions metadata or issue history. A secure remote trigger and artifact retrieval path can be added after its access boundary is agreed.

## Selected Phase 1 speech runtime: Mithi v2 Flash

- Approved model: `Oomni/mithi-v2-flash`, pinned to immutable revision `0b13bfeb47bf1b5c71f5130f9733568d8c59f74d`.
- Runtime: strict local CPU inference; GitHub Actions standard CPU runner; no hosted inference/API or GPU.
- Ten registered profiles: Satvik, Anirban, Nakul, Vasant, Siddhant, Charvi, Ahana, Vaidehi, Malini and Jahnavi; five male and five female.
- Output: mono PCM16 WAV at 24 kHz. Model weights are downloaded to runner-local temporary cache and are not stored in StorageMason-TS or ResourceMason-TS.
- MithiSpeechEngine is connected to the SpeechEngine contract. Each artifact records its immutable line ID, scene ID, timeline start, fixed voice profile, source-text hash and generated WAV SHA-256; file bytes are verified before return. `speech_artifact_to_mix_track` then validates the output hash and transfers the exact timeline metadata into the mixer. Script pauses, PCM fade-in/fade-out, and modest slow/fast pacing through a local CPU WSOLA time-stretcher are supported; a synthetic 440 Hz regression test verifies that pitch remains within 5 Hz while duration changes. Dynamic tone/expression mapping remains pending human listening evaluation.
- The CPU smoke workflow exercises the complete MithiSpeechEngine path for all ten profiles, not just the low-level adapter. Latest run #53317918029 succeeded on local CPU and uploaded artifact #18472834254 (`SpeechMason-Mithi-10-Voice-CPU-Smoke`). This verifies the workflow's smoke path after the new manual pronunciation-suite mode was added. The smoke run is a generation/integrity/pacing milestone, not pronunciation or production-quality approval.
- `scripts/mithi_pronunciation_suite.py` now generates six contextual Hindi pronunciation cases for all ten Mithi profiles (60 WAVs total) on local CPU, with a hash-verified manifest and `human_pronunciation_review: pending`. Run `python scripts/mithi_pronunciation_suite.py --output mithi-pronunciation-suite --threads 2`. The suite covers all mandatory sound markers, nukta contrasts, aspirated/unaspirated contexts and the six required words. It never auto-approves a voice; human listening remains mandatory. The existing `mithi-cpu-smoke` workflow also has a manual `workflow_dispatch` input `generate_pronunciation=true` to build and upload the full review artifact.
- Model license is Apache-2.0. Runtime dependency notices are recorded in THIRD_PARTY_NOTICES.md; some dependencies have GPL/LGPL-family licenses, so any future bundled distribution needs a separate compliance review.

The user has listened to and approved all ten Mithi voice profiles. The mandatory pronunciation suite, detailed naturalness checks and final voice-to-expression mapping remain separate acceptance tasks; voice-profile approval alone does not make the complete speech pipeline production-ready.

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


Latest verified unit-test run #53321375451 (run #232) passed 100 tests. The suite routes speech, approved SFX and approved BGM artifacts through their handoff adapters into one real stereo master render. Additional tests verify library-first SFX/BGM artifacts can cross the SpeechMason mixer boundary only with approved human reviews. Mix tracks and the versioned JSON master manifest preserve source repository, engine ID, asset ID, original and derived SHA-256 hashes, original codec/container/sample rate/channels/file size, acquisition route, source URL, creator, licence name/version and URL, download date, attribution/restrictions, explicit non-commercial exception approval, source trim/fade/gain/loop settings, timeline, mix settings, technical QC and the separate pending/approved human-listening state.