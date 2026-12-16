"""Query commands for PoE2 crafting (essences, liquid emotions, augments, anoints) and world data."""

from __future__ import annotations

import json
from typing import Any

import typer

from poe2_vault.index.db_utils import emit_output, fts_query, get_conn
from poe2_vault.index.patch_overlay import attach_patch_notes, fetch_added_patch_entities, norm_key

crafting_app = typer.Typer(name="crafting", help="Search PoE2 essences, liquid emotions, runes/soul cores, and anoints.")
world_app = typer.Typer(name="world", help="Search PoE2 bosses, quest rewards, minions, spectres, and world areas.")


@crafting_app.command("essences")
def query_essences(
    query: str = typer.Argument("", help="Essence name or stat filter."),
    limit: int = typer.Option(25, "--limit"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Search PoE2 essences."""
    conn = get_conn()
    try:
        rows_db = conn.execute(
            "SELECT id, name, tier, essence_type, data_json FROM essences WHERE lower(name) LIKE ? OR lower(data_json) LIKE ? ORDER BY tier DESC LIMIT ?",
            (f"%{query.lower()}%", f"%{query.lower()}%", limit),
        ).fetchall()
        items = [{"id": r["id"], "name": r["name"], "tier": r["tier"], "type": r["essence_type"], **json.loads(r["data_json"])} for r in rows_db]
    finally:
        conn.close()
    rows = [[it["name"], str(it.get("tier", 0)), str(it.get("type", "")), ", ".join(list((it.get("mods") or {}).keys())[:3])] for it in items]
    emit_output(items, as_json, f"Essences matching '{query}'", ["Name", "Tier", "Type", "Sample Item Classes"], rows)


@crafting_app.command("emotions")
def query_emotions(
    query: str = typer.Argument("", help="Liquid Emotion name or jewel mod filter."),
    limit: int = typer.Option(25, "--limit"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Search PoE2 Liquid / Distilled Emotions."""
    conn = get_conn()
    try:
        rows_db = conn.execute(
            "SELECT id, name, tier_level, radius_jewel, data_json FROM liquid_emotions WHERE lower(name) LIKE ? OR lower(data_json) LIKE ? ORDER BY tier_level ASC LIMIT ?",
            (f"%{query.lower()}%", f"%{query.lower()}%", limit),
        ).fetchall()
        items = [{"id": r["id"], **json.loads(r["data_json"])} for r in rows_db]
    finally:
        conn.close()
    rows = [[it["name"], str(it.get("tierLevel", 0)), str(bool(it.get("radiusJewel"))), json.dumps(it.get("mods", {}))[:55]] for it in items]
    emit_output(items, as_json, f"Liquid Emotions matching '{query}'", ["Name", "TierLvl", "Radius", "Mods"], rows)


@crafting_app.command("augments")
def query_augments(
    query: str = typer.Argument(..., help="Rune/Soul Core name, slot, or mod text."),
    slot: str | None = typer.Option(None, "--slot", help="Filter by target slot (e.g. body armour, weapon, boots)."),
    limit: int = typer.Option(25, "--limit"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Search PoE2 Runes, Soul Cores, and socket augments."""
    conn = get_conn()
    try:
        sql = "SELECT a.data_json FROM augments a JOIN augments_fts f ON f.rowid = a.id WHERE augments_fts MATCH ?"
        params: list[Any] = [fts_query(query)]
        if slot:
            sql += " AND lower(a.slot) LIKE ?"
            params.append(f"%{slot.lower()}%")
        sql += " LIMIT ?"
        params.append(limit)
        items = [json.loads(r["data_json"]) for r in conn.execute(sql, params).fetchall()]
        attach_patch_notes(conn, "augment", items, name_field="item_name")
        if len(items) < limit and not slot:
            seen = {norm_key(it["item_name"]) for it in items}
            for stub in fetch_added_patch_entities(conn, "item", query, limit - len(items)):
                if norm_key(stub["name"]) not in seen:
                    items.append({
                        "item_name": stub["name"],
                        "slot": "socketable",
                        "augment_type": "1.0.0 NEW",
                        "text": stub["patch_notes_1_0"][0]["summary"],
                        "source": stub["source"],
                        "patch_status": stub["patch_status"],
                        "patch_notes_1_0": stub["patch_notes_1_0"],
                    })
                    seen.add(norm_key(stub["name"]))
    finally:
        conn.close()
    rows = [
        [
            f"{it['item_name']} [1.0 {it['patch_notes_1_0'][0]['change_type']}]" if it.get("patch_notes_1_0") else it["item_name"],
            it["slot"],
            it["augment_type"],
            it["text"][:60],
        ]
        for it in items
    ]
    emit_output(items, as_json, f"Augments matching '{query}'", ["Item", "Slot", "Type", "Mod"], rows)


@crafting_app.command("anoints")
def query_anoints(
    query: str = typer.Argument(..., help="Notable name, stat, or Liquid Emotion name."),
    limit: int = typer.Option(25, "--limit"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Search passive notable Liquid Emotion anoint recipes."""
    conn = get_conn()
    try:
        rows_db = conn.execute(
            "SELECT node_id, name, emotions_json, stats_text FROM anoints WHERE lower(name) LIKE ? OR lower(emotions_json) LIKE ? OR lower(stats_text) LIKE ? LIMIT ?",
            (f"%{query.lower()}%", f"%{query.lower()}%", f"%{query.lower()}%", limit),
        ).fetchall()
        items = [
            {"node_id": r["node_id"], "name": r["name"], "emotions": json.loads(r["emotions_json"]), "stats": r["stats_text"]}
            for r in rows_db
        ]
    finally:
        conn.close()
    rows = [[it["node_id"], it["name"], ", ".join(it["emotions"]), it["stats"][:55]] for it in items]
    emit_output(items, as_json, f"Anoints matching '{query}'", ["Node ID", "Notable", "Emotions", "Stats"], rows)


def _query_world_kind(kind: str, query: str, limit: int, as_json: bool) -> None:
    conn = get_conn()
    try:
        rows_db = conn.execute(
            "SELECT id, name, data_json FROM world_entities WHERE kind = ? AND (lower(name) LIKE ? OR lower(id) LIKE ?) LIMIT ?",
            (kind, f"%{query.lower()}%", f"%{query.lower()}%", limit),
        ).fetchall()
        items = [{"id": r["id"], "name": r["name"], **json.loads(r["data_json"])} for r in rows_db]
        if kind == "quest":
            attach_patch_notes(conn, "quest", items, name_field="Info")
    finally:
        conn.close()
    rows = [
        [
            it["id"],
            f"{it['name']} [1.0 {it['patch_notes_1_0'][0]['change_type']}]" if it.get("patch_notes_1_0") else it["name"],
            json.dumps({k: v for k, v in it.items() if k not in {"id", "name", "patch_notes_1_0"}})[:65],
        ]
        for it in items
    ]
    emit_output(items, as_json, f"{kind.title()} matching '{query}'", ["ID", "Name", "Details"], rows)


@world_app.command("bosses")
def world_bosses(query: str = typer.Argument(""), limit: int = typer.Option(30, "--limit"), as_json: bool = typer.Option(False, "--json")) -> None:
    """Search PoB2 boss entries."""
    _query_world_kind("boss", query, limit, as_json)


@world_app.command("quests")
def world_quests(query: str = typer.Argument(""), limit: int = typer.Option(30, "--limit"), as_json: bool = typer.Option(False, "--json")) -> None:
    """Search PoE2 permanent campaign Quest Reward bonuses."""
    _query_world_kind("quest", query, limit, as_json)


@world_app.command("minions")
def world_minions(query: str = typer.Argument(""), limit: int = typer.Option(30, "--limit"), as_json: bool = typer.Option(False, "--json")) -> None:
    """Search PoE2 player minion base stats."""
    _query_world_kind("minion", query, limit, as_json)


@world_app.command("spectres")
def world_spectres(query: str = typer.Argument(""), limit: int = typer.Option(30, "--limit"), as_json: bool = typer.Option(False, "--json")) -> None:
    """Search PoE2 Spectre monsters."""
    _query_world_kind("spectre", query, limit, as_json)


@world_app.command("areas")
def world_areas(query: str = typer.Argument(""), limit: int = typer.Option(30, "--limit"), as_json: bool = typer.Option(False, "--json")) -> None:
    """Search PoE2 World Areas."""
    _query_world_kind("area", query, limit, as_json)


def register_world_commands(app: typer.Typer) -> None:
    """Attach `crafting` and `world` command groups to poe2-query."""
    app.add_typer(crafting_app, name="crafting")
    app.add_typer(world_app, name="world")
