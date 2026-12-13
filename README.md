# ai-text-humanizer-skill — remove signs of AI writing with an agent skill and an offline linter

[![CI](https://github.com/NHTanvir/ai-text-humanizer-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/NHTanvir/ai-text-humanizer-skill/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](pyproject.toml)
[![MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A linter that finds phrases typical of AI writing in Markdown, and a fact check that compares a rewrite with the original. The agent skill uses both: it rewrites only the flagged sentences and then looks for lost or added facts.

It is for people who want clear docs and posts. It does not try to beat AI detectors, and it can't tell who wrote a text. People used most of these phrases long before chat assistants did.

## Install

As an agent skill, for Claude Code and other agents that read `SKILL.md`:

```bash
npx skills add NHTanvir/ai-text-humanizer-skill
```

You can also copy `skills/ai-text-humanizer/` into `.claude/skills/`. The linter is inside that folder and needs only Python 3.11 or newer.

As a command for the terminal and CI:

```bash
pip install git+https://github.com/NHTanvir/ai-text-humanizer-skill
```

## Use

Ask your agent: "Humanize docs/launch.md and keep every fact." Or run the two steps yourself. These commands use the files in [examples](examples).

```console
$ humanizer-lint before.md
before.md:3:1: todays-world-opener: "In today's fast-paced digital world"
before.md:3:115: not-x-but-y: "n't just an update, it's"
before.md:6:15: inflated-importance: "plays a crucial role"
before.md:6:23: soft-vocabulary: "crucial"
before.md:6:85: em-dash: "—"
before.md:6:88: soft-vocabulary: "seamlessly"
before.md:6:98: em-dash: "—"
before.md:7:36: participle-tail: ", underscoring our"
8 findings in 1 of 1 file
Run the `patterns` command with the pattern names to see why and how to fix them.
$ humanizer-lint diff before.md after-with-losses.md
before.md:7: lost number: 90 s
before.md:7: lost number: 35 s
before.md:9: lost link: https://example.com/cache
3 lost, 0 added
```

The good rewrite, `after.md`, has no findings and no lost facts, although it writes the date in another form.

| Command | What it does |
| --- | --- |
| `humanizer-lint PATH...` | Check files, or all `.md`, `.mdx` and `.markdown` files in folders. `-` reads standard input. |
| `humanizer-lint diff BEFORE AFTER` | List facts that were lost or added. |
| `humanizer-lint patterns [NAME...]` | List the patterns, or explain the ones you name. |

| Option | Meaning |
| --- | --- |
| `--format text\|json\|github` | `github` prints annotations for GitHub Actions. `diff` has `text` and `json`. |
| `--ignore PATTERN` | Skip a pattern. Repeat it for more. |

| Exit code | Meaning |
| --- | --- |
| 0 | Nothing found |
| 1 | Findings, or facts that were lost or added |
| 2 | Wrong use, or a file that can't be read |

To skip a part of a file, put it between `<!-- humanizer-lint: off -->` and `<!-- humanizer-lint: on -->`.

## What it checks

There are 34 patterns in seven groups: chatbot leftovers, sentence shapes, words, inflation, evidence, filler and formatting. The [pattern reference](skills/ai-text-humanizer/reference/patterns.md) has the reason, the fix and an example for each.

20 of them are strong and always reported. The other 14 are **weak alone**: an em dash, a curly quote or the word "robust" says nothing by itself. A weak sign is reported only when the same paragraph also has a strong sign, or at least three different weak ones.

Code, frontmatter, URLs, HTML tags and comments are never checked.

The fact check compares these:

| Fact | Treated as the same |
| --- | --- |
| Numbers with their unit | `1,000` and `1000`, `40 percent` and `40%`, `3 times` and `three times` |
| Dates | `Dec 3, 2026`, `3 December 2026` and `2026-12-03` |
| Names | The same word anywhere in the other version |
| Links | The same address |
| Code and frontmatter | The same text. Inline code may lose or gain its backticks. |

## Run it in CI

With [pre-commit](https://pre-commit.com), after you replace the commit:

```yaml
repos:
  - repo: https://github.com/NHTanvir/ai-text-humanizer-skill
    rev: COMMIT_SHA
    hooks:
      - id: humanizer-lint
```

In a GitHub Actions job, install the command as above and run `humanizer-lint docs --format github`.

## When to use something else

Use this project when you want the same result on every run, a check in CI, and a mechanical look at the facts after a rewrite. Use [blader/humanizer](https://github.com/blader/humanizer) when you want an agent's editorial judgment and voice matching, and don't need a command line tool. For house style and terminology rules, [Vale](https://vale.sh) is the better tool.

## Questions

**How do I find `delve` and other AI words in my docs?**
Run `humanizer-lint docs`. It prints the file, line and column of each hit and skips code and URLs.

**How do I check that a rewrite did not drop any facts?**
Run `humanizer-lint diff before.md after.md`. It lists numbers, dates, names, links and code that are missing from the new version, and the ones that are new in it.

**Will this make my text pass an AI detector?**
That is not the goal, and it was not tested. The patterns are there because the phrases are wordy or empty, whoever wrote them.

**Where do the patterns come from?**
They are our own short list, with our own wording and examples. Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) is a much longer guide to the subject.

## Limits

- English only.
- It matches phrases. It doesn't understand the text, so it misses empty writing in other words, and it can flag a sentence that is fine.
- The fact check can't see a changed meaning, such as a lost "not" or two swapped names. Read the result.
- Facts are compared as sets. A number that appears twice and is dropped once is not reported.
- "From 90 to 35 seconds" holds the bare number 90, so it differs from "90 seconds" and is listed.
- Single capitalised words at the start of a sentence are not seen as names.
- The skill's steps were not measured with different models. The tests cover the linter and the fact check.
- The pre-commit hook definition was not run through pre-commit itself.

## Contributing

```bash
pip install -e ".[dev]"
ruff check .
pytest
```

Patterns live in `skills/ai-text-humanizer/scripts/ai_text_humanizer/patterns/en.toml`. Each needs a `before` that it finds and an `after` that is clean; the tests check both. Then write the reference again:

```bash
humanizer-lint patterns --markdown > skills/ai-text-humanizer/reference/patterns.md
```

## License

[MIT](LICENSE)
