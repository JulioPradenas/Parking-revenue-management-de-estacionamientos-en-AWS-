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
    load_parser = subparsers.add_parser(
        "load-bigquery", help="load local raw Parquet into BigQuery Sandbox bronze datasets"
    )
    load_parser.add_argument("--project", default=None, help="BigQuery project id")
    load_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    load_parser.add_argument("--location", default=None, help="BigQuery location (default US)")
    export_parser = subparsers.add_parser(
        "export-tableau", help="export gold datasets from BigQuery to CSV for Tableau Public"
    )
    export_parser.add_argument("--project", default=None, help="BigQuery project id")
    export_parser.add_argument(
        "--out-dir", type=Path, default=Path("exports") / "tableau"
    )
    analytics_parser = subparsers.add_parser(
        "analytics",
        help="build forecast and price scenarios locally and load them to gold_parking",
    )
    analytics_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    analytics_parser.add_argument(
        "--export-dir", type=Path, default=Path("exports") / "tableau"
    )
    analytics_parser.add_argument("--project", default=None, help="BigQuery project id")
    analytics_parser.add_argument("--location", default=None, help="BigQuery location")
    analytics_parser.add_argument("--holdout-days", type=int, default=14)
    analytics_parser.add_argument("--seed", type=int, default=42)
    analytics_parser.add_argument("--elasticity", type=float, default=0.5)
    analytics_parser.add_argument("--base-price", type=float, default=3.0)
    redshift_parser = subparsers.add_parser(
        "load-redshift",
        help="upload local raw Parquet to S3 and COPY into Redshift bronze tables",
    )
    redshift_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    ask_parser = subparsers.add_parser(
        "ask", help="ask Gemini a question over gold_parking with read-only SQL guardrails"
    )
    ask_parser.add_argument("question", nargs="+")
    ask_parser.add_argument("--project", default=None, help="BigQuery project id")
    args = parser.parse_args(argv)

    settings = load_settings()
    if args.command == "status":
        print(format_status(settings))
    elif args.command == "ingest":
        from parking_mvp.pipeline import run_ingest

        summary = run_ingest(
            settings,
            output_dir=args.output_dir,
            upload=args.upload,
        )
        print(json.dumps(summary, indent=2))
    elif args.command == "load-bigquery":
        from parking_mvp.bigquery_store import load_local_tables

        project = args.project or settings.bigquery_project
        if not project:
            raise SystemExit("Set BIGQUERY_PROJECT in .env or pass --project")
        location = args.location or settings.bigquery_location
        summary = load_local_tables(
            data_dir=args.data_dir,
            project=project,
            location=location,
        )
        print(json.dumps(summary, indent=2))
    elif args.command == "export-tableau":
        from parking_mvp.bigquery_store import export_gold_tables

        project = args.project or settings.bigquery_project
        if not project:
            raise SystemExit("Set BIGQUERY_PROJECT in .env or pass --project")
        paths = export_gold_tables(project=project, out_dir=args.out_dir)
        print(json.dumps([str(path) for path in paths], indent=2))
    elif args.command == "analytics":
        from parking_mvp.analytics import run_analytics

        project = args.project or settings.bigquery_project
        location = args.location or settings.bigquery_location
        summary = run_analytics(
            data_dir=args.data_dir,
            export_dir=args.export_dir,
            project=project,
            location=location,
            holdout_days=args.holdout_days,
            seed=args.seed,
            elasticity=args.elasticity,
            base_price=args.base_price,
        )
        print(json.dumps(summary, indent=2, default=str))
    elif args.command == "load-redshift":
        from parking_mvp.aws_load import load_local_tables_to_redshift

        summary = load_local_tables_to_redshift(settings, data_dir=args.data_dir)
        print(json.dumps(summary, indent=2))
    elif args.command == "ask":
        from parking_mvp.ai_service import answer_question
        from parking_mvp.config import load_dotenv_into_environ

        load_dotenv_into_environ()
        project = args.project or settings.bigquery_project
        result = answer_question(" ".join(args.question), project=project or "")
        print("SQL:")
        print(result["sql"])
        print(f"\nFilas: {result['row_count']}")
        print(json.dumps(result["rows"][:50], indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
