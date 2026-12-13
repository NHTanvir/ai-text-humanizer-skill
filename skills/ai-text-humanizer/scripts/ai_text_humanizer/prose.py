"""Split Markdown into blocks of prose, without code, frontmatter and URLs.

Everything that is not prose is overwritten in place, so each character keeps its offset and every
finding can be traced back to its line and column in the file.
"""

import re
from bisect import bisect_right
from dataclasses import dataclass

CODE = "￼"  # stands for an inline code span, a bare URL or an HTML tag
TARGET = "￻"  # stands for the (target) of a link

NESTED = 8  # list markers on one line

FENCE = re.compile(r"(`{3,}|~{3,})(.*)")
QUOTE = re.compile(r"(?:[ \t]{0,3}>[ \t]?)*")
ITEM = re.compile(r"[ \t]*(?:[-*+]|\d{1,9}[.)])(?:[ \t]+(?:\[[ xX]\][ \t]+)?|$)")
HEADING = re.compile(r"[ \t]{0,3}#{1,6}(?:[ \t]+|$)")
RULE = re.compile(r"[ \t]*(?:=+|(?:-[ \t]*){2,}|(?:\*[ \t]*){3,}|(?:_[ \t]*){3,})$")
REFERENCE = re.compile(r"[ \t]{0,3}\[[^\]\n]{1,300}\]:[ \t]*(\S.*)")
COMMENT_OFF = re.compile(r"<!--\s{0,9}humanizer-lint:\s{0,9}off\s{0,9}-->")
COMMENT_ON = re.compile(r"<!--\s{0,9}humanizer-lint:\s{0,9}on\s{0,9}-->")
RAW_TAG = re.compile(r"<(pre|code|script|style|kbd|samp)\b[^<>]{0,500}>", re.I)
TICKS = re.compile(r"`+")
LINK_TARGET = re.compile(r"(?<=\])\((?:[^()\n]|\([^()\n]{0,500}\)){0,2000}\)")
URL = re.compile(r"(?:https?|ftp)://[^\s<>\"'`|]{1,2000}|\bwww\.[^\s<>\"'`|]{1,2000}", re.I)
EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,64}\.[\w.-]{1,64}")
TAG = re.compile(r"</?[A-Za-z][^<>]{0,500}>")
SHORTCODE = re.compile(r"\{\{[^{}\n]{0,500}\}\}|\{%[^{}\n]{0,500}%\}")
FOOTNOTE = re.compile(r"\[\^[^\]\n]{1,100}\]:?")


@dataclass(frozen=True)
class Block:
    """One paragraph, heading, list item or table row."""

    kind: str  # paragraph, heading, item or row
    text: str  # plain words on one line, emphasis marks and link brackets removed
    offsets: tuple[int, ...]
    markup: str  # the same, with the marks kept
    markup_offsets: tuple[int, ...]


@dataclass(frozen=True)
class Document:
    source: str
    blocks: list[Block]
    frontmatter: list[tuple[int, str]]  # offset and text of each line
    code: list[tuple[int, str]]  # fenced blocks, indented code and inline spans
    links: list[tuple[int, str]]
    line_starts: list[int]

    def position(self, offset: int) -> tuple[int, int]:
        """Line and column of an offset, both counted from 1."""
        line = bisect_right(self.line_starts, offset)
        return line, offset - self.line_starts[line - 1] + 1


class _Mask:
    def __init__(self, source: str):
        self.source = source
        self.chars = list(source)

    def hide(self, start: int, end: int, sign: str = " ") -> None:
        for index in range(start, end):
            if self.source[index] != "\n":
                self.chars[index] = " "
        if start < end and self.source[start] != "\n":
            self.chars[start] = sign

    def text(self) -> str:
        return "".join(self.chars)


