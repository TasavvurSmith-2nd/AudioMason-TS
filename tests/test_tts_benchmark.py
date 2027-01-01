import subprocess
import sys
import unittest
from pathlib import Path

from scripts.tts_pronunciation_benchmark import CASES


class TTSBenchmarkTests(unittest.TestCase):
    def test_benchmark_contains_the_four_locked_pronunciation_groups(self):
        self.assertEqual(
            tuple(case_id for case_id, _ in CASES),
            (
                "consonant-contrast",
                "nukta-contrast",
                "loanwords",
                "retroflex-aspirated",
            ),
        )

    def test_moss_reference_benchmark_cli_is_available(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, str(root / "scripts" / "moss_tts_reference_benchmark.py"), "--help"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("--reference-audio", result.stdout)
        self.assertIn("delay-v1.5", result.stdout)
        self.assertIn("local-v1.5", result.stdout)

    def test_benchmark_preserves_required_nukta_and_loanword_examples(self):
        cases = dict(CASES)
        self.assertEqual(cases["nukta-contrast"], "क़ ख़ ग़ फ़ ज़।")
        self.assertEqual(cases["loanwords"], "ज़िंदगी क़रीब फ़रिश्ता।")

    def test_benchmark_cli_exposes_all_nine_voice_only_candidates(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, str(root / "scripts" / "tts_pronunciation_benchmark.py"), "--help"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
        for candidate in (
            "indic-tiny-tts-hindi",
            "laghu-tts-7m-hindi",
            "mithi-tiny",
            "tiny-voca-indic-30m",
            "maya2-native",
            "mithi-v1-flash",
            "mithi-v2-flash",
            "mithi-v1-edge",
            "indicvoice-82m",
        ):
            self.assertIn(candidate, result.stdout)


if __name__ == "__main__":
    unittest.main()
