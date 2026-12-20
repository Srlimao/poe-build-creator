"""Build the SQLite + FTS5 database from processed PoE2 JSON datasets."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from poe2_vault.index.schema import init_schema
from poe2_vault.paths import INDEX_DB_PATH, PROCESSED_ROOT


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _insert_uniques(conn: sqlite3.Connection, processed: Path) -> int:
    u_dir = processed / "uniques"
    count = 0
    for fpath in sorted(u_dir.glob("*.json")):
        if fpath.name == "index.json":
            continue
        payload = _read_json(fpath)
        if not isinstance(payload, list):
            continue
        for item in payload:
            if not isinstance(item, dict):
                continue
            cur = conn.execute(
                "INSERT INTO uniques (name, base_type, slot, league, requires_level, tags_json, data_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    item["name"], item["base_type"], item["slot"], item.get("league", ""),
                    int(item.get("requires_level") or 0), json.dumps(item.get("tags", [])), json.dumps(item),
                ),
            )
            conn.execute(
                "INSERT INTO uniques_fts (rowid, name, base_type, slot, raw_text) VALUES (?, ?, ?, ?, ?)",
                (cur.lastrowid, item["name"], item["base_type"], item["slot"], item.get("raw_text", "")),
            )
            count += 1
    return count


def _insert_bases(conn: sqlite3.Connection, processed: Path) -> int:
    b_dir = processed / "bases"
    count = 0
    for fpath in sorted(b_dir.glob("*.json")):
        if fpath.name == "index.json":
            continue
        for b in _read_json(fpath) or []:
            tags_str = json.dumps(b.get("tags", []))
            cur = conn.execute(
                "INSERT OR REPLACE INTO bases (name, base_id, slot, item_type, item_class, drop_level, tags_json, data_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    b["name"], b.get("base_id", ""), b["slot"], b.get("type", ""), b.get("item_class", ""),
                    int(b.get("drop_level") or 1), tags_str, json.dumps(b),
                ),
            )
            conn.execute(
                "INSERT INTO bases_fts (rowid, name, slot, item_type, item_class, tags_json) VALUES (?, ?, ?, ?, ?, ?)",
                (cur.lastrowid, b["name"], b["slot"], b.get("type", ""), b.get("item_class", ""), tags_str),
            )
            count += 1
    return count


def _insert_mods(conn: sqlite3.Connection, processed: Path) -> int:
    m_dir = processed / "mods"
    files = list((m_dir / "explicit_by_slot").glob("*.json")) + [
        p for p in m_dir.glob("*.json") if p.name not in {"mod_rules.json", "runes_soulcores.json"}
    ]
    count = 0
    for fpath in sorted(files):
        for m in _read_json(fpath) or []:
            mod_tags = json.dumps(m.get("mod_tags", []))
            weights = m.get("weights", [])
            cur = conn.execute(
                "INSERT INTO mods (mod_id, pool, generation_type, affix, text, required_level, mod_group, groups_json, mod_tags_json, allowed_types_json, weights_json, data_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    m["id"], m["pool"], m.get("generation_type", ""), m.get("affix", ""), m.get("text", ""),
                    int(m.get("level") or 1), m.get("mod_group", ""), json.dumps(m.get("groups", [])),
                    mod_tags, json.dumps(m.get("allowed_types", [])), json.dumps(weights), json.dumps(m),
                ),
            )
            row_id = cur.lastrowid
            conn.execute(
                "INSERT INTO mods_fts (rowid, mod_id, affix, text, mod_group, mod_tags_json) VALUES (?, ?, ?, ?, ?, ?)",
                (row_id, m["id"], m.get("affix", ""), m.get("text", ""), m.get("mod_group", ""), mod_tags),
            )
            for idx, w in enumerate(weights):
                conn.execute(
                    "INSERT INTO mod_weights (mod_row_id, ord, tag, weight) VALUES (?, ?, ?, ?)",
                    (row_id, idx, w["tag"], int(w["weight"])),
                )
            count += 1
    return count


def _insert_gems_and_passives(conn: sqlite3.Connection, processed: Path) -> tuple[int, int]:
    gems = _read_json(processed / "skills" / "gems_index.json") or []
    for g in gems:
        tags_str = " ".join(g.get("tags", [])) + " " + g.get("tag_string", "")
        cur = conn.execute(
            "INSERT INTO gems (game_id, name, granted_effect_id, gem_type, tier, color, is_support, tags_json, weapon_types_json, skill_types_json, require_skill_types_json, exclude_skill_types_json, obtainable, is_lineage, crafting_level, obtainable_status, data_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                g["id"], g["name"], g.get("granted_effect_id", ""), g.get("gem_type", ""),
                int(g.get("tier") or 1), g.get("color", "white"), int(bool(g.get("is_support"))),
                json.dumps(g.get("tags", [])), json.dumps(g.get("weapon_types", [])),
                json.dumps(g.get("skill_types", [])), json.dumps(g.get("require_skill_types", [])),
                json.dumps(g.get("exclude_skill_types", [])),
                int(bool(g.get("obtainable", True))),
                int(bool(g.get("is_lineage", False))),
                int(g.get("crafting_level") or 0),
                str(g.get("obtainable_status") or "craftable"),
                json.dumps(g),
            ),
        )
        conn.execute(
            "INSERT INTO gems_fts (rowid, name, gem_type, tags_json, description) VALUES (?, ?, ?, ?, ?)",
            (cur.lastrowid, g["name"], g.get("gem_type", ""), tags_str, g.get("description", "")),
        )

    graph = (_read_json(processed / "passives" / "tree_graph.json") or {}).get("nodes", {})
    edges: list[tuple[str, str]] = []
    for nid, n in graph.items():
        stats_text = " | ".join(n.get("stats", []))
        classes_start = n.get("classes_start") or []
        cs_text = " ".join(classes_start)
        conn.execute(
            "INSERT INTO passives (node_id, name, kind, ascendancy, classes_start_json, stats_text, data_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (nid, n.get("name", ""), n.get("kind", "small"), n.get("ascendancy", ""), json.dumps(classes_start), stats_text, json.dumps(n)),
        )
        conn.execute(
            "INSERT INTO passives_fts (node_id, name, kind, ascendancy, classes_start, stats_text) VALUES (?, ?, ?, ?, ?, ?)",
            (nid, n.get("name", ""), n.get("kind", "small"), n.get("ascendancy", ""), cs_text, stats_text),
        )
        for dst in n.get("neighbors", []):
            edges.append((nid, str(dst)))
    conn.executemany("INSERT INTO passive_edges (src_id, dst_id) VALUES (?, ?)", edges)
    return len(gems), len(graph)


def _insert_crafting_and_world(conn: sqlite3.Connection, processed: Path) -> int:
    for a in _read_json(processed / "passives" / "emotions_anoints.json") or []:
        conn.execute(
            "INSERT INTO anoints (node_id, name, emotions_json, stats_text) VALUES (?, ?, ?, ?)",
            (a["node_id"], a["name"], json.dumps(a.get("emotions", [])), " | ".join(a.get("stats", []))),
        )
    ess = _read_json(processed / "crafting" / "essences.json") or {}
    if isinstance(ess, dict):
        for eid, edata in ess.items():
            if isinstance(edata, dict):
                conn.execute(
                    "INSERT OR REPLACE INTO essences (id, name, tier, essence_type, data_json) VALUES (?, ?, ?, ?, ?)",
                    (eid, edata.get("name", eid), int(edata.get("tierLevel") or 0), edata.get("type", ""), json.dumps(edata)),
                )
    emos = _read_json(processed / "crafting" / "liquid_emotions.json") or {}
    if isinstance(emos, dict):
        for eid, edata in emos.items():
            if isinstance(edata, dict):
                conn.execute(
                    "INSERT OR REPLACE INTO liquid_emotions (id, name, tier_level, radius_jewel, data_json) VALUES (?, ?, ?, ?, ?)",
                    (eid, edata.get("name", eid), int(edata.get("tierLevel") or 0), int(bool(edata.get("radiusJewel"))), json.dumps(edata)),
                )

    aug_cnt = 0
    for r in _read_json(processed / "mods" / "runes_soulcores.json") or []:
        cur = conn.execute(
            "INSERT INTO augments (item_name, slot, augment_type, text, data_json) VALUES (?, ?, ?, ?, ?)",
            (r["item_name"], r["slot"], r["augment_type"], r["text"], json.dumps(r)),
        )
        conn.execute(
            "INSERT INTO augments_fts (rowid, item_name, slot, augment_type, text) VALUES (?, ?, ?, ?, ?)",
            (cur.lastrowid, r["item_name"], r["slot"], r["augment_type"], r["text"]),
        )
        aug_cnt += 1

    world_dir = processed / "world"
    for bid, bdata in ((_read_json(world_dir / "bosses.json") or {}).get("bosses", {})).items():
        conn.execute("INSERT INTO world_entities (kind, id, name, data_json) VALUES ('boss', ?, ?, ?)", (bid, bid, json.dumps(bdata)))
    for idx, q in enumerate(_read_json(world_dir / "quest_rewards.json") or [], start=1):
        if isinstance(q, dict):
            qname = f"Act {q.get('Act', '?')} - {q.get('Info', q.get('Area', ''))}: {q.get('Stat', '')}"
            conn.execute("INSERT INTO world_entities (kind, id, name, data_json) VALUES ('quest', ?, ?, ?)", (f"quest_{idx}", qname, json.dumps(q)))
    for m_id, mdata in (_read_json(world_dir / "minions.json") or {}).items():
        if isinstance(mdata, dict):
            conn.execute("INSERT INTO world_entities (kind, id, name, data_json) VALUES ('minion', ?, ?, ?)", (m_id, mdata.get("name", m_id), json.dumps(mdata)))
    for s_id, sdata in (_read_json(world_dir / "spectres.json") or {}).items():
        if isinstance(sdata, dict):
            conn.execute("INSERT INTO world_entities (kind, id, name, data_json) VALUES ('spectre', ?, ?, ?)", (s_id, sdata.get("name", s_id), json.dumps(sdata)))
    for a_id, adata in ((_read_json(world_dir / "world_areas.json") or {}).get("pob", {})).items():
        if isinstance(adata, dict):
            conn.execute("INSERT INTO world_entities (kind, id, name, data_json) VALUES ('area', ?, ?, ?)", (a_id, adata.get("name", a_id), json.dumps(adata)))
    return aug_cnt


def _insert_patch_notes(conn: sqlite3.Connection, processed: Path) -> tuple[int, int]:
    pn_dir = processed / "patch_notes"
    if not pn_dir.is_dir():
        return 0, 0
    note_cnt = 0
    link_cnt = 0
    for fpath in sorted(pn_dir.glob("*_entries.json")):
        for entry in _read_json(fpath) or []:
            cur = conn.execute(
                "INSERT INTO patch_notes (entry_id, patch, section, subsection, category, change_type, entity_name, renamed_to, summary, details_json, full_text, data_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    entry["entry_id"], entry["patch"], entry["section"], entry.get("subsection", ""),
                    entry["category"], entry["change_type"], entry.get("entity_name", ""),
                    entry.get("renamed_to"), entry["summary"], json.dumps(entry.get("details", [])),
                    entry["full_text"], json.dumps(entry),
                ),
            )
            row_id = cur.lastrowid
            conn.execute(
                "INSERT INTO patch_notes_fts (rowid, patch, section, subsection, category, entity_name, full_text) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    row_id, entry["patch"], entry["section"], entry.get("subsection", ""),
                    entry["category"], entry.get("entity_name", ""), entry["full_text"],
                ),
            )
            for kind, key in entry.get("entity_links", []):
                conn.execute(
                    "INSERT INTO patch_entity_links (patch_note_id, entity_kind, entity_key) VALUES (?, ?, ?)",
                    (row_id, kind, key),
                )
                link_cnt += 1
            note_cnt += 1
    return note_cnt, link_cnt


def build_sqlite_index(processed: Path = PROCESSED_ROOT, db_path: Path = INDEX_DB_PATH) -> dict[str, int]:
    """Build SQLite FTS5 index from processed PoE2 JSONs."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = db_path.with_suffix(".sqlite.tmp")
    if tmp_path.exists():
        tmp_path.unlink()
    conn = sqlite3.connect(tmp_path)
    try:
        init_schema(conn)
        u_cnt = _insert_uniques(conn, processed)
        b_cnt = _insert_bases(conn, processed)
        m_cnt = _insert_mods(conn, processed)
        g_cnt, p_cnt = _insert_gems_and_passives(conn, processed)
        aug_cnt = _insert_crafting_and_world(conn, processed)
        pn_cnt, pl_cnt = _insert_patch_notes(conn, processed)
        conn.commit()
    finally:
        conn.close()
    tmp_path.replace(db_path)
    return {
        "sqlite_uniques": u_cnt, "sqlite_bases": b_cnt, "sqlite_mods": m_cnt,
        "sqlite_gems": g_cnt, "sqlite_passives": p_cnt, "sqlite_augments": aug_cnt,
        "sqlite_patch_notes": pn_cnt, "sqlite_patch_links": pl_cnt,
    }
