"""Query commands for PoE1 crafting (essences, fossils, bench, anoints) and world data."""

from __future__ import annotations

import json

import typer

from poe1_vault.index.db_utils import emit_output, get_conn

crafting_app = typer.Typer(name="crafting", help="Search essences, fossils, bench crafts, and oil anoints.")
world_app = typer.Typer(name="world", help="Search bosses, pantheons, bandits, minions, and spectres.")


@crafting_app.command("essences")
def query_essences(
    query: str = typer.Argument("", help="Essence name or stat filter."),
    limit: int = typer.Option(25, "--limit"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Search essences."""
    conn = get_conn()
    try:
        rows_db = conn.execute(
            "SELECT id, name, tier, data_json FROM essences WHERE lower(name) LIKE ? OR lower(data_json) LIKE ? ORDER BY tier DESC LIMIT ?",
            (f"%{query.lower()}%", f"%{query.lower()}%", limit),
        ).fetchall()
        items = [{"id": r["id"], "name": r["name"], "tier": r["tier"], **json.loads(r["data_json"])} for r in rows_db]
    finally:
        conn.close()
    rows = [[it["name"], str(it.get("tier", 0)), ", ".join(list((it.get("mods") or {}).keys())[:3])] for it in items]
    emit_output(items, as_json, f"Essences matching '{query}'", ["Name", "Tier", "Sample Item Classes"], rows)


@crafting_app.command("fossils")
def query_fossils(
    query: str = typer.Argument("", help="Fossil name or tag."),
    limit: int = typer.Option(25, "--limit"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Search fossils."""
    conn = get_conn()
    try:
        rows_db = conn.execute(
            "SELECT id, name, data_json FROM fossils WHERE lower(name) LIKE ? OR lower(data_json) LIKE ? LIMIT ?",
            (f"%{query.lower()}%", f"%{query.lower()}%", limit),
        ).fetchall()
        items = [{"id": r["id"], "name": r["name"], **json.loads(r["data_json"])} for r in rows_db]
    finally:
        conn.close()
    rows = [[it["name"], ", ".join(it.get("descriptions", [])[:1])[:60]] for it in items]
    emit_output(items, as_json, f"Fossils matching '{query}'", ["Name", "Description"], rows)


@crafting_app.command("bench")
def query_bench(
    query: str = typer.Argument(..., help="Bench craft mod or item class filter."),
    limit: int = typer.Option(25, "--limit"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Search crafting bench options."""
    conn = get_conn()
    try:
        rows_db = conn.execute(
            "SELECT data_json FROM crafting_bench WHERE lower(text) LIKE ? OR lower(data_json) LIKE ? LIMIT ?",
            (f"%{query.lower()}%", f"%{query.lower()}%", limit),
        ).fetchall()
        items = [json.loads(r["data_json"]) for r in rows_db]
    finally:
        conn.close()
    rows = [[str(it.get("mod_id", "")), str(it.get("craft_type", "")), ", ".join(it.get("item_classes", [])[:3])] for it in items]
    emit_output(items, as_json, f"Bench Crafts matching '{query}'", ["Mod ID", "Type", "Item Classes"], rows)


@crafting_app.command("anoints")
def query_anoints(
    query: str = typer.Argument(..., help="Notable name or oil name."),
    limit: int = typer.Option(25, "--limit"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Search passive notable oil anoint recipes."""
    conn = get_conn()
    try:
        rows_db = conn.execute(
            "SELECT node_id, name, oils_json, stats_text FROM anoints WHERE lower(name) LIKE ? OR lower(oils_json) LIKE ? OR lower(stats_text) LIKE ? LIMIT ?",
            (f"%{query.lower()}%", f"%{query.lower()}%", f"%{query.lower()}%", limit),
        ).fetchall()
        items = [
            {"node_id": r["node_id"], "name": r["name"], "oils": json.loads(r["oils_json"]), "stats": r["stats_text"]}
            for r in rows_db
        ]
    finally:
        conn.close()
    rows = [[it["node_id"], it["name"], ", ".join(it["oils"]), it["stats"][:55]] for it in items]
    emit_output(items, as_json, f"Anoints matching '{query}'", ["Node ID", "Notable", "Oils", "Stats"], rows)


def _query_world_kind(kind: str, query: str, limit: int, as_json: bool) -> None:
    conn = get_conn()
    try:
        rows_db = conn.execute(
            "SELECT id, name, data_json FROM world_entities WHERE kind = ? AND (lower(name) LIKE ? OR lower(id) LIKE ?) LIMIT ?",
            (kind, f"%{query.lower()}%", f"%{query.lower()}%", limit),
        ).fetchall()
        items = [{"id": r["id"], "name": r["name"], **json.loads(r["data_json"])} for r in rows_db]
    finally:
        conn.close()
    rows = [[it["id"], it["name"], json.dumps({k: v for k, v in it.items() if k not in {"id", "name"}})[:65]] for it in items]
    emit_output(items, as_json, f"{kind.title()} matching '{query}'", ["ID", "Name", "Details"], rows)


@world_app.command("bosses")
def world_bosses(query: str = typer.Argument(""), limit: int = typer.Option(30, "--limit"), as_json: bool = typer.Option(False, "--json")) -> None:
    """Search PoB boss entries."""
    _query_world_kind("boss", query, limit, as_json)


@world_app.command("pantheons")
def world_pantheons(query: str = typer.Argument(""), limit: int = typer.Option(30, "--limit"), as_json: bool = typer.Option(False, "--json")) -> None:
    """Search Pantheon souls."""
    _query_world_kind("pantheon", query, limit, as_json)


@world_app.command("bandits")
def world_bandits(query: str = typer.Argument(""), limit: int = typer.Option(10, "--limit"), as_json: bool = typer.Option(False, "--json")) -> None:
    """List Bandit quest choices and PoB modifiers."""
    _query_world_kind("bandit", query, limit, as_json)


@world_app.command("minions")
def world_minions(query: str = typer.Argument(""), limit: int = typer.Option(30, "--limit"), as_json: bool = typer.Option(False, "--json")) -> None:
    """Search player minion base stats."""
    _query_world_kind("minion", query, limit, as_json)


@world_app.command("spectres")
def world_spectres(query: str = typer.Argument(""), limit: int = typer.Option(30, "--limit"), as_json: bool = typer.Option(False, "--json")) -> None:
    """Search Raise Spectre monsters."""
    _query_world_kind("spectre", query, limit, as_json)


def register_world_commands(app: typer.Typer) -> None:
    """Attach `crafting` and `world` command groups to poe-query."""
    app.add_typer(crafting_app, name="crafting")
    app.add_typer(world_app, name="world")
