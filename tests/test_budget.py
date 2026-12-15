import unittest

from promptlint.linter import estimate_tokens, lint_text

BODY = " ".join(["word"] * 120)


class TokenBudgetTest(unittest.TestCase):
    def test_long_file_exceeds_budget(self):
        text = f"# Plan\n\n{BODY}\n"
        issues = lint_text("plan.md", text, max_tokens=100, max_line=2000)
        self.assertEqual([issue.code for issue in issues], ["token-budget"])
        self.assertEqual(issues[0].line, 0)

    def test_ratio_rounds_down(self):
        self.assertEqual(estimate_tokens("a b c"), 3)
        self.assertEqual(estimate_tokens("a b c d"), 5)

    def test_budget_ignores_short_file(self):
        text = "# Plan\n\nTwo words.\n"
        self.assertEqual(lint_text("plan.md", text, max_tokens=100), [])
