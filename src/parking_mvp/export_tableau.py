"""Export gold DataFrames to UTF-8 CSV for Tableau Public."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

import pandas as pd

DEFAULT_EXPORT_DIR = Path("exports") / "tableau"


def export_tableau(df: pd.DataFrame, out_dir: Path, name: str) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.csv"
    df.to_csv(path, index=False, encoding="utf-8")
    return path


def export_tables(
    tables: Mapping[str, pd.DataFrame],
    out_dir: Path = DEFAULT_EXPORT_DIR,
) -> list[Path]:
    return [export_tableau(df, out_dir, name) for name, df in tables.items()]
