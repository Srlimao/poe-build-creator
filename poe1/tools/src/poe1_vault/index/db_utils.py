"""Shared SQLite connection and CLI formatting helpers for poe-query."""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.table import Table

from poe1_vault.paths import INDEX_DB_PATH

console = Console()


def get_conn(db_path: Path = INDEX_DB_PATH) -> sqlite3.Connection:
    """Open read-only SQLite connection with Row factory."""
    if not db_path.is_file():
        typer.echo(f"Error: SQLite index not found at {db_path}. Run `poe-sync` first.", err=True)
        raise typer.Exit(code=1)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def fts_query(raw: str) -> str:
    """Convert user search string into safe FTS5 prefix query."""
    tokens = re.findall(r"[A-Za-z0-9_']+", raw.strip())
    if not tokens:
        return '""'
    return " AND ".join(f'"{t}"*' for t in tokens)


def emit_output(data: Any, as_json: bool, title: str, columns: list[str], rows: list[list[str]]) -> None:
    """Print JSON or formatted Rich table output."""
    if as_json:
        typer.echo(json.dumps(data, indent=2))
        return
    table = Table(title=title, show_lines=False)
    for col in columns:
        table.add_column(col)
    for row in rows:
        table.add_row(*row)
    console.print(table)
