"""Query commands for PoE1 mods and item mod legality validation."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

import typer

from poe1_vault.index.db_utils import emit_output, fts_query, get_conn

mod_app = typer.Typer(name="mod", help="Search mods and validate item mod legality.")


def _resolve_base(conn: sqlite3.Connection, base_name: str, influence: list[str] | None = None) -> tuple[dict[str, Any] | None, set[str]]:
    row = conn.execute("SELECT data_json FROM bases WHERE lower(name) = lower(?)", (base_name.strip(),)).fetchone()
    if not row:
        return None, set()
    base = json.loads(row["data_json"])
    tags = set(base.get("tags", []))
    inf_map = base.get("influence_tags") or {}
    for inf in influence or []:
        inf_key = inf.lower().strip()
        if inf_key in inf_map:
            tags.add(inf_map[inf_key])
    return base, tags


def _eval_spawn_weight(mod: dict[str, Any], base: dict[str, Any] | None, tags: set[str]) -> tuple[bool, int]:
    pool = mod.get("pool", "")
    if base:
        if pool == "abyss_jewel" and "abyss_jewel" not in tags:
            return False, 0
        if pool == "jewel" and "jewel" not in tags:
            return False, 0
        if pool == "cluster_jewel" and "expansion_jewel_large" not in tags and "expansion_jewel_medium" not in tags and "expansion_jewel_small" not in tags:
            return False, 0
        if pool == "flask" and "flask" not in tags:
            return False, 0
        if pool == "tincture" and "tincture" not in tags:
            return False, 0
        if pool in {"explicit", "delve", "veiled"} and (tags & {"flask", "tincture", "jewel", "abyss_jewel"}):
            return False, 0
    allowed_types = mod.get("allowed_types") or []
    if pool == "master_bench" and allowed_types and base:
        if base.get("type") in allowed_types or base.get("item_class") in allowed_types:
            return True, 100
        return False, 0

    weights = mod.get("weights") or []
    if not weights:
        return pool in {"corrupted", "synthesis", "eldritch"}, 0
    for w in weights:
        if w["tag"] in tags or w["tag"] == "default":
            return w["weight"] > 0, int(w["weight"])
    return False, 0


@mod_app.command("search")
def search_mods(
    query: str = typer.Argument(..., help="Mod text, affix name, or mod group."),
    base: str | None = typer.Option(None, "--base", help="Filter to mods spawnable on this base item."),
    ilvl: int = typer.Option(100, "--ilvl", help="Maximum required item level."),
    mod_type: str | None = typer.Option(None, "--type", help="prefix, suffix, or pool (veiled, delve, eldritch, master_bench, flask, jewel)."),
    tag: str | None = typer.Option(None, "--tag", help="Filter by mod tag."),
    influence: list[str] | None = typer.Option(None, "--influence", help="Include influence tags (shaper, elder, crusader, etc.)."),
    limit: int = typer.Option(25, "--limit", help="Maximum results."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Search PoE1 mods with optional base-tag & ilvl filtering."""
    conn = get_conn()
    try:
        base_obj, base_tags = _resolve_base(conn, base, influence) if base else (None, set())
        if base and not base_obj:
            typer.echo(f"Error: Unknown base item '{base}'.", err=True)
            raise typer.Exit(code=1)

        sql = """
            SELECT m.data_json FROM mods m
            JOIN mods_fts f ON f.rowid = m.id
            WHERE mods_fts MATCH ? AND m.required_level <= ?
        """
        params: list[Any] = [fts_query(query), ilvl]
        if mod_type:
            mt = mod_type.lower()
            if mt in {"prefix", "suffix"}:
                sql += " AND m.generation_type = ?"
                params.append(mt)
            else:
                sql += " AND m.pool = ?"
                params.append(mt)
        if tag:
            sql += " AND m.mod_tags_json LIKE ?"
            params.append(f'%"{tag.lower()}"%')
        sql += " ORDER BY CASE WHEN m.pool = 'explicit' THEN 0 ELSE 1 END, m.required_level DESC LIMIT ?"
        params.append(max(limit * 25, 500) if base_obj else limit)

        candidates = [json.loads(r["data_json"]) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()

    results: list[dict[str, Any]] = []
    for m in candidates:
        if base_obj:
            ok, wt = _eval_spawn_weight(m, base_obj, base_tags)
            if not ok:
                continue
            m["matched_weight"] = wt
        results.append(m)
        if len(results) >= limit:
            break

    rows = [
        [m["id"], m.get("generation_type", ""), m["pool"], str(m.get("level", 1)), m.get("mod_group", ""), m["text"][:70]]
        for m in results
    ]
    emit_output(results, as_json, f"Mods matching '{query}'", ["ID", "Gen", "Pool", "iLvl", "Group", "Text"], rows)


@mod_app.command("check-item")
def check_item_mods(
    base: str = typer.Option(..., "--base", help="Exact base item name (e.g. 'Vaal Regalia')."),
    ilvl: int = typer.Option(84, "--ilvl", help="Item level."),
    mods: str = typer.Option(..., "--mods", help="Semicolon-separated mod strings to validate."),
    influence: list[str] | None = typer.Option(None, "--influence", help="Optional influences (shaper, elder, etc.)."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Validate mod legality (base tags, ilvl, 3P/3S caps, mod group exclusivity)."""
    conn = get_conn()
    try:
        base_obj, base_tags = _resolve_base(conn, base, influence)
        if not base_obj:
            typer.echo(f"Error: Unknown base item '{base}'.", err=True)
            raise typer.Exit(code=1)

        requested = [m.strip() for m in mods.split(";") if m.strip()]
        is_jewel = "jewel" in base_tags
        max_p = 2 if is_jewel else 3
        max_s = 2 if is_jewel else 3

        errors: list[str] = []
        matched: list[dict[str, Any]] = []
        prefixes: list[str] = []
        suffixes: list[str] = []
        seen_groups: dict[str, str] = {}

        for mod_text in requested:
            rows = conn.execute(
                "SELECT data_json FROM mods WHERE lower(text) = lower(?) OR id = ?",
                (mod_text, mod_text),
            ).fetchall()
            if not rows:
                rows = conn.execute(
                    "SELECT m.data_json FROM mods m JOIN mods_fts f ON f.rowid = m.id WHERE mods_fts MATCH ? LIMIT 25",
                    (fts_query(mod_text),),
                ).fetchall()

            parsed = [json.loads(r["data_json"]) for r in rows]
            legal_candidates = []
            for cand in parsed:
                ok_weight, wt = _eval_spawn_weight(cand, base_obj, base_tags)
                if ok_weight and int(cand.get("level") or 1) <= ilvl:
                    legal_candidates.append((wt, cand))

            if not parsed:
                errors.append(f"Unrecognized mod: '{mod_text}'")
                continue
            if not legal_candidates:
                sample = parsed[0]
                errors.append(
                    f"Illegal on '{base}' (ilvl {ilvl}): '{mod_text}' "
                    f"(min_ilvl={sample.get('level')}, group={sample.get('mod_group')})"
                )
                continue

            legal_candidates.sort(key=lambda pair: pair[0], reverse=True)
            chosen = legal_candidates[0][1]
            chosen["matched_weight"] = legal_candidates[0][0]
            matched.append(chosen)

            gen = chosen.get("generation_type", "")
            if gen == "prefix":
                prefixes.append(chosen["text"])
            elif gen == "suffix":
                suffixes.append(chosen["text"])

            for grp in chosen.get("groups") or ([chosen["mod_group"]] if chosen.get("mod_group") else []):
                if grp in seen_groups:
                    errors.append(f"Mod group conflict '{grp}': '{seen_groups[grp]}' vs '{chosen['text']}'")
                seen_groups[grp] = chosen["text"]
    finally:
        conn.close()

    if len(prefixes) > max_p:
        errors.append(f"Too many prefixes: {len(prefixes)} > {max_p}")
    if len(suffixes) > max_s:
        errors.append(f"Too many suffixes: {len(suffixes)} > {max_s}")

    report = {
        "legal": len(errors) == 0,
        "base": base_obj["name"],
        "ilvl": ilvl,
        "base_tags": sorted(base_tags),
        "prefix_count": len(prefixes),
        "suffix_count": len(suffixes),
        "prefixes": prefixes,
        "suffixes": suffixes,
        "errors": errors,
        "matched_mods": [{"id": m["id"], "pool": m["pool"], "type": m["generation_type"], "level": m["level"], "group": m["mod_group"], "weight": m.get("matched_weight", 0), "text": m["text"]} for m in matched],
    }
    rows = [[m["type"], m["pool"], str(m["level"]), m["group"], m["text"]] for m in report["matched_mods"]]
    emit_output(report, as_json, f"Mod Legality: {base} (ilvl {ilvl}) -> {'LEGAL' if report['legal'] else 'ILLEGAL'}", ["Gen", "Pool", "iLvl", "Group", "Text"], rows)


def register_mod_commands(app: typer.Typer) -> None:
    """Attach `mod` command group to poe-query."""
    app.add_typer(mod_app, name="mod")
