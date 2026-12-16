"""Overlay helpers linking 1.0.0 patch notes onto 0.5 PoE2 queries and builds."""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from poe2_vault.index.db_utils import fts_query
from poe2_vault.pob.inspector import inspect_pob_xml


def norm_key(name: str) -> str:
    """Canonical lowercase alphanumeric key matching patch_notes_extractor."""
    return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()


def _has_patch_tables(conn: sqlite3.Connection) -> bool:
    row = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='patch_notes'").fetchone()
    return row is not None


def _row_to_note(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "entry_id": row["entry_id"],
        "patch": row["patch"],
        "change_type": row["change_type"],
        "section": row["section"],
        "subsection": row["subsection"],
        "entity_name": row["entity_name"],
        "renamed_to": row["renamed_to"],
        "summary": row["summary"],
        "details": json.loads(row["details_json"]),
    }


def lookup_entity_patch_notes(
    conn: sqlite3.Connection, entity_kind: str, names: list[str]
) -> dict[str, list[dict[str, Any]]]:
    """Batch-fetch 1.0.0 patch notes keyed by canonical normalized entity name."""
    keys = list(dict.fromkeys(k for k in (norm_key(n) for n in names) if k))
    if not keys or not _has_patch_tables(conn):
        return {}
    ph = ",".join("?" for _ in keys)
    rows = conn.execute(
        f"""
        SELECT l.entity_key, p.entry_id, p.patch, p.change_type, p.section,
               p.subsection, p.entity_name, p.renamed_to, p.summary, p.details_json
        FROM patch_entity_links l
        JOIN patch_notes p ON p.id = l.patch_note_id
        WHERE l.entity_kind = ? AND l.entity_key IN ({ph})
        ORDER BY p.id
        """,
        [entity_kind, *keys],
    ).fetchall()
    out: dict[str, list[dict[str, Any]]] = {}
    seen: dict[str, set[str]] = {}
    for row in rows:
        k = row["entity_key"]
        eid = row["entry_id"]
        if eid in seen.setdefault(k, set()):
            continue
        seen[k].add(eid)
        out.setdefault(k, []).append(_row_to_note(row))
    return out


def attach_patch_notes(
    conn: sqlite3.Connection,
    entity_kind: str,
    items: list[dict[str, Any]],
    name_field: str = "name",
) -> None:
    """Attach `patch_notes_1_0` (and `removed_in_1_0`) onto matching items in-place."""
    names = [str(it.get(name_field, "")) for it in items if it.get(name_field)]
    notes_by_key = lookup_entity_patch_notes(conn, entity_kind, names)
    if not notes_by_key:
        return
    for it in items:
        k = norm_key(str(it.get(name_field, "")))
        notes = notes_by_key.get(k)
        if not notes:
            continue
        it["patch_notes_1_0"] = notes
        if any(n["change_type"] == "removed" for n in notes):
            it["removed_in_1_0"] = True


def fetch_added_patch_entities(
    conn: sqlite3.Connection, category: str, query: str, limit: int = 10
) -> list[dict[str, Any]]:
    """Fetch 1.0.0-only added entities not yet present in 0.5 PoB2/RePoE tables."""
    if limit <= 0 or not query.strip() or not _has_patch_tables(conn):
        return []
    rows = conn.execute(
        """
        SELECT p.entry_id, p.patch, p.change_type, p.section, p.subsection,
               p.entity_name, p.renamed_to, p.summary, p.details_json
        FROM patch_notes p
        JOIN patch_notes_fts f ON f.rowid = p.id
        WHERE p.category = ? AND p.change_type = 'added' AND p.entity_name != '' AND patch_notes_fts MATCH ?
        ORDER BY p.id
        LIMIT ?
        """,
        (category, fts_query(query), limit),
    ).fetchall()
    return [
        {
            "source": "patch_1.0.0_notes",
            "patch_status": "added_in_1.0.0_pending_pob2_datamine",
            "name": r["entity_name"],
            "patch_notes_1_0": [_row_to_note(r)],
        }
        for r in rows
    ]


