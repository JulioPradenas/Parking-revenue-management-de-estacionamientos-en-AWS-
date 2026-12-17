"""Minimal CLI for the parking MVP."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from dataclasses import asdict, fields
from pathlib import Path

from parking_mvp.config import Settings, load_settings


def format_status(settings: Settings) -> str:
    values = asdict(settings)
    return "\n".join(f"{field.name}={values[field.name]}" for field in fields(settings))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="parking_mvp.cli")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("status", help="print non-secret configuration")
    ingest_parser = subparsers.add_parser(
        "ingest", help="download Socrata sample and write local Parquet aggregates"
    )
    ingest_parser.add_argument(
        "--output-dir", type=Path, default=Path("data"), help="local data directory"
    )
    ingest_parser.add_argument(
        "--upload", action="store_true", help="upload outputs to S3 if S3_BUCKET is set"
    )
    args = parser.parse_args(argv)

    if args.command == "status":
        print(format_status(load_settings()))
    elif args.command == "ingest":
        from parking_mvp.pipeline import run_ingest

        summary = run_ingest(
            load_settings(),
            output_dir=args.output_dir,
            upload=args.upload,
        )
        print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
