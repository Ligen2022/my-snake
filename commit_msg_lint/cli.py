"""argparse CLI for commit message linting."""

from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional, Sequence, TextIO, Tuple

from .checker import CheckResult, check_message


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="commit-msg-lint",
        description=(
            "Lint commit messages against a Conventional Commits subset "
            "(feat|fix|docs|chore|refactor|test)."
        ),
    )
    parser.add_argument(
        "message",
        nargs="?",
        help=(
            "single commit message; use '-' to read stdin; "
            "if the value is an existing file path, treat it as a batch file"
        ),
    )
    parser.add_argument(
        "-f",
        "--file",
        dest="file",
        metavar="PATH",
        help="batch mode: read messages from PATH (one per line)",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        mode, items = _resolve_input(args.message, args.file)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if not items:
        print(
            "error: no commit message provided "
            "(pass a message, -f FILE, or pipe stdin)",
            file=sys.stderr,
        )
        return 1

    if mode == "single":
        return _report_single(items[0][1], sys.stderr)

    failed = False
    for line_no, text in items:
        result = check_message(text)
        if result.ok:
            continue
        failed = True
        _print_failure(result, sys.stderr, line_no=line_no)
    return 1 if failed else 0


def _resolve_input(
    message_arg: Optional[str],
    file_arg: Optional[str],
) -> Tuple[str, List[Tuple[int, str]]]:
    """
    Return (mode, items) where mode is 'single' or 'batch'.
    items: list of (1-based source line number, message text); empty lines skipped.
    """
    if file_arg is not None:
        with open(file_arg, "r", encoding="utf-8") as fh:
            return "batch", _lines_from_stream(fh)

    if message_arg is None:
        if sys.stdin.isatty():
            return "single", []
        items = _lines_from_stream(sys.stdin)
        mode = "single" if len(items) <= 1 else "batch"
        return mode, items

    if message_arg == "-":
        items = _lines_from_stream(sys.stdin)
        mode = "single" if len(items) <= 1 else "batch"
        return mode, items

    if os.path.isfile(message_arg):
        with open(message_arg, "r", encoding="utf-8") as fh:
            return "batch", _lines_from_stream(fh)

    return "single", [(1, message_arg)]


def _lines_from_stream(stream: TextIO) -> List[Tuple[int, str]]:
    items: List[Tuple[int, str]] = []
    for idx, line in enumerate(stream, start=1):
        text = line.rstrip("\n").rstrip("\r")
        if text.strip() == "":
            continue
        items.append((idx, text))
    return items


def _report_single(message: str, err: TextIO) -> int:
    result = check_message(message)
    if result.ok:
        return 0
    _print_failure(result, err, line_no=None)
    return 1


def _print_failure(
    result: CheckResult,
    err: TextIO,
    line_no: Optional[int],
) -> None:
    prefix = f"line {line_no}: " if line_no is not None else ""
    for msg in result.errors:
        print(f"{prefix}error: {msg}", file=err)
    if result.suggestion:
        print(f"{prefix}suggestion: {result.suggestion}", file=err)


if __name__ == "__main__":
    sys.exit(main())
