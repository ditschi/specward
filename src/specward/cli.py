"""Command-line entry point."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from specward import __version__, summary, trace


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="specward",
        description="Gates that keep AI coding agents inside a spec-driven workflow.",
    )
    parser.add_argument("--version", action="version", version=f"specward {__version__}")
    commands = parser.add_subparsers(dest="command")

    check_p = commands.add_parser("check", help="check specs against trace.lock")
    check_p.add_argument("--base", metavar="REF", help="PR mode: everything must be accepted")
    check_p.add_argument(
        "--junit",
        type=Path,
        metavar="PATH",
        help="JUnit report or directory of reports: accepted scenarios need passing tests",
    )
    check_p.add_argument(
        "--summary", type=Path, metavar="FILE", help="append a PR summary (needs --base)"
    )

    accept_p = commands.add_parser("accept", help="accept a change's scenarios (human only)")
    accept_p.add_argument("change_id")
    for sub in (check_p, accept_p):
        sub.add_argument("--root", type=Path, help="repository root (default: cwd)")
    return parser


def _printable(text: str) -> str:
    """Show undecodable file-name bytes (kept by `surrogateescape`) instead of crashing."""
    return text.encode("utf-8", "backslashreplace").decode("utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    root = (args.root or Path.cwd()).absolute()
    if args.command == "accept":
        return trace.accept(
            root, args.change_id, stdin_isatty=sys.stdin.isatty(), env=os.environ, input_fn=input
        )
    try:
        if args.summary is not None and args.base is None:
            raise trace.UsageError("--summary needs --base")
        result = trace.check(root, args.base, args.junit)
        if args.summary is not None:
            summary.write(root, args.base, args.summary)
    except trace.UsageError as exc:
        print(_printable(f"specward: error: {exc}"), file=sys.stderr)
        return 2
    print(_printable("\n".join(result.lines())))
    return result.code
