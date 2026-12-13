"""Compare the facts in two versions of a text: numbers, dates, names, links, code and frontmatter."""

import re
from dataclasses import asdict, dataclass

from .prose import Block, Document, parse

MONTHS = ("January February March April May June July August September October November December").split()
MONTH = "|".join(f"{name}|{name[:3]}\\.?" for name in MONTHS) + r"|Sept\.?"
DATES = (
    re.compile(r"(?<![\w-])(?P<y>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})(?![\d-])"),
    re.compile(
        rf"(?<!\w)(?P<n>{MONTH}) (?P<d>\d{{1,2}})(?:st|nd|rd|th)?(?:,? (?P<y>\d{{4}}))?(?![\w%]|[.,:]\d)"
    ),
    re.compile(
        rf"(?<!\w)(?P<d>\d{{1,2}})(?:st|nd|rd|th)? (?:of )?(?P<n>{MONTH})(?:,? (?P<y>\d{{4}}))?(?!\w)"
    ),
    re.compile(rf"(?<!\w)(?P<n>{MONTH}),? (?P<y>\d{{4}})(?!\w)"),
)
UNITS = {
    "%": "%", "percent": "%", "per cent": "%", "x": "x", "times": "x",
    "ms": "ms", "millisecond": "ms", "s": "s", "sec": "s", "second": "s", "min": "min", "minute": "min",
    "h": "h", "hr": "h", "hour": "h", "day": "day", "week": "week", "month": "month", "year": "year",
    "kb": "KB", "mb": "MB", "gb": "GB", "tb": "TB", "kib": "KiB", "mib": "MiB", "gib": "GiB", "byte": "byte",
    "px": "px", "mm": "mm", "cm": "cm", "km": "km", "kg": "kg",
    "k": "k", "thousand": "k", "million": "M", "bn": "B", "billion": "B",
}  # fmt: skip
UNIT = "|".join(sorted((re.escape(unit) for unit in UNITS), key=len, reverse=True))
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()
NUMBER = re.compile(
    rf"(?<![\w.])(?P<sign>[-−](?=[\d$€£¥]))?(?P<money>[$€£¥] ?)?v?"
    rf"(?P<n>\d{{1,3}}(?:,\d{{3}})+(?!\d|,\d)(?:\.\d+)?|\d+(?:\.\d+)*|\.\d+|(?:{'|'.join(WORDS)})(?!\w))"
    rf"(?P<big>(?-i:[MB])(?!\w))?(?P<ordinal>(?:st|nd|rd|th)(?!\w))?(?:[ -]?(?P<unit>{UNIT})s?(?!\w))?",
    re.IGNORECASE,
)
WORD = re.compile(r"[^\W\d_](?:[\w&]|['.-](?=\w))*")
COMMON = frozenset(
    "a an and any are as at be because before but by can do each every few first for from get have he her here his how"
    " i if in is it its last let many may more most my new no not now of on once one only or other our she should so"
    " some such that the their then there these they this those to two use we what when where which while who why will"
    " with yes you your after all also although both during either neither next note see since until unless".split()
)


@dataclass(frozen=True)
class Fact:
    kind: str  # number, date, name, link, code or frontmatter
    value: str
    line: int


@dataclass(frozen=True)
class Change:
    change: str  # lost or added
    kind: str
    value: str
    line: int  # in the old file for "lost", in the new file for "added"

    def as_dict(self) -> dict:
        return asdict(self)


def compare(before: str, after: str) -> list[Change]:
    old, new = _Facts(before), _Facts(after)
    return [Change("lost", fact.kind, fact.value, fact.line) for fact in old.facts if not new.has(fact)] + [
        Change("added", fact.kind, fact.value, fact.line) for fact in new.facts if not old.has(fact)
    ]


