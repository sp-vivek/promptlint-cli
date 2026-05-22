# promptlint-cli

`promptlint` reads Markdown prompt files and reports structural problems
before they reach a model: empty sections, repeated headings, lines wider
than the configured limit, and files that overshoot the token budget.

## Quick start

```console
$ python -m promptlint prompts/*.md --max-tokens 800
prompts/agent.md:14: empty-section: section 'Guardrails' has no body
prompts/agent.md:27: duplicate-heading: 'Examples' repeats line 9
prompts/review.md:41: long-line: line is 233 characters (limit 200)
prompts/review.md: token-budget: estimated 1043 tokens (limit 800)
4 issue(s) in 2 file(s)
```

The command exits `0` for clean files, `1` when issues were reported, and
`2` for bad arguments or unreadable paths.

## How it works

Each file is split into lines once. A single pass records ATX headings while
skipping anything inside fenced code blocks, so `## headings` inside examples
stay out of the report. A second pass walks heading pairs to find sections
without a body and headings that repeat an earlier title after case folding
and whitespace collapsing.

Line width and token budget are checked on the raw text. The token estimate
counts whitespace-separated words and multiplies by `1.3`, which tracks
BPE tokenizers closely enough for a lint gate without pulling in a model
dependency.

## Options

| Flag | Default | Purpose |
| --- | --- | --- |
| `--max-tokens N` | `800` | Token budget per file |
| `--max-line N` | `200` | Longest allowed line, in characters |
| `--json` | off | Print a JSON report instead of text |
| `--version` | | Print the package version |

Paths may be literal files or glob patterns; every match is linted once.

## Output

Text mode prints one `path:line: code: message` row per issue, sorted by line,
then a summary row. Budget issues have no line number and appear first.

```console
$ python -m promptlint prompts/plan.md --json
{
  "files_checked": 1,
  "issue_count": 1,
  "issues": [
    {
      "code": "long-line",
      "line": 41,
      "message": "line is 233 characters (limit 200)",
      "path": "prompts/plan.md"
    }
  ]
}
```

## Project layout

- `promptlint/linter.py` holds the rules and the `Issue` record.
- `promptlint/cli.py` parses arguments, expands globs and renders output.
- `tests/test_linter.py` covers each rule with `unittest`.

## Development

```console
python -m unittest discover -s tests -v
```

## Limitations

The token estimate is approximate and ignores chat framing. Heading rules only
understand ATX style, not underlined titles.

Released under the MIT license. Source: https://github.com/sp-vivek/promptlint-cli
