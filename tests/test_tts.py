import tempfile
import unittest
import wave
from pathlib import Path

from audiomason.contracts import Expression, NonSpeechEvent, SpeechLineRequest
from audiomason.tts import (
    CANDIDATE_CAPABILITIES, CommandTTSAdapter, _inspect_output, _fresh_output_path,
    laghu_tts, mithi_tiny, mithi_v1_flash, mithi_v2_flash, mithi_v1_edge,
    IndicVoiceTTSAdapter, MossTTSReferenceAdapter, moss_tts_v15, moss_tts_local_v15,
    tiny_voca_indic,
)


class TTSAdapterContractTests(unittest.TestCase):
    def test_all_eleven_candidates_are_registered_as_voice_only(self):
        self.assertEqual(set(CANDIDATE_CAPABILITIES), {
            "indic-tiny-tts-hindi", "laghu-tts-7m-hindi", "maya2-native",
            "tiny-voca-indic-30m", "mithi-tiny", "mithi-v1-flash",
            "mithi-v2-flash", "mithi-v1-edge", "indicvoice-82m",
            "moss-tts-v1.5", "moss-tts-local-v1.5",
        })
        self.assertTrue(all(item["language"] == "hi" for item in CANDIDATE_CAPABILITIES.values()))
        self.assertEqual(CANDIDATE_CAPABILITIES["moss-tts-v1.5"]["voice_mode"], "reference_audio")
        self.assertEqual(CANDIDATE_CAPABILITIES["moss-tts-local-v1.5"]["voices"], ())

    def test_candidate_voice_counts_are_not_misrepresented_as_six(self):
        self.assertEqual(len(CANDIDATE_CAPABILITIES["mithi-tiny"]["voices"]), 2)
        self.assertEqual(len(CANDIDATE_CAPABILITIES["tiny-voca-indic-30m"]["voices"]), 1)
        self.assertEqual(len(CANDIDATE_CAPABILITIES["mithi-v1-flash"]["voices"]), 2)
        self.assertEqual(sum(len(item["voices"]) for item in CANDIDATE_CAPABILITIES.values()), 52)

    def test_model_cli_adapters_expose_only_actual_documented_voices(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(mithi_tiny(root).available_voices(), ("satvik", "charvi"))
            self.assertEqual(laghu_tts(root).available_voices(), ("male", "female"))
            self.assertEqual(tiny_voca_indic(root).available_voices(), ("hi",))
            self.assertEqual(len(mithi_v1_flash(root).available_voices()), 2)
            for factory in (mithi_v2_flash, mithi_v1_edge):
                self.assertEqual(len(factory(root).available_voices()), 10)
            self.assertEqual(IndicVoiceTTSAdapter().available_voices(),
                             ("af_heart", "af_bella", "am_adam"))

    def test_moss_reference_cloning_is_separate_from_native_voice_roster(self):
        self.assertEqual(moss_tts_v15().available_voices(), ())
        self.assertEqual(moss_tts_local_v15().available_voices(), ())
        self.assertEqual(
            sum(len(item["voices"]) for item in CANDIDATE_CAPABILITIES.values()),
            52,
        )

    def test_registry_contains_52_candidate_specific_voice_choices(self):
        self.assertEqual(
            sum(len(item["voices"]) for item in CANDIDATE_CAPABILITIES.values()),
            52,
        )

    def test_mithi_flash_and_edge_use_documented_cli_contract(self):
        with tempfile.TemporaryDirectory() as root:
            for factory, candidate_id, voice in (
                (mithi_v1_flash, "mithi-v1-flash", "satvik"),
                (mithi_v2_flash, "mithi-v2-flash", "ahana"),
                (mithi_v1_edge, "mithi-v1-edge", "ahana"),
            ):
                adapter = factory(root)
                argv = adapter.argv_builder("python", Path(root), Path("line.txt"),
                                            Path("out.wav"), voice, "नमस्ते")
                self.assertEqual(adapter.candidate_id, candidate_id)
                self.assertEqual(argv[1], "run.py")
                self.assertIn("--lang", argv)
                self.assertIn("hi", argv)
                self.assertIn("--voice", argv)
                self.assertIn(voice, argv)

    def test_maya_exposes_verified_native_voice_roster(self):
        from audiomason.tts import maya2_native
        adapter = maya2_native()
        self.assertIn("Ritvik", adapter.available_voices())
        self.assertIn("Malini", adapter.available_voices())
        self.assertEqual(len(adapter.available_voices()), 20)

    def test_tiny_voca_uses_hindi_language_code_not_gender_as_voice(self):
        with tempfile.TemporaryDirectory() as root:
            adapter = tiny_voca_indic(root)
            self.assertEqual(adapter.available_voices(), ("hi",))
            argv = adapter.argv_builder("python", Path(root), Path("line.txt"), Path("out.wav"), "hi", "क़रीब")
            self.assertEqual(argv[3:5], ["--voice", "hi"])
            self.assertIn("क़रीब", argv)

    def test_laghu_cli_matches_upstream_text_file_interface(self):
        with tempfile.TemporaryDirectory() as root:
            adapter = laghu_tts(root)
            argv = adapter.argv_builder("python", Path(root), Path("line.txt"), Path("out.wav"), "female", "नमस्ते")
            self.assertEqual(argv[1], "speak.py")
            self.assertIn("--text-file", argv)
            self.assertIn("--voice", argv)
            self.assertIn("female", argv)

    def test_mithi_cli_matches_upstream_cpu_interface(self):
        with tempfile.TemporaryDirectory() as root:
            adapter = mithi_tiny(root, threads=2)
            argv = adapter.argv_builder("python", Path(root), Path("line.txt"), Path("out.wav"), "charvi", "नमस्ते")
            self.assertEqual(argv[1], "run.py")
            self.assertIn("--device", argv)
            self.assertIn("cpu", argv)
            self.assertIn("--lang", argv)
            self.assertIn("hi", argv)
            self.assertIn("--voice", argv)
            self.assertIn("charvi", argv)

    def test_output_validator_rejects_missing_file(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(RuntimeError):
                _inspect_output("test", "female", Path(root) / "missing.wav")

    def test_output_validator_reads_pcm_wav(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "voice.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(24000)
                wav.writeframes(b"\x01\x00" * 2400)
            result = _inspect_output("test", "female", path)
            self.assertEqual(result.sample_rate, 24000)
            self.assertAlmostEqual(result.duration_seconds, 0.1)

    def test_output_validator_rejects_32_bit_pcm_until_mixer_supports_it(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "voice-32bit.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(4)
                wav.setframerate(24000)
                wav.writeframes(bytes(400))
            with self.assertRaisesRegex(RuntimeError, "16-bit PCM"):
                _inspect_output("test", "female", path)

    def test_output_validator_rejects_truncated_wav(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "truncated.wav"
            path.write_bytes(b"RIFF")
            with self.assertRaises(RuntimeError):
                _inspect_output("test", "female", path)

    def test_adapter_voice_and_backend_configuration_is_strict(self):
        with tempfile.TemporaryDirectory() as root:
            for voices in ((), ("male", "male"), ("male", "" ), ["male"]):
                with self.subTest(voices=voices), self.assertRaises(ValueError):
                    CommandTTSAdapter("test", root, voices, lambda *args: [])
            with self.assertRaisesRegex(ValueError, "voice_clone_ids"):
                laghu_tts(root, voice_clone_ids="clone-a")
            with self.assertRaisesRegex(ValueError, "unique"):
                laghu_tts(root, voice_clone_ids=("clone-a", "clone-a"))
            with self.assertRaisesRegex(ValueError, "custom"):
                laghu_tts(root, voice_clone_ids=("male",))
            with self.assertRaisesRegex(ValueError, "callable"):
                CommandTTSAdapter("test", root, ("male",), None)
        from audiomason.tts import IndicTinyTTSAdapter, Maya2NativeTTSAdapter
        for factory, kwargs in (
            (IndicTinyTTSAdapter, {"model_id": " "}),
            (IndicTinyTTSAdapter, {"device": " "}),
            (Maya2NativeTTSAdapter, {"model_id": " "}),
            (IndicVoiceTTSAdapter, {"model_id": " "}),
        ):
            with self.subTest(factory=factory.__name__, kwargs=kwargs), self.assertRaises(ValueError):
                factory(**kwargs)

    def test_runtime_parameter_validation_rejects_invalid_values(self):
        with tempfile.TemporaryDirectory() as root:
            for timeout in (0, -1, True, 1.5):
                with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                    CommandTTSAdapter("test", root, ("male",), lambda *args: [], timeout_seconds=timeout)
            for threads in (0, -1, True, 1.5):
                with self.subTest(threads=threads), self.assertRaises(ValueError):
                    mithi_tiny(root, threads=threads)
        from audiomason.tts import Maya2NativeTTSAdapter
        for seats in (0, -1, True, 1.5):
            with self.subTest(seats=seats), self.assertRaises(ValueError):
                Maya2NativeTTSAdapter(max_seats=seats)
        for tokens in (0, -1, True, 1.5):
            with self.subTest(tokens=tokens), self.assertRaises(ValueError):
                MossTTSReferenceAdapter("model", "candidate", max_new_tokens=tokens)

    def test_candidate_rejects_unsupported_expression_instead_of_ignoring_it(self):
        with tempfile.TemporaryDirectory() as root:
            adapter = mithi_tiny(root)
            request = SpeechLineRequest(
                "line-expression", "यहाँ कोई है।", "narrator-male",
                expression=Expression(whisper=True),
            )
            with self.assertRaisesRegex(NotImplementedError, "expression controls"):
                adapter.synthesize(request, "satvik", Path(root) / "out.wav")

    def test_tts_candidate_rejects_non_speech_events(self):
        with tempfile.TemporaryDirectory() as root:
            adapter = mithi_tiny(root)
            request = SpeechLineRequest(
                "line-cough", "यहाँ कोई है।", "narrator-male",
                non_speech_events=(NonSpeechEvent.COUGH,),
            )
            with self.assertRaisesRegex(NotImplementedError, "Non-speech"):
                adapter.synthesize(request, "satvik", Path(root) / "out.wav")

    def test_request_text_is_devanagari_and_preserved(self):
        request = SpeechLineRequest("line-1", "क़रीब एक फ़रिश्ता खड़ा था।", "narrator-male")
        self.assertEqual(request.text, "क़रीब एक फ़रिश्ता खड़ा था।")


    def test_fresh_output_path_removes_stale_audio_and_rejects_directories(self):
        with tempfile.TemporaryDirectory() as root:
            stale = Path(root) / "voice.wav"
            stale.write_bytes(b"old audio")
            prepared = _fresh_output_path(stale)
            self.assertEqual(prepared, stale.resolve())
            self.assertFalse(stale.exists())
            directory = Path(root) / "not-a-file"
            directory.mkdir()
            with self.assertRaisesRegex(ValueError, "regular file"):
                _fresh_output_path(directory)


    def test_native_python_adapters_reject_directory_output_before_model_load(self):
        from audiomason.tts import Maya2NativeTTSAdapter
        request = SpeechLineRequest("line-1", "नमस्ते।", "narrator-male")
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root) / "output-directory"
            directory.mkdir()
            adapters = (
                (Maya2NativeTTSAdapter(), "Ritvik"),
                (IndicVoiceTTSAdapter(), "af_heart"),
            )
            for adapter, voice in adapters:
                with self.subTest(candidate=adapter.candidate_id):
                    with self.assertRaisesRegex(ValueError, "regular file"):
                        adapter.synthesize(request, voice, directory)

    def test_output_validator_rejects_wav_with_truncated_pcm_payload(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "short-payload.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(24000)
                wav.writeframes(b"\\x01\\x00" * 2400)
            path.write_bytes(path.read_bytes()[:-200])
            with self.assertRaisesRegex(RuntimeError, "truncated"):
                _inspect_output("test", "female", path)


if __name__ == "__main__":
    unittest.main()