class _Facts:
    def __init__(self, source: str):
        document = parse(source)
        self.facts = _extract(document)
        self.known = {(fact.kind, fact.value) for fact in self.facts}
        # More places where a fact may live on: spelled-out numbers, and numbers or names now in code.
        flat = " ".join(source.replace("’", "'").split())
        _, rest = _dates(flat)
        self.numbers = {value for _, value in _numbers(rest, spelled=True)}
        self.flat = flat
        self.words = {word.casefold() for _, word in _words(flat)}

    def has(self, fact: Fact) -> bool:
        if fact.kind == "number":
            return fact.value in self.numbers or (fact.kind, fact.value) in self.known
        if fact.kind == "name":
            return fact.value.casefold() in self.words
        if fact.kind == "code" and "\n" not in fact.value:  # only the backticks changed
            return re.search(rf"(?<![\w-]){re.escape(fact.value)}(?![\w-])", self.flat) is not None
        return (fact.kind, fact.value) in self.known


def _extract(document: Document) -> list[Fact]:
    found: dict[tuple[str, str], int] = {}

    def add(kind: str, value: str, offset: int) -> None:
        if value:
            found.setdefault((kind, value), document.position(offset)[0])

    for offset, line in document.frontmatter:
        add("frontmatter", line.strip(), offset)
    for offset, link in document.links:
        add("link", link, offset)
    for offset, code in document.code:
        add("code", code, offset)
    for block in document.blocks:
        dates, rest = _dates(block.text)
        for index, value in dates:
            add("date", value, block.offsets[index])
        for index, value in _numbers(rest, spelled=False):
            add("number", value, block.offsets[index])
        for index, value in _names(block, rest):
            add("name", value, block.offsets[index])
    return sorted((Fact(*key, line) for key, line in found.items()), key=lambda fact: (fact.line, fact.kind))


def _dates(text: str) -> tuple[list[tuple[int, str]], str]:
    """Find dates, and blank them so that their parts are not counted again as numbers."""
    found = []
    for pattern in DATES:
        for match in pattern.finditer(text):
            parts = match.groupdict()
            month = int(parts["m"]) if parts.get("m") else _month(parts["n"])
            day = int(parts["d"]) if parts.get("d") else 0
            if not 1 <= month <= 12 or day > 31:
                continue
            value = f"{parts['y']}-{month:02}" if parts.get("y") else f"{month:02}"
            found.append((match.start(), f"{value}-{day:02}" if day else value))
            text = text[: match.start()] + "|" * len(match[0]) + text[match.end() :]
    return found, text


def _month(name: str) -> int:
    return next(index for index, month in enumerate(MONTHS, 1) if month[:3] == name[:3])


def _numbers(text: str, *, spelled: bool) -> list[tuple[int, str]]:
    found = []
    for match in NUMBER.finditer(text):
        number = match["n"].replace(",", "").lower()
        if number in WORDS:
            if not spelled:
                continue
            number = str(WORDS.index(number))
        if number.startswith("."):
            number = "0" + number
        unit = match["unit"] or ""
        value = ("-" if match["sign"] else "") + (match["money"] or "").strip() + number
        value += (match["big"] or "").upper() + (match["ordinal"] or "").lower()
        if unit:
            name = UNITS[unit.lower()]
            value += name if name in ("%", "x", "k", "M", "B") else f" {name}"
        found.append((match.start(), value))
    return found


def _words(text: str) -> list[tuple[int, str]]:
    return [(match.start(), re.sub(r"'s$", "", match[0])) for match in WORD.finditer(text)]


def _names(block: Block, text: str) -> list[tuple[int, str]]:
    """Capitalised words inside a sentence, and words like GitHub or API anywhere."""
    words = _words(text)
    found = []
    for index, (start, word) in enumerate(words):
        if len(word) < 2 or word.lower().split("'")[0] in COMMON:
            continue
        if any(char.isupper() for char in word[1:]):
            found.append((start, word))
            continue
        if not word[0].isupper() or block.kind == "heading":
            continue
        opens = re.search(r"(?:^|[.!?:;|][\"”)]?)[\s\"“(]*$", text[max(0, start - 8) : start]) is not None
        if opens:
            later = words[index + 1] if index + 1 < len(words) else None
            if not later or later[0] != start + len(word) + 1 or not later[1][0].isupper():
                continue
        found.append((start, word))
    return found
