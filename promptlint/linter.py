"""Structural lint rules for Markdown prompt files."""

import re
from dataclasses import dataclass
from pathlib import Path

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
WORD_RE = re.compile(r"\S+")

TOKEN_RATIO = 1.3
BUDGET_LINE = 0


@dataclass(frozen=True)
class Issue:
    """A single lint finding tied to a file and line."""

    path: str
    line: int
    code: str
    message: str

    def as_dict(self):
        return {
            "path": self.path,
            "line": self.line,
            "code": self.code,
            "message": self.message,
        }


@dataclass(frozen=True)
class Heading:
    """An ATX heading found outside a fenced block."""

    line: int
    level: int
    text: str

    @property
    def key(self):
        return re.sub(r"\s+", " ", self.text.strip().lower())


def estimate_tokens(text):
    """Approximate token count from whitespace-separated words."""
    return int(len(WORD_RE.findall(text)) * TOKEN_RATIO)


def find_headings(lines):
    """Return headings in document order, ignoring fenced code."""
    headings = []
    in_fence = False
    for number, line in enumerate(lines, start=1):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING_RE.match(line)
        if match:
            headings.append(Heading(number, len(match.group(1)), match.group(2).strip()))
    return headings


def empty_sections(lines, headings):
    """Return headings whose body has no non-blank line."""
    empty = []
    for index, heading in enumerate(headings):
        if index + 1 < len(headings):
            end = headings[index + 1].line - 1
        else:
            end = len(lines)
        body = lines[heading.line:end]
        if not any(line.strip() for line in body):
            empty.append(heading)
    return empty


def duplicate_headings(headings):
    """Group headings that share a normalised title."""
    groups = {}
    for heading in headings:
        groups.setdefault(heading.key, []).append(heading)
    return [group for group in groups.values() if len(group) > 1]


def oversized_lines(lines, max_line):
    """Return (line number, width) pairs above the width limit."""
    return [(number, len(line)) for number, line in enumerate(lines, start=1) if len(line) > max_line]


def lint_text(path, text, max_tokens=800, max_line=200):
    """Lint a document and return issues sorted by line then code."""
    lines = text.splitlines()
    headings = find_headings(lines)
    issues = []
    for heading in empty_sections(lines, headings):
        issues.append(Issue(path, heading.line, "empty-section", f"section '{heading.text}' has no body"))
    for group in duplicate_headings(headings):
        first = group[0]
        for heading in group[1:]:
            message = f"'{heading.text}' repeats line {first.line}"
            issues.append(Issue(path, heading.line, "duplicate-heading", message))
    for number, width in oversized_lines(lines, max_line):
        issues.append(Issue(path, number, "long-line", f"line is {width} characters (limit {max_line})"))
    estimated = estimate_tokens(text)
    if estimated > max_tokens:
        issues.append(Issue(path, BUDGET_LINE, "token-budget", f"estimated {estimated} tokens (limit {max_tokens})"))
    issues.sort(key=lambda issue: (issue.line, issue.code))
    return issues


def lint_file(path, max_tokens=800, max_line=200):
    """Read a file from disk and lint it."""
    text = Path(path).read_text(encoding="utf-8")
    return lint_text(str(path), text, max_tokens=max_tokens, max_line=max_line)
