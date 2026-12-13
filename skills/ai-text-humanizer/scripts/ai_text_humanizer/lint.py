"""Match the patterns against each block and apply the "weak alone" rule."""

import re
import tomllib
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path

from .prose import Block, Document, parse

PATTERN_FILE = Path(__file__).parent / "patterns" / "en.toml"


@dataclass(frozen=True)
class Pattern:
    id: str
    group: str
    why: str
    fix: str
    before: str
    after: str
    weak_alone: bool
    per_word: bool  # each different word counts as its own sign
    markup: bool
    kinds: tuple[str, ...]
    regexes: tuple[re.Pattern[str], ...]


@dataclass(frozen=True)
class Finding:
    line: int
    column: int
    pattern: str
    match: str
    fix: str
    weak: bool

    def as_dict(self) -> dict:
        return asdict(self)


@cache
def load_patterns() -> tuple[Pattern, ...]:
    patterns = []
    for entry in tomllib.loads(PATTERN_FILE.read_text("utf-8"))["pattern"]:
        sources = list(entry.get("regex", []))
        if words := entry.get("words"):
            sources.append(rf"(?<![\w-])(?:{'|'.join(sorted(words, key=len, reverse=True))})(?![\w-])")
        patterns.append(
            Pattern(
                id=entry["id"],
                group=entry["group"],
                why=entry["why"],
                fix=entry["fix"],
                before=entry["before"],
                after=entry["after"],
                weak_alone=entry.get("weak_alone", False),
                per_word=bool(words),
                markup=entry.get("markup", False),
                kinds=tuple(entry.get("kinds", [])),
                regexes=tuple(re.compile(source, re.IGNORECASE) for source in sources),
            )
        )
    return tuple(patterns)


def lint_text(source: str, *, ignore: frozenset[str] = frozenset(), mdx: bool = False) -> list[Finding]:
    document = parse(source, mdx=mdx)
    patterns = [pattern for pattern in load_patterns() if pattern.id not in ignore]
    findings = [found for block in document.blocks for found in _lint_block(document, block, patterns)]
    return sorted(findings, key=lambda found: (found.line, found.column, found.pattern))


def _lint_block(document: Document, block: Block, patterns: list[Pattern]) -> list[Finding]:
    hits: list[tuple[Pattern, int, str]] = []
    for pattern in patterns:
        if pattern.kinds and block.kind not in pattern.kinds:
            continue
        text = block.markup if pattern.markup else block.text
        offsets = block.markup_offsets if pattern.markup else block.offsets
        hits += [
            (pattern, offsets[match.start()], match[0].strip())
            for regex in pattern.regexes
            for match in regex.finditer(text)
        ]
    strong = any(not pattern.weak_alone for pattern, _, _ in hits)
    signs = {(pattern.id, match.lower() if pattern.per_word else "") for pattern, _, match in hits}
    keep_weak = strong or len(signs) >= 3
    findings = []
    for pattern, offset, match in hits:
        if pattern.weak_alone and not keep_weak:
            continue
        line, column = document.position(offset)
        shown = match if len(match) <= 60 else match[:57] + "..."
        findings.append(Finding(line, column, pattern.id, shown, pattern.fix, pattern.weak_alone))
    return findings


def describe(pattern: Pattern) -> str:
    """The reference section of one pattern, in Markdown."""
    weak = " (weak alone)" if pattern.weak_alone else ""
    return (
        f"## {pattern.id}{weak}\n\n{pattern.why}\n\n"
        f"- Fix: {pattern.fix}\n- Before: {pattern.before}\n- After: {pattern.after}\n"
    )


def reference() -> str:
    """The whole reference/patterns.md file."""
    intro = (
        "# Patterns\n\n"
        "Generated from `scripts/ai_text_humanizer/patterns/en.toml`. Don't edit this file by hand.\n\n"
        "A pattern marked *weak alone* is normal in human writing. It is reported only when the same "
        "paragraph also has a strong sign, or at least three different weak ones.\n\n"
        "<!-- humanizer-lint: off -->\n\n"
    )
    return intro + "\n".join(describe(pattern) for pattern in load_patterns())
