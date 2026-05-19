import unittest

from promptlint.linter import (
    empty_sections,
    estimate_tokens,
    find_headings,
    lint_text,
    oversized_lines,
)

CLEAN = """# Title

Short intro line.

## Usage

Run the tool once per file.
"""


class EstimateTokensTest(unittest.TestCase):
    def test_counts_words_with_ratio(self):
        self.assertEqual(estimate_tokens("one two three"), 3)

    def test_blank_text_is_zero(self):
        self.assertEqual(estimate_tokens("   \n\n"), 0)


class FindHeadingsTest(unittest.TestCase):
    def test_ignores_fenced_blocks(self):
        text = "# Top\n\n```\n## Not a heading\n```\n\n## Real\n\nbody\n"
        headings = find_headings(text.splitlines())
        self.assertEqual([heading.text for heading in headings], ["Top", "Real"])

    def test_records_level_and_line(self):
        headings = find_headings(["# A", "", "### B"])
        self.assertEqual((headings[1].level, headings[1].line), (3, 3))


class EmptySectionTest(unittest.TestCase):
    def test_flags_heading_without_body(self):
        text = "# Top\n\nbody\n\n## Empty\n\n## Full\n\ncontent\n"
        lines = text.splitlines()
        found = empty_sections(lines, find_headings(lines))
        self.assertEqual([heading.text for heading in found], ["Empty"])


class OversizedLinesTest(unittest.TestCase):
    def test_reports_width_and_number(self):
        self.assertEqual(oversized_lines(["ok", "x" * 12], max_line=10), [(2, 12)])


class LintTextTest(unittest.TestCase):
    def test_clean_file_has_no_issues(self):
        self.assertEqual(lint_text("prompts/clean.md", CLEAN), [])

    def test_reports_duplicate_headings(self):
        text = "# Top\n\nbody\n\n## Notes\n\none\n\n## notes\n\ntwo\n"
        codes = [issue.code for issue in lint_text("a.md", text)]
        self.assertEqual(codes, ["duplicate-heading"])

    def test_reports_long_line(self):
        text = "# Top\n\nbody\n\n" + "x" * 60 + "\n"
        issues = lint_text("a.md", text, max_line=50)
        self.assertEqual([(issue.code, issue.line) for issue in issues], [("long-line", 5)])

    def test_reports_token_budget(self):
        text = "# Top\n\n" + " ".join(["word"] * 100) + "\n"
        issues = lint_text("a.md", text, max_tokens=100, max_line=1000)
        self.assertEqual([issue.code for issue in issues], ["token-budget"])
        self.assertEqual(issues[0].line, 0)
