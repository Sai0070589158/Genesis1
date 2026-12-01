import json
import unittest

from app.agents.code_generator import repair_invalid_json_single_quote_escapes


class InvalidJsonEscapeRepairTests(unittest.TestCase):
    def test_repairs_single_quote_escapes_from_groq_failed_generation(self):
        raw = r"""{"content":"import { defineConfig } from \'vite\';"}"""

        repaired = repair_invalid_json_single_quote_escapes(raw)

        self.assertEqual(json.loads(repaired)["content"], "import { defineConfig } from 'vite';")

    def test_preserves_valid_escaped_backslash_before_apostrophe(self):
        raw = r"""{"content":"const text = 'it\\'s ready';"}"""

        repaired = repair_invalid_json_single_quote_escapes(raw)

        self.assertEqual(repaired, raw)
        self.assertEqual(json.loads(repaired)["content"], "const text = 'it" + chr(92) + "'s ready';")

    def test_repairs_odd_backslash_run_and_preserves_the_literal_backslash(self):
        raw = r"""{"content":"C:\\\'folder"}"""

        repaired = repair_invalid_json_single_quote_escapes(raw)

        self.assertEqual(json.loads(repaired)["content"], "C:" + chr(92) + "'folder")

    def test_leaves_standard_json_escapes_unchanged(self):
        raw = r"""{"content":"line1\nline2 and path C:\\temp"}"""

        repaired = repair_invalid_json_single_quote_escapes(raw)

        self.assertEqual(repaired, raw)
        self.assertEqual(
            json.loads(repaired)["content"],
            "line1\nline2 and path C:" + chr(92) + "temp",
        )


if __name__ == "__main__":
    unittest.main()
