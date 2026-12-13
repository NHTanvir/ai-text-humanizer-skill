"""Command line: lint, diff and patterns. Exit codes: 0 clean, 1 findings, 2 wrong use or unreadable input."""

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .claims import compare
from .lint import describe, lint_text, load_patterns, reference

SUFFIXES = (".md", ".mdx", ".markdown")
SKIP = ("node_modules", "vendor", "__pycache__")
COMMANDS = ("lint", "diff", "patterns")


class InputError(Exception):
    pass


def read(path: str) -> str:
    try:
        data = sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes()
        return data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeDecodeError:
        raise InputError(f"{path}: not a UTF-8 text file") from None
    except OSError as error:
        raise InputError(f"{path}: {error.strerror or error}") from None


def collect(paths: list[str]) -> list[str]:
    """Files as given, plus the Markdown files in folders. Hidden folders and node_modules are skipped."""
    files: list[str] = []
    for path in paths:
        if not os.path.isdir(path):
            files.append(path)
            continue
        found = []
        for folder, folders, names in os.walk(path):
            folders[:] = [name for name in folders if not name.startswith(".") and name not in SKIP]
            found += [os.path.join(folder, name) for name in names if name.lower().endswith(SUFFIXES)]
        if not found:
            raise InputError(f"{path}: no Markdown files in this folder")
        files += sorted(found)
    return list(dict.fromkeys(files))


def run_lint(args: argparse.Namespace) -> int:
    unknown = set(args.ignore) - {pattern.id for pattern in load_patterns()}
    if unknown:
        raise InputError(f"unknown pattern: {', '.join(sorted(unknown))}. Run `patterns` for the list")
    results = []
    for path in collect(args.paths):
        mdx = path.lower().endswith(".mdx")
        findings = lint_text(read(path), ignore=frozenset(args.ignore), mdx=mdx)
        results.append(("stdin" if path == "-" else path, findings))
    total = sum(len(findings) for _, findings in results)
    if args.format == "json":
        files = [
            {"path": path, "findings": [found.as_dict() for found in findings]} for path, findings in results
        ]
        print(json.dumps({"files": files, "total": total}, indent=2, ensure_ascii=False))
        return int(total > 0)
    for path, findings in results:
        for found in findings:
            if args.format == "github":
                text = _escape(f'"{found.match}" - {found.fix}')
                place = f"file={_escape(path, True)},line={found.line},col={found.column}"
                print(f"::warning {place},title={found.pattern}::{text}")
            else:
                print(f'{path}:{found.line}:{found.column}: {found.pattern}: "{found.match}"')
    if args.format == "text":
        with_findings = sum(bool(findings) for _, findings in results)
        where = f"{with_findings} of " if total else ""
        print(f"{_count(total, 'finding')} in {where}{_count(len(results), 'file')}")
        if total:
            print("Run the `patterns` command with the pattern names to see why and how to fix them.")
    return int(total > 0)


def run_diff(args: argparse.Namespace) -> int:
    if args.before == args.after == "-":
        raise InputError("only one of the two files can be - (standard input)")
    changes = compare(read(args.before), read(args.after))
    if args.format == "json":
        print(
            json.dumps(
                {"changes": [c.as_dict() for c in changes], "total": len(changes)},
                indent=2,
                ensure_ascii=False,
            )
        )
        return int(bool(changes))
    for change in changes:
        path = args.before if change.change == "lost" else args.after
        value = " ".join(change.value.split())
        print(
            f"{path}:{change.line}: {change.change} {change.kind}: {value if len(value) <= 80 else value[:77] + '...'}"
        )
    lost = sum(change.change == "lost" for change in changes)
    print(f"{lost} lost, {len(changes) - lost} added")
    return int(bool(changes))


def run_patterns(args: argparse.Namespace) -> int:
    if args.markdown:
        print(reference(), end="")
        return 0
    patterns = {pattern.id: pattern for pattern in load_patterns()}
    if unknown := [name for name in args.names if name not in patterns]:
        raise InputError(f"unknown pattern: {', '.join(unknown)}")
    if args.names:
        print("\n".join(describe(patterns[name]) for name in args.names), end="")
        return 0
    for pattern in patterns.values():
        print(f"{pattern.id:<24} {'weak  ' if pattern.weak_alone else 'strong'} {pattern.group}")
    return 0


def _escape(text: str, is_property: bool = False) -> str:
    text = text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    return text.replace(":", "%3A").replace(",", "%2C") if is_property else text


def _count(number: int, noun: str) -> str:
    return f"{number} {noun}{'' if number == 1 else 's'}"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="humanizer-lint",
        description="Find signs of AI writing in Markdown, and check that a rewrite kept the facts.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True, metavar="{lint,diff,patterns}")
    lint = commands.add_parser("lint", help="check files and folders (the default command)")
    lint.add_argument("paths", nargs="+", metavar="PATH", help="file, folder or - for standard input")
    lint.add_argument("--format", choices=("text", "json", "github"), default="text")
    lint.add_argument(
        "--ignore", action="append", default=[], metavar="PATTERN", help="skip a pattern; repeat for more"
    )
    lint.set_defaults(run=run_lint)
    diff = commands.add_parser("diff", help="list facts that were lost or added between two versions")
    diff.add_argument("before")
    diff.add_argument("after")
    diff.add_argument("--format", choices=("text", "json"), default="text")
    diff.set_defaults(run=run_diff)
    patterns = commands.add_parser("patterns", help="list the patterns, or explain some of them")
    patterns.add_argument("names", nargs="*", metavar="PATTERN")
    patterns.add_argument("--markdown", action="store_true", help="print the whole reference file")
    patterns.set_defaults(run=run_patterns)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0] not in (*COMMANDS, "-h", "--help", "--version"):
        arguments.insert(0, "lint")
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(arguments)
    try:
        return args.run(args)
    except InputError as error:
        print(f"humanizer-lint: {error}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 1