def parse(source: str, *, mdx: bool = False) -> Document:
    lines = source.split("\n")
    starts = [0]
    for line in lines[:-1]:
        starts.append(starts[-1] + len(line) + 1)
    mask = _Mask(source)
    code: list[tuple[int, str]] = []
    links: list[tuple[int, str]] = []

    first = _frontmatter_end(lines)
    frontmatter = [(starts[i], lines[i]) for i in range(1, first - 1) if lines[i].strip()]
    mask.hide(0, starts[first] if first < len(lines) else len(source))

    _hide_comments(source, starts[first] if first < len(lines) else len(source), mask)
    skipped = set(range(first)) | _code_lines(lines, starts, first, mask, code)
    ranges = _block_ranges(lines, starts, skipped, mask, links, mdx)
    for _, pieces in ranges:
        _hide_inline(pieces[0][0], pieces[-1][1], mask, code, links)

    text = mask.text()
    blocks = []
    for kind, pieces in ranges:
        markup, markup_offsets = _squeeze(text, pieces, keep_marks=True)
        plain, offsets = _squeeze(text, pieces, keep_marks=False)
        if plain:
            blocks.append(Block(kind, plain, offsets, markup, markup_offsets))
    return Document(source, blocks, frontmatter, sorted(code), sorted(links), starts)


def _frontmatter_end(lines: list[str]) -> int:
    """Index of the first line after the frontmatter, 0 without one."""
    mark = lines[0].rstrip()
    if mark in ("---", "+++"):
        closing = (mark, "...") if mark == "---" else (mark,)
        for index in range(1, len(lines)):
            if lines[index].rstrip() in closing:
                return index + 1
    return 0


def _hide_comments(source: str, position: int, mask: _Mask) -> None:
    while (off := COMMENT_OFF.search(source, position)) is not None:
        on = COMMENT_ON.search(source, off.end())
        position = on.start() if on else len(source)
        mask.hide(off.end(), position)


def _code_lines(lines, starts, first, mask, code) -> set[int]:
    """Hide fenced and indented code. Returns the line numbers that hold it."""
    found: set[int] = set()
    index, in_list, after_blank = first, False, True
    while index < len(lines):
        line = lines[index]
        body = line[QUOTE.match(line).end() :]
        inner = body
        for _ in range(NESTED):
            item = None if RULE.match(inner) else ITEM.match(inner)
            if not item:
                break
            inner, in_list = inner[item.end() :], True
        fence = FENCE.match(inner.lstrip(" \t"))
        if fence and not (fence[1][0] == "`" and "`" in fence[2]):
            end = index + 1
            closing = re.compile(rf"[ \t>]*{re.escape(fence[1][0])}{{{len(fence[1])},}}[ \t]*$")
            while end < len(lines) and not closing.match(lines[end]):
                end += 1
            last = min(end, len(lines) - 1)
            code.append((starts[index], "\n".join(text.strip() for text in lines[index + 1 : end])))
            mask.hide(starts[index], starts[last] + len(lines[last]))
            found.update(range(index, last + 1))
            index, after_blank = last + 1, True
            continue
        if not body.strip():
            after_blank = True
        else:
            indented = body.startswith(("    ", "\t"))
            if after_blank and indented and not in_list:
                code.append((starts[index], body.strip()))
                mask.hide(starts[index], starts[index] + len(line))
                found.add(index)
            else:
                if after_blank and not body.startswith((" ", "\t")) and not ITEM.match(body):
                    in_list = False
                after_blank = False
        index += 1
    return found


def _block_ranges(lines, starts, skipped, mask, links, mdx):
    """Group lines into blocks: (kind, [(start, end) of each line])."""
    ranges: list[tuple[str, list[tuple[int, int]]]] = []
    open_block = False
    quote_depth = 0
    for index, line in enumerate(lines):
        start, end = starts[index], starts[index] + len(line)
        quote = QUOTE.match(line).end()
        body = line[quote:]
        depth = line[:quote].count(">")
        if index in skipped or not body.strip():
            open_block = False
            continue
        if mdx and re.match(r"(?:import|export)\s", line):
            mask.hide(start, end)
            open_block = False
            continue
        if RULE.match(body):
            if body.strip()[0] in "=-" and open_block and ranges[-1][0] == "paragraph":
                ranges[-1] = ("heading", ranges[-1][1])
            mask.hide(start, end)
            open_block = False
            continue
        reference = REFERENCE.match(body)
        if reference and not body.lstrip().startswith("[^"):
            links.append((start + quote + reference.start(1), _target(reference[1])))
            mask.hide(start, end)
            continue
        if depth > quote_depth:
            open_block = False
        quote_depth = depth

        kind, text_start = "paragraph", quote
        if heading := HEADING.match(body):
            kind, text_start = "heading", quote + heading.end()
        elif item := ITEM.match(body):
            kind = "item"
            text_start += item.end()
            for _ in range(NESTED):  # like "- 1. text"
                if not (item := ITEM.match(line, text_start)):
                    break
                text_start = item.end()
        elif body.lstrip().startswith("|"):
            kind = "row"
        piece = (start + text_start, end)
        if open_block and kind == "paragraph":
            ranges[-1][1].append(piece)
        else:
            ranges.append((kind, [piece]))
        open_block = kind in ("paragraph", "item")
    return ranges


