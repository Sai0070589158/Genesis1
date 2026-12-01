import json
import unittest

from app.agents.code_generator import (
    repair_invalid_json_single_quote_escapes,
    repair_other_invalid_json_escapes,
    repair_unescaped_json_content_quotes,
)


def repair_generated_json(raw: str) -> str:
    return repair_other_invalid_json_escapes(
        repair_invalid_json_single_quote_escapes(
            repair_unescaped_json_content_quotes(raw)
        )
    )


class InvalidJsonEscapeRepairTests(unittest.TestCase):
    def test_repairs_single_quote_escapes_from_groq_failed_generation(self):
        raw = r"""{"content":"import { defineConfig } from \'vite\';"}"""

        repaired = repair_generated_json(raw)

        self.assertEqual(
            json.loads(repaired)["content"],
            "import { defineConfig } from 'vite';",
        )

    def test_preserves_valid_escaped_backslash_before_apostrophe(self):
        raw = r"""{"content":"const text = 'it\\'s ready';"}"""

        repaired = repair_generated_json(raw)

        self.assertEqual(repaired, raw)
        self.assertEqual(
            json.loads(repaired)["content"],
            "const text = 'it" + chr(92) + "'s ready';",
        )

    def test_repairs_odd_backslash_run_and_preserves_literal_backslash(self):
        raw = r"""{"content":"C:\\\'folder"}"""

        repaired = repair_generated_json(raw)

        self.assertEqual(
            json.loads(repaired)["content"],
            "C:" + chr(92) + "'folder",
        )

    def test_leaves_standard_json_escapes_unchanged(self):
        raw = r"""{"content":"line1\nline2 and path C:\\temp"}"""

        repaired = repair_generated_json(raw)

        self.assertEqual(repaired, raw)
        self.assertEqual(
            json.loads(repaired)["content"],
            "line1\nline2 and path C:" + chr(92) + "temp",
        )

    def test_repairs_javascript_and_css_regex_escapes(self):
        raw = r"""{"content":"const pattern = /\\s+\\d+/;"}"""

        # The generated text contains raw invalid JSON escapes: \s and \d.
        raw = r"""{"content":"const pattern = /\s+\d+/;"}"""
        repaired = repair_generated_json(raw)

        self.assertEqual(
            json.loads(repaired)["content"],
            "const pattern = /" + chr(92) + "s+" + chr(92) + "d+/;",
        )

    def test_escapes_literal_newlines_inside_json_strings(self):
        raw = '{"content":"first line\nsecond line"}'

        repaired = repair_generated_json(raw)

        self.assertEqual(
            json.loads(repaired)["content"],
            "first line\nsecond line",
        )

    def test_does_not_change_valid_unicode_escape_sequences(self):
        raw = r"""{"content":"\u2764"}"""

        repaired = repair_generated_json(raw)

        self.assertEqual(repaired, raw)
        self.assertEqual(json.loads(repaired)["content"], "❤")


class UnescapedJsonContentQuoteTests(unittest.TestCase):
    def test_escapes_quotes_in_jsx_attributes_and_javascript_strings(self):
        raw = r'''{"files":[{"path":"src/App.jsx","content":"const title = "Azure Bay";\nexport default <button aria-label="Book now">Go</button>;"}]}'''

        repaired = repair_unescaped_json_content_quotes(raw)
        decoded = json.loads(repaired)

        self.assertEqual(
            decoded["files"][0]["content"],
            'const title = "Azure Bay";\nexport default <button aria-label="Book now">Go</button>;',
        )

    def test_does_not_treat_nested_object_literal_as_file_boundary(self):
        raw = r'''{"files":[{"path":"src/App.jsx","content":"const room = {"name": "Garden Villa"}, next = {name: "Suite"};"}]}'''

        repaired = repair_unescaped_json_content_quotes(raw)
        decoded = json.loads(repaired)

        self.assertEqual(
            decoded["files"][0]["content"],
            'const room = {"name": "Garden Villa"}, next = {name: "Suite"};',
        )

    def test_repairs_multiple_file_contents(self):
        raw = r'''{"files":[{"path":"src/App.jsx","content":"const title = "Retreat";"},{"path":"src/styles.css","content":".hero { font-family: "Inter"; }"}]}'''

        repaired = repair_unescaped_json_content_quotes(raw)
        decoded = json.loads(repaired)

        self.assertEqual(decoded["files"][0]["content"], 'const title = "Retreat";')
        self.assertEqual(decoded["files"][1]["content"], '.hero { font-family: "Inter"; }')

    def test_leaves_already_valid_json_unchanged(self):
        raw = r'''{"files":[{"path":"src/App.jsx","content":"const title = \"Retreat\";"}]}'''
        self.assertEqual(repair_unescaped_json_content_quotes(raw), raw)
        self.assertEqual(json.loads(raw)["files"][0]["content"], 'const title = "Retreat";')


if __name__ == "__main__":
    unittest.main()
