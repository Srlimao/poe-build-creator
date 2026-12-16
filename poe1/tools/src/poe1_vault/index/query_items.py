"""Query commands for PoE1 unique items and item bases."""

from __future__ import annotations

import json
from typing import Any

import typer

from poe1_vault.index.db_utils import emit_output, fts_query, get_conn


def register_item_commands(app: typer.Typer) -> None:
    """Attach `unique` and `base` subcommands to poe-query."""

    @app.command("unique")
    def query_unique(
        query: str = typer.Argument(..., help="Unique item name or mod search text."),
        slot: str | None = typer.Option(None, "--slot", help="Filter by slot (e.g. amulet, body, ring)."),
        tag: str | None = typer.Option(None, "--tag", help="Filter by mod tag (e.g. life, fire, speed)."),
        limit: int = typer.Option(15, "--limit", help="Maximum results."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """Search PoE1 unique items."""
        conn = get_conn()
        try:
            sql = """
                SELECT u.data_json FROM uniques u
                JOIN uniques_fts f ON f.rowid = u.id
                WHERE uniques_fts MATCH ?
            """
            params: list[Any] = [fts_query(query)]
            if slot:
                sql += " AND u.slot LIKE ?"
                params.append(f"%{slot.lower()}%")
            if tag:
                sql += " AND u.tags_json LIKE ?"
                params.append(f'%"{tag.lower()}"%')
            sql += " LIMIT ?"
            params.append(limit)
            items = [json.loads(r["data_json"]) for r in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()

        rows = [
            [it["name"], it["base_type"], it["slot"], str(it.get("requires_level", 0)), ", ".join(it.get("explicits", [])[:2])]
            for it in items
        ]
        emit_output(items, as_json, f"Uniques matching '{query}'", ["Name", "Base", "Slot", "Lvl", "Sample Mods"], rows)

    @app.command("base")
    def query_base(
        query: str = typer.Argument(..., help="Base item name, class, or tag."),
        slot: str | None = typer.Option(None, "--slot", help="Filter by slot (e.g. body, sword, ring)."),
        tag: str | None = typer.Option(None, "--tag", help="Filter by tag."),
        min_level: int = typer.Option(0, "--min-level", help="Minimum drop level."),
        limit: int = typer.Option(20, "--limit", help="Maximum results."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """Search PoE1 item bases."""
        conn = get_conn()
        try:
            sql = """
                SELECT b.data_json FROM bases b
                JOIN bases_fts f ON f.rowid = b.id
                WHERE bases_fts MATCH ? AND b.drop_level >= ?
            """
            params: list[Any] = [fts_query(query), min_level]
            if slot:
                sql += " AND b.slot LIKE ?"
                params.append(f"%{slot.lower()}%")
            if tag:
                sql += " AND b.tags_json LIKE ?"
                params.append(f'%"{tag.lower()}"%')
            sql += " ORDER BY b.drop_level DESC LIMIT ?"
            params.append(limit)
            items = [json.loads(r["data_json"]) for r in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()

        rows = [
            [it["name"], it["slot"], it.get("item_class", ""), str(it.get("drop_level", 1)), ", ".join(it.get("tags", [])[:4])]
            for it in items
        ]
        emit_output(items, as_json, f"Bases matching '{query}'", ["Name", "Slot", "Class", "Drop Lvl", "Tags"], rows)