def _target(text: str) -> str:
    """The address in `address "title"` or `<address>`."""
    text = text.strip()
    if text.startswith("<") and ">" in text:
        return text[1 : text.index(">")]
    return text.split()[0] if text else ""


def _hide_inline(start: int, end: int, mask: _Mask, code, links) -> None:
    source = mask.source
    runs = [run for run in TICKS.finditer(source, start, end) if mask.chars[run.start()] == "`"]
    following: dict[int, int] = {}
    closing = [0] * len(runs)
    for index in range(len(runs) - 1, -1, -1):
        length = len(runs[index][0])
        closing[index] = following.get(length, 0)
        following[length] = index
    index = 0
    while index < len(runs):
        run, match = runs[index], closing[index]
        if match and source[run.start() - 1 : run.start()] != "\\":
            stop = runs[match]
            code.append((run.start(), " ".join(source[run.end() : stop.start()].split())))
            mask.hide(run.start(), stop.end(), CODE)
            index = match
        index += 1

    def visible() -> str:
        return "".join(mask.chars[start:end])

    position, text = 0, visible()
    lower, unclosed = text.lower(), set()
    while (tag := RAW_TAG.search(text, position)) is not None:
        name = tag[1].lower()
        stop = -1 if name in unclosed else lower.find(f"</{name}>", tag.end())
        if stop < 0:
            unclosed.add(name)
        position = stop if stop >= 0 else tag.end()
        if stop >= 0:
            code.append((start + tag.start(), " ".join(text[tag.end() : stop].split())))
            mask.hide(start + tag.start(), start + stop, CODE)
    position, text = 0, visible()
    while (opening := text.find("<!--", position)) >= 0:
        stop = text.find("-->", opening + 4)
        position = stop + 3 if stop >= 0 else len(text)
        mask.hide(start + opening, start + position)
    for match in LINK_TARGET.finditer(visible()):
        links.append((start + match.start(), _target(match[0][1:-1])))
        mask.hide(start + match.start(), start + match.end(), TARGET)
    for match in URL.finditer(visible()):
        address = match[0].rstrip(".,;:!?*_")
        while address.endswith((")", "]")) and address.count(address[-1]) > address.count(
            "(" if address[-1] == ")" else "["
        ):
            address = address[:-1].rstrip(".,;:!?*_")
        links.append((start + match.start(), address))
        mask.hide(start + match.start(), start + match.start() + len(address), CODE)
    for pattern, sign in ((EMAIL, CODE), (SHORTCODE, CODE), (FOOTNOTE, " "), (TAG, " ")):
        for match in pattern.finditer(visible()):
            mask.hide(start + match.start(), start + match.end(), sign)


def _squeeze(text: str, pieces, *, keep_marks: bool) -> tuple[str, tuple[int, ...]]:
    """Join the lines of a block with single spaces and remember where each character came from."""
    chars: list[str] = []
    offsets: list[int] = []
    for start, end in pieces:
        for index in range(start, end + 1):
            char = text[index] if index < end else " "
            if char.isspace():
                if chars and chars[-1] != " ":
                    chars.append(" ")
                    offsets.append(index)
                continue
            if not keep_marks:
                if char in "*[]" + TARGET:
                    continue
                if char == "_" and not (
                    text[index - 1 : index].isalnum() and text[index + 1 : index + 2].isalnum()
                ):
                    continue
            chars.append("'" if char == "’" else char)
            offsets.append(index)
    while chars and chars[-1] == " ":
        chars.pop()
        offsets.pop()
    return "".join(chars), tuple(offsets)
