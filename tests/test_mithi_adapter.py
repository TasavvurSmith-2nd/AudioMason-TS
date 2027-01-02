import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from src.speechmason_ts.contracts import DialogueLine, VoiceSlot
from src.speechmason_ts.mithi_adapter import (
    MithiAdapter, MithiRuntimeConfig, MithiVoice, SAMPLE_RATE_HZ, VOICE_GENDER,
)


class FakeTorch:
    def __init__(self):
        self.threads = None
        self.interop = None

    def set_num_threads(self, value):
        self.threads = value

    def set_num_interop_threads(self, value):
        self.interop = value


class FakeMithi:
    dev = "cpu"
    voices = [voice.value for voice in MithiVoice]

    def __init__(self):
        self.calls = []
        self.saved = None

    def synthesize(self, text, lang, voice):
        self.calls.append((text, lang, voice))
        return [0.1, 0.2, -0.1]

    def save(self, audio, path):
        self.saved = Path(path)
        self.saved.write_bytes(b"RIFF" + b"\x00" * 64)


class MithiAdapterTests(unittest.TestCase):
    def config(self, root):
        (root / "run.py").write_text("# upstream placeholder", encoding="utf-8")
        return MithiRuntimeConfig(root, cpu_threads=2)

    def test_registers_all_ten_voices_with_gender_metadata(self):
        self.assertEqual(len(MithiVoice), 10)
        self.assertEqual(sum(g == "male" for g in VOICE_GENDER.values()), 5)
        self.assertEqual(sum(g == "female" for g in VOICE_GENDER.values()), 5)

    def test_cpu_thread_limits_are_applied_and_all_voices_exposed(self):
        with tempfile.TemporaryDirectory() as tmp:
            torch = FakeTorch()
            model = FakeMithi()
            adapter = MithiAdapter(self.config(Path(tmp)), model=model, torch_module=torch)
            self.assertEqual(torch.threads, 2)
            self.assertEqual(torch.interop, 1)
            self.assertEqual(len(adapter.voices), 10)

    def test_exact_devanagari_text_and_selected_voice_are_passed_through(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = FakeMithi()
            adapter = MithiAdapter(self.config(Path(tmp)), model=model, torch_module=FakeTorch())
            audio = adapter.synthesize("ज़िंदगी क़रीब है।", MithiVoice.VAIDEHI)
            self.assertEqual(audio, [0.1, 0.2, -0.1])
            self.assertEqual(model.calls, [("ज़िंदगी क़रीब है।", "hi", "vaidehi")])

    def test_synthesizes_director_line_using_assigned_voice_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = FakeMithi()
            adapter = MithiAdapter(self.config(Path(tmp)), model=model, torch_module=FakeTorch())
            line = DialogueLine("l1", "s1", "नमस्ते।", VoiceSlot.CHARACTER_FEMALE_1, 0, voice_profile="jahnavi")
            adapter.synthesize_line(line)
            self.assertEqual(model.calls[0][2], "jahnavi")

    def test_rejects_director_line_without_voice_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            adapter = MithiAdapter(self.config(Path(tmp)), model=FakeMithi(), torch_module=FakeTorch())
            line = DialogueLine("l1", "s1", "नमस्ते।", VoiceSlot.CHARACTER_FEMALE_1, 0)
            with self.assertRaisesRegex(ValueError, "explicit voice_profile"):
                adapter.synthesize_line(line)

    def test_rejects_latin_and_unknown_voice(self):
        with tempfile.TemporaryDirectory() as tmp:
            adapter = MithiAdapter(self.config(Path(tmp)), model=FakeMithi(), torch_module=FakeTorch())
            with self.assertRaisesRegex(ValueError, "Devanagari"):
                adapter.synthesize("zindagi", "satvik")
            with self.assertRaisesRegex(ValueError, "unsupported Mithi voice"):
                adapter.synthesize("नमस्ते", "unknown")

    def test_rejects_empty_or_silent_model_output(self):
        class Silent(FakeMithi):
            def synthesize(self, text, lang, voice):
                return [0.0, 0.0]
        with tempfile.TemporaryDirectory() as tmp:
            adapter = MithiAdapter(self.config(Path(tmp)), model=Silent(), torch_module=FakeTorch())
            with self.assertRaisesRegex(RuntimeError, "silent audio"):
                adapter.synthesize("नमस्ते", "charvi")

    def test_exports_wav_and_rejects_other_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = FakeMithi()
            adapter = MithiAdapter(self.config(Path(tmp)), model=model, torch_module=FakeTorch())
            target = Path(tmp) / "voice.wav"
            self.assertEqual(adapter.save_wav("नमस्ते", "satvik", target), target)
            self.assertGreater(target.stat().st_size, 44)
            with self.assertRaisesRegex(ValueError, "WAV only"):
                adapter.save_wav("नमस्ते", "satvik", Path(tmp) / "voice.flac")


if __name__ == "__main__":
    unittest.main()
