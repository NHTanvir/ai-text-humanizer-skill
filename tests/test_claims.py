"""The fact check between two versions."""

import time

import pytest

from ai_text_humanizer.claims import compare


def changes(before, after):
    return [(change.change, change.kind, change.value) for change in compare(before, after)]


def test_dropped_number_and_link_are_listed_with_their_line():
    before = "Intro.\n\nIt saves 40% of time, see [the test](https://example.com/a)."
    assert [
        (c.line, c.change, c.kind, c.value) for c in compare(before, "Intro.\n\nIt saves time, see the test.")
    ] == [
        (3, "lost", "link", "https://example.com/a"),
        (3, "lost", "number", "40%"),
    ]


def test_added_facts_are_listed():
    assert changes("We made it faster.", "We made it 3x faster with Redis.") == [
        ("added", "name", "Redis"),
        ("added", "number", "3x"),
    ]


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("It has 1,000 users.", "1000 users have it."),
        ("It takes 5 minutes.", "It is a 5-minute job."),
        ("About 40 percent.", "About 40%."),
        ("It costs $5 million.", "The price is $5M."),
        ("Retry 3 times.", "Retry three times."),
        ("Retry three times.", "Retry 3 times."),
        ("Out on Dec 3, 2026.", "Out on 2026-12-03."),
        ("Out on 3 December 2026.", "Out on December 3rd, 2026."),
        ("We like the Ada tool.", "Ada is a tool we like."),
        ("Run the Redis server.", "Run the `Redis` server."),
        ("Wait 30 s.", "Wait 30 seconds."),
        ("See https://example.com/a.", "See [this](https://example.com/a)."),
        ("1. First\n2. Second", "- First\n- Second"),
        ("The limit is 5 and 5.", "The limit is 5."),
    ],
)
def test_the_same_fact_in_another_form_is_kept(before, after):
    assert changes(before, after) == []


@pytest.mark.parametrize(
    ("before", "after", "kind", "lost", "added"),
    [
        ("It took 40 ms.", "It took 40 s.", "number", "40 ms", "40 s"),
        ("Use version 1.10 now.", "Use version 1.1 now.", "number", "1.10", "1.1"),
        ("It fell to -5 today.", "It fell to 5 today.", "number", "-5", "5"),
        ("Out on May 4, 2026.", "Out on May 5, 2026.", "date", "2026-05-04", "2026-05-05"),
        ("Ask Maria about it.", "Ask Marta about it.", "name", "Maria", "Marta"),
        ("Run `npm ci`.", "Run `npm i`.", "code", "npm ci", "npm i"),
        ("```\na = 1\n```", "```\na = 2\n```", "code", "a = 1", "a = 2"),
        ("[a](one.md)", "[a](two.md)", "link", "one.md", "two.md"),
        ("---\ntag: a\n---\nx", "---\ntag: b\n---\nx", "frontmatter", "tag: a", "tag: b"),
        ("It costs $5.", "It costs €5.", "number", "$5", "€5"),
    ],
)
def test_a_changed_fact_is_lost_and_added(before, after, kind, lost, added):
    assert changes(before, after) == [("lost", kind, lost), ("added", kind, added)]


def test_sentence_starts_are_not_names_but_full_names_are():
    assert changes("Caching helps. Ada Lovelace wrote it.", "It was written.") == [
        ("lost", "name", "Ada"),
        ("lost", "name", "Lovelace"),
    ]


def test_long_input_is_fast():
    start = time.perf_counter()
    compare("1," * 50_000 + "A" * 50_000 + " May 3" * 5_000, "a.b-" * 50_000 + "1.1" * 30_000)
    assert time.perf_counter() - start < 8