def _extract_build_entities(conn: sqlite3.Connection, build_path: Path) -> dict[str, Any]:
    if build_path.suffix.lower() == ".json":
        cfg = json.loads(build_path.read_text(encoding="utf-8"))
        build_name = cfg.get("name", build_path.stem)
        tree_ver = cfg.get("tree_version", "")
        asc = cfg.get("ascendancy", "")
        node_ids = [str(n) for n in cfg.get("nodes", [])]
        gems = [
            g["name"]
            for sk in cfg.get("skills", [])
            for g in sk.get("gems", [])
            if g.get("name")
        ]
        item_blocks = [str(v).splitlines() for v in (cfg.get("items") or {}).values()]
    else:
        parsed = inspect_pob_xml(build_path.read_text(encoding="utf-8"), name=build_path.stem)
        build_name = parsed["name"]
        tree_ver = parsed["tree"].get("tree_version", "")
        asc = parsed["build"].get("ascendName", "")
        node_ids = []
        passive_names = [
            n["name"]
            for grp in ("keystones", "ascendancies", "notables")
            for n in parsed["tree"].get(grp, [])
            if n.get("name")
        ]
        gems = [g["name"] for sk in parsed["skills"] for g in sk["gems"] if g.get("name")]
        item_blocks = [it["lines"] for it in [*parsed["items"].values(), *parsed["jewels"].values()]]

    if build_path.suffix.lower() == ".json":
        passive_names = []
        if node_ids:
            ph = ",".join("?" for _ in node_ids)
            rows = conn.execute(
                f"SELECT name FROM passives WHERE node_id IN ({ph}) AND kind IN ('keystone','notable','ascendancy') AND name != ''",
                node_ids,
            ).fetchall()
            passive_names = [r["name"] for r in rows]

    uniques = [
        lines[1].strip()
        for lines in item_blocks
        if len(lines) >= 2 and lines[0].strip().upper() == "RARITY: UNIQUE"
    ]
    return {
        "build_name": build_name,
        "tree_version": tree_ver,
        "ascendancy": [asc] if asc else [],
        "uniques": list(dict.fromkeys(uniques)),
        "gems": list(dict.fromkeys(gems)),
        "passives": list(dict.fromkeys(passive_names)),
    }


def audit_build_against_patch(conn: sqlite3.Connection, build_path: Path) -> dict[str, Any]:
    """Audit a PoE2 build (`config.json` or `pob.xml`) against indexed 1.0.0 patch notes."""
    ent = _extract_build_entities(conn, build_path)

    def _match(kind: str, names: list[str]) -> list[dict[str, Any]]:
        notes_map = lookup_entity_patch_notes(conn, kind, names)
        out: list[dict[str, Any]] = []
        for nm in names:
            notes = notes_map.get(norm_key(nm))
            if notes:
                out.append({"name": nm, "notes": notes})
        return out

    asc_hits = _match("ascendancy", ent["ascendancy"])
    uniq_hits = _match("unique", ent["uniques"])
    gem_hits = _match("gem", ent["gems"])
    pas_hits = _match("passive", ent["passives"])
    groups = {
        "ascendancy": asc_hits,
        "uniques": uniq_hits,
        "skills_and_supports": gem_hits,
        "passives": pas_hits,
    }
    total_entities = sum(len(v) for v in groups.values())
    total_notes = sum(len(item["notes"]) for grp in groups.values() for item in grp)
    return {
        "build_name": ent["build_name"],
        "file": str(build_path),
        "tree_version": ent["tree_version"],
        "summary": {
            "total_flagged_entities": total_entities,
            "total_matching_notes": total_notes,
            "counts_by_group": {k: len(v) for k, v in groups.items()},
        },
        **groups,
        "core_mechanics_reminders": [
            "Passive Skill Tree underwent major 1.0.0 additions/removals (jewel sockets moved off highways; 0_5 node IDs may shift).",
            "Maximum Charm Slots increased from 3 to 6; Staff/Wand/Focus +Spell Gem levels moved to Prefix and lowered.",
            "Headless PoB2 calculations (`poe2-pob calc`) currently evaluate PoB2 0.23.1 (Tree 0_5) until PoB2 1.0 ships.",
        ],
    }
