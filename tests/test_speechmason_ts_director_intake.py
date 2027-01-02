import unittest

from src.speechmason_ts.director import parse_director_instruction


def packet():
    return {
        "schema_version": "1.0",
        "request_id": "job-1",
        "instruction_id": "speech-1",
        "issued_by": "HyperAutomation-TS/Director",
        "approved": True,
        "timeline_duration_ms": 5000,
        "output": {"format": "wav", "sample_rate_hz": 24000},
        "lines": [{
            "line_id": "line-1", "scene_id": "scene-1",
            "text": "यह एक कहानी है।", "voice_slot": "narrator_female",
            "is_narration": True, "voice_profile": "jahnavi", "start_ms": 0, "duration_ms": 2000,
            "delivery": {"narrator_tone": "soft_calm", "pacing": "fast"}
        }]
    }


class DirectorSpeechIntakeTests(unittest.TestCase):
    def test_accepts_approved_hats_instruction(self):
        job = parse_director_instruction(packet())
        self.assertEqual(job.request_id, "job-1")
        self.assertEqual(len(job.requests), 1)
        self.assertEqual(job.requests[0].line.voice_slot.value, "narrator_female")
        self.assertEqual(job.requests[0].line.voice_profile, "jahnavi")
        self.assertEqual(job.requests[0].line.voice_profile, "jahnavi")

    def test_rejects_voice_switch_for_same_role_within_video(self):
        data = packet()
        second = dict(data["lines"][0])
        second["line_id"] = "line-2"
        second["start_ms"] = 2500
        second["voice_profile"] = "vaidehi"
        data["lines"].append(second)
        with self.assertRaisesRegex(ValueError, "cannot change within one video"):
            parse_director_instruction(data)

    def test_rejects_expression_switch_for_same_role_within_video(self):
        data = packet()
        second = dict(data["lines"][0])
        second["line_id"] = "line-2"
        second["start_ms"] = 2500
        second["delivery"] = {"narrator_tone": "crisp_confident"}
        data["lines"].append(second)
        with self.assertRaisesRegex(ValueError, "expression.*cannot change within one video"):
            parse_director_instruction(data)

    def test_rejects_missing_voice_profile(self):
        data = packet()
        del data["lines"][0]["voice_profile"]
        with self.assertRaisesRegex(ValueError, "voice_profile is required"):
            parse_director_instruction(data)

    def test_rejects_unapproved_instruction(self):
        data = packet()
        data["approved"] = False
        with self.assertRaisesRegex(ValueError, "unapproved"):
            parse_director_instruction(data)

    def test_rejects_line_outside_authoritative_timeline(self):
        data = packet()
        data["lines"][0]["start_ms"] = 4500
        with self.assertRaisesRegex(ValueError, "outside"):
            parse_director_instruction(data)

    def test_rejects_duplicate_line_ids(self):
        data = packet()
        data["lines"].append(dict(data["lines"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            parse_director_instruction(data)


if __name__ == "__main__":
    unittest.main()
