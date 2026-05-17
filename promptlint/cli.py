"""Argument parsing and report rendering for promptlint."""

import argparse
import glob
import json
import sys
from pathlib import Path

from . import __version__
from .linter import lint_file

EXIT_OK = 0
EXIT_ISSUES = 1
EXIT_USAGE = 2


def build_parser():
    parser = argparse.ArgumentParser(
        prog="promptlint",
        description="Lint Markdown prompt files for structural problems.",
    )
    parser.add_argument("patterns", nargs="+", metavar="PATH", help="files or glob patterns such as prompts/*.md")
    parser.add_argument("--max-tokens", type=int, default=800, help="token budget per file (default: 800)")
    parser.add_argument("--max-line", type=int, default=200, help="maximum line width in characters (default: 200)")
    parser.add_argument("--json", action="store_true", help="print a JSON report instead of text")
    parser.add_argument("--version", action="version", version=f"promptlint {__version__}")
    return parser


def collect(patterns):
    """Expand globs into a de-duplicated list of files."""
    paths = []
    seen = set()
    for pattern in patterns:
        matches = sorted(glob.glob(pattern, recursive=True))
        if not matches:
            raise FileNotFoundError(pattern)
        for match in matches:
            path = Path(match)
            if path.is_file() and path not in seen:
                seen.add(path)
                paths.append(path)
    return paths


def render_text(issues, files_checked):
    rows = []
    for issue in issues:
        if issue.line == 0:
            location = issue.path
        else:
            location = f"{issue.path}:{issue.line}"
        rows.append(f"{location}: {issue.code}: {issue.message}")
    rows.append(f"{len(issues)} issue(s) in {files_checked} file(s)")
    return "\n".join(rows)


def render_json(issues, files_checked):
    payload = {
        "files_checked": files_checked,
        "issue_count": len(issues),
        "issues": [issue.as_dict() for issue in issues],
    }
    return json.dumps(payload, indent=2, sort_keys=True)


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.max_tokens < 1 or args.max_line < 1:
        parser.error("--max-tokens and --max-line must be positive")
    try:
        paths = collect(args.patterns)
    except FileNotFoundError as missing:
        print(f"promptlint: no files matched {missing}", file=sys.stderr)
        return EXIT_USAGE
    issues = []
    for path in paths:
        try:
            issues.extend(lint_file(path, args.max_tokens, args.max_line))
        except OSError as error:
            print(f"promptlint: cannot read {path}: {error}", file=sys.stderr)
            return EXIT_USAGE
    render = render_json if args.json else render_text
    print(render(issues, len(paths)))
    return EXIT_ISSUES if issues else EXIT_OK
