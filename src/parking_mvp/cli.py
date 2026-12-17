"""Minimal CLI for the parking MVP."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import asdict, fields

from parking_mvp.config import Settings, load_settings


def format_status(settings: Settings) -> str:
    values = asdict(settings)
    return "\n".join(f"{field.name}={values[field.name]}" for field in fields(settings))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="parking_mvp.cli")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("status", help="print non-secret configuration")
    args = parser.parse_args(argv)

    if args.command == "status":
        print(format_status(load_settings()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
