import json
import unittest

from app.agents.code_generator import repair_invalid_json_single_quote_escapes


class InvalidJsonEscapeRepairTests(unittest.TestCase):
    def test_repairs_single_quote_escapes_from_groq_failed_generation(self):
        raw = r"""{"files":[{"path":"vite.config.js","content":"import { defineConfig } from \'vite\';"}]}"""

        repaired = repair_invalid_json_single_quote_escapes(raw)
        payload = json.loads(repaired)

        self.assertEqual(
            payload["files"][0]["content"],
            "import { defineConfig } from 'vite';",
        )

    def test_preserves_valid_escaped_backslash_before_apostrophe(self):
        raw = r"""{"content":"const text = 'it\\'s ready';"}"""

        repaired = repair_invalid_json_single_quote_escapes(raw)

        self.assertEqual(repaired, raw)
        self.assertEqual(json.loads(repaired)["content"], r"const text = 'it\'s ready';")

    def test_repairs_odd_backslash_run_but_preserves_literal_backslash(self):
        raw = r"""{"content":"const path = 'C:\\\'temp';"}"""

        repaired = repair_invalid_json_single_quote_escapes(raw)
        decoded = json.loads(repaired)

        self.assertEqual(decoded["content"], "const path = 'C:\\'temp';")

    def test_leaves_standard_json_escapes_unchanged(self):
        raw = r"""{"content":"quote: \" newline: \n slash: \\ path"}"""

        repaired = repair_invalid_json_single_quote_escapes(raw)

        self.assertEqual(repaired, raw)
        self.assertEqual(json.loads(repaired)["content"], 'quote: " newline: \n slash: \\ path')


if __name__ == "__main__":
    unittest.main()
