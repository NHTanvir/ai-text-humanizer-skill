"""Patterns, the weak-alone rule and Markdown handling."""

import time
from pathlib import Path

import pytest

from ai_text_humanizer.lint import lint_text, load_patterns, reference
from ai_text_humanizer.prose import parse

ROOT = Path(__file__).parent.parent
PATTERNS = load_patterns()


def found(text, **options):
    return [(finding.line, finding.pattern) for finding in lint_text(text, **options)]


@pytest.mark.parametrize("pattern", PATTERNS, ids=lambda pattern: pattern.id)
def test_every_pattern_finds_its_example_and_accepts_the_fix(pattern):
    # A strong sign in the same paragraph makes weak patterns speak up.
    text = pattern.before + (" We delve." if pattern.weak_alone else "")
    assert pattern.id in [name for _, name in found(text)]
    if pattern.weak_alone:
        assert found(pattern.before) == []
        assert pattern.id not in [name for _, name in found(pattern.after + " We delve.")]
    assert found(pattern.after) == []


def test_pattern_ids_are_unique():
    assert len({pattern.id for pattern in PATTERNS}) == len(PATTERNS) >= 30


def test_vocabulary_matches_whole_words_only():
    assert found("We delve into a tapestry.") == [(1, "ai-vocabulary")] * 2
    assert found("The delivery of delved-file and x-delve is done.") == []


def test_weak_sign_is_silent_alone():
    assert found("Set it to “strict” — that is “safer” — and go.") == []
    assert found("This API is robust. Really robust, a robust API.") == []


def test_weak_sign_is_reported_next_to_a_strong_one_in_the_same_paragraph():
    assert found("We delve into “strict”.") == [
        (1, "ai-vocabulary"),
        (1, "curly-quotes"),
        (1, "curly-quotes"),
    ]
    assert found("We delve.\n\nSet “strict”.") == [(1, "ai-vocabulary")]


def test_three_different_weak_signs_are_reported():
    assert found("A robust and seamless tool.") == []
    assert found("A robust, seamless way to leverage logs.") == [(1, "soft-vocabulary")] * 3


def test_code_frontmatter_urls_and_html_are_skipped():
    text = """---
title: delve
---

`delve` and ``a ` delve`` and <code>delve</code> and <a title="delve">this</a>.

```text
delve
```

> ~~~
> delve
> ~~~

1. Step
   ```
   delve
   ```

Text.

    delve = indented code

<!-- delve
delve -->

See [docs](https://example.com/delve "delve"), https://example.com/delve and [x][y].

[y]: https://example.com/delve
"""
    assert found(text) == []


def test_text_after_code_is_still_checked():
    assert found("```\na\n```\nWe delve.\n") == [(4, "ai-vocabulary")]
    assert found("A stray ` tick. We delve.") == [(1, "ai-vocabulary")]
    assert found("````\n```\ndelve\n````\n\ndelve") == [(6, "ai-vocabulary")]
    assert found("- item\n\n    We delve in a list paragraph.") == [(3, "ai-vocabulary")]


def test_link_text_headings_tables_and_quotes_are_checked():
    text = "# We delve\n\n| a | delve |\n|---|---|\n\n> quote\n> delve\n\n[delve](x.md)\n"
    assert found(text) == [
        (1, "ai-vocabulary"),
        (3, "ai-vocabulary"),
        (7, "ai-vocabulary"),
        (9, "ai-vocabulary"),
    ]


def test_position_is_exact_for_a_phrase_that_spans_lines():
    text = "\n".join(["---", "a: b", "---", "", "Use `x`. It plays", "> a **crucial**", "role here."])
    (finding,) = lint_text(text.replace("> ", ""))[:1]
    assert (finding.line, finding.column, finding.pattern) == (5, 13, "inflated-importance")
    assert finding.match == "plays a crucial role"


@pytest.mark.parametrize(
    "text",
    [
        "It isn\u2019t just an update, it\u2019s a new way to work.",
        "This is not merely a tool. It is a shift.",
        "It's not about speed \u2014 it's about trust.",
    ],
)
def test_contrast_is_found_in_its_common_forms(text):
    assert "not-x-but-y" in [name for _, name in found(text)]


def test_inline_code_does_not_glue_words_together():
    assert found("We delve: it could `maybe` potentially fail.") == [(1, "ai-vocabulary")]


def test_off_and_on_comments():
    text = "<!-- humanizer-lint: off -->\ndelve\n\ndelve\n<!-- humanizer-lint: on -->\n\ndelve\n"
    assert found(text) == [(7, "ai-vocabulary")]


def test_ignore_removes_the_sign_before_the_weak_rule():
    assert found("We delve into “strict”.", ignore=frozenset({"ai-vocabulary"})) == []


def test_mdx_imports_are_skipped():
    text = "import delve from './delve'\n\nText.\n"
    assert found(text, mdx=True) == []
    assert found(text) != []


def test_normal_technical_documentation_is_clean():
    assert found((ROOT / "tests/fixtures/clean.md").read_text("utf-8")) == []


def test_reference_is_generated_from_the_patterns():
    path = ROOT / "skills/ai-text-humanizer/reference/patterns.md"
    assert path.read_text("utf-8") == reference()


def test_own_documentation_is_clean():
    for path in [ROOT / "README.md", *ROOT.glob("skills/**/*.md")]:
        assert found(path.read_text("utf-8")) == [], path


@pytest.mark.parametrize(
    "line",
    [
        "not just a " * 20_000,
        "`" * 3 + "a`b``c" * 30_000,
        "](" * 60_000,
        "](a(" * 30_000,
        "<a " * 50_000,
        "<pre>" * 30_000,
        "**a" * 50_000,
        "**a** b " * 20_000,
        "no a, no b " * 20_000,
        "[^" * 50_000,
        "whether you're a " * 10_000,
        "> " * 60_000 + "x",
        "- " * 30_000 + "x",
        "a" * 200_000,
        "fast, " * 30_000,
        "<!--" * 30_000,
    ],
    ids=lambda line: line[:8].strip(),
)
def test_long_lines_take_linear_time(line):
    start = time.perf_counter()
    lint_text(line)
    assert time.perf_counter() - start < 6


def test_empty_and_blank_files():
    for text in ("", "\n", "---\n", "---\na: 1\n---", "```", "-", "\t"):
        parse(text)
        assert found(text) == []
