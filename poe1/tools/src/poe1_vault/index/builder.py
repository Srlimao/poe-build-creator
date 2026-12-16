"""Build the SQLite + FTS5 database from processed PoE1 JSON datasets."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from poe1_vault.index.schema import init_schema
from poe1_vault.paths import INDEX_DB_PATH, PROCESSED_ROOT


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _insert_uniques(conn: sqlite3.Connection, processed: Path) -> int:
    u_dir = processed / "uniques"
    count = 0
    for fpath in sorted(u_dir.glob("*.json")):
        if fpath.name == "index.json" or fpath.name.endswith("_mods.json"):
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
                "INSERT OR REPLACE INTO bases (name, base_id, slot, item_type, item_class, drop_level, tags_json, influence_tags_json, data_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    b["name"], b.get("base_id", ""), b["slot"], b.get("type", ""), b.get("item_class", ""),
                    int(b.get("drop_level") or 1), tags_str, json.dumps(b.get("influence_tags", {})), json.dumps(b),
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
        p for p in m_dir.glob("*.json") if p.name != "mod_rules.json"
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
            "INSERT INTO gems (game_id, name, granted_effect_id, color, is_support, is_transfigured, is_vaal, is_awakened, tags_json, skill_types_json, require_skill_types_json, exclude_skill_types_json, data_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                g["id"], g["name"], g.get("granted_effect_id", ""), g.get("color", "white"),
                int(bool(g.get("is_support"))), int(bool(g.get("is_transfigured"))),
                int(bool(g.get("is_vaal"))), int(bool(g.get("is_awakened"))),
                json.dumps(g.get("tags", [])), json.dumps(g.get("skill_types", [])),
                json.dumps(g.get("require_skill_types", [])), json.dumps(g.get("exclude_skill_types", [])),
                json.dumps(g),
            ),
        )
        conn.execute(
            "INSERT INTO gems_fts (rowid, name, tags_json, description) VALUES (?, ?, ?, ?)",
            (cur.lastrowid, g["name"], tags_str, g.get("description", "")),
        )

    graph = (_read_json(processed / "passives" / "tree_graph.json") or {}).get("nodes", {})
    edges: list[tuple[str, str]] = []
    for nid, n in graph.items():
        stats_text = " | ".join(n.get("stats", []))
        conn.execute(
            "INSERT INTO passives (node_id, name, kind, ascendancy, stats_text, data_json) VALUES (?, ?, ?, ?, ?, ?)",
            (nid, n.get("name", ""), n.get("kind", "small"), n.get("ascendancy", ""), stats_text, json.dumps(n)),
        )
        conn.execute(
            "INSERT INTO passives_fts (node_id, name, kind, ascendancy, stats_text) VALUES (?, ?, ?, ?, ?)",
            (nid, n.get("name", ""), n.get("kind", "small"), n.get("ascendancy", ""), stats_text),
        )
        for dst in set(n.get("out", []) + n.get("in", [])):
            edges.append((nid, str(dst)))
    conn.executemany("INSERT INTO passive_edges (src_id, dst_id) VALUES (?, ?)", edges)
    return len(gems), len(graph)


def _insert_crafting_and_world(conn: sqlite3.Connection, processed: Path) -> None:
    for a in _read_json(processed / "passives" / "oils_anoints.json") or []:
        conn.execute(
            "INSERT INTO anoints (node_id, name, oils_json, stats_text) VALUES (?, ?, ?, ?)",
            (a["node_id"], a["name"], json.dumps(a.get("oils", [])), " | ".join(a.get("stats", []))),
        )
    cj = _read_json(processed / "passives" / "cluster_jewels.json") or {}
    for item in cj.get("repoe_notables") or []:
        if isinstance(item, dict):
            conn.execute("INSERT INTO cluster_notables (id, name, data_json) VALUES (?, ?, ?)", (item.get("id", ""), item.get("name", ""), json.dumps(item)))
    for opt in _read_json(processed / "crafting" / "crafting_bench.json") or []:
        if isinstance(opt, dict):
            text = opt.get("mod_id", "") + " " + " ".join(opt.get("actions", {}).keys())
            conn.execute("INSERT INTO crafting_bench (text, craft_type, data_json) VALUES (?, ?, ?)", (text, opt.get("craft_type", ""), json.dumps(opt)))
    ess = (_read_json(processed / "crafting" / "essences.json") or {}).get("repoe", {})
    if isinstance(ess, dict):
        for eid, edata in ess.items():
            if isinstance(edata, dict):
                conn.execute("INSERT OR REPLACE INTO essences (id, name, tier, data_json) VALUES (?, ?, ?, ?)", (eid, edata.get("name", eid), int(edata.get("type", {}).get("tier", 0) if isinstance(edata.get("type"), dict) else 0), json.dumps(edata)))
    fos = _read_json(processed / "crafting" / "fossils.json") or {}
    if isinstance(fos, dict):
        for fid, fdata in fos.items():
            if isinstance(fdata, dict):
                conn.execute("INSERT OR REPLACE INTO fossils (id, name, data_json) VALUES (?, ?, ?)", (fid, fdata.get("name", fid), json.dumps(fdata)))

    world_dir = processed / "world"
    bosses = (_read_json(world_dir / "bosses.json") or {}).get("bosses", {})
    for bid, bdata in bosses.items():
        conn.execute("INSERT INTO world_entities (kind, id, name, data_json) VALUES ('boss', ?, ?, ?)", (bid, bid, json.dumps(bdata)))
    for p_id, pdata in (_read_json(world_dir / "pantheons.json") or {}).items():
        if isinstance(pdata, dict):
            conn.execute("INSERT INTO world_entities (kind, id, name, data_json) VALUES ('pantheon', ?, ?, ?)", (p_id, p_id, json.dumps(pdata)))
    for b in _read_json(world_dir / "bandits.json") or []:
        conn.execute("INSERT INTO world_entities (kind, id, name, data_json) VALUES ('bandit', ?, ?, ?)", (b["id"], b["label"], json.dumps(b)))
    for m_id, mdata in (_read_json(world_dir / "minions.json") or {}).items():
        if isinstance(mdata, dict):
            conn.execute("INSERT INTO world_entities (kind, id, name, data_json) VALUES ('minion', ?, ?, ?)", (m_id, mdata.get("name", m_id), json.dumps(mdata)))
    for s_id, sdata in (_read_json(world_dir / "spectres.json") or {}).items():
        if isinstance(sdata, dict):
            conn.execute("INSERT INTO world_entities (kind, id, name, data_json) VALUES ('spectre', ?, ?, ?)", (s_id, sdata.get("name", s_id), json.dumps(sdata)))


def build_sqlite_index(processed: Path = PROCESSED_ROOT, db_path: Path = INDEX_DB_PATH) -> dict[str, int]:
    """Build SQLite FTS5 index from processed JSONs."""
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
        _insert_crafting_and_world(conn, processed)
        conn.commit()
    finally:
        conn.close()
    tmp_path.replace(db_path)
    return {"sqlite_uniques": u_cnt, "sqlite_bases": b_cnt, "sqlite_mods": m_cnt, "sqlite_gems": g_cnt, "sqlite_passives": p_cnt}
