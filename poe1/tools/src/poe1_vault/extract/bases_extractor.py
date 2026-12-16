"""Extract PoB item bases and enrich with RePoE base_items metadata."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from poe1_vault.extract.lua_loader import create_pob_lua_runtime, lua_to_python
from poe1_vault.paths import POB_SRC_ROOT, PROCESSED_ROOT, RAW_REPOE_ROOT


def extract_bases(pob_src: Path = POB_SRC_ROOT, raw_repoe: Path = RAW_REPOE_ROOT, out_root: Path = PROCESSED_ROOT) -> dict[str, int]:
    """Extract all PoB Data/Bases/*.lua into slot-split JSONs + index.json."""
    bases_dir = pob_src / "src" / "Data" / "Bases"
    out_dir = out_root / "bases"
    out_dir.mkdir(parents=True, exist_ok=True)

    repoe_bases: dict[str, Any] = {}
    rb_path = raw_repoe / "base_items.json"
    if rb_path.is_file():
        repoe_bases = json.loads(rb_path.read_text(encoding="utf-8"))

    lua = create_pob_lua_runtime(pob_src)
    index_entries: list[dict[str, Any]] = []
    total = 0
    file_count = 0

    for lua_file in sorted(bases_dir.glob("*.lua")):
        slot = lua_file.stem.lower()
        tbl = lua.table()
        fn = lua.execute(lua_file.read_text(encoding="utf-8", errors="replace"))
        if callable(fn):
            fn(tbl)
        parsed = lua_to_python(tbl)
        if not isinstance(parsed, dict) or not parsed:
            continue

        records: list[dict[str, Any]] = []
        for name, raw_entry in sorted(parsed.items()):
            if not isinstance(raw_entry, dict):
                continue
            tags_raw = raw_entry.get("tags") or {}
            tags = sorted([k for k, v in tags_raw.items() if v]) if isinstance(tags_raw, dict) else []
            base_id = raw_entry.get("baseId", "")
            repoe_entry = repoe_bases.get(base_id, {})
            req = raw_entry.get("req") or {}
            rec = {
                "name": name,
                "base_id": base_id,
                "slot": slot,
                "type": raw_entry.get("type", ""),
                "sub_type": raw_entry.get("subType", ""),
                "item_class": repoe_entry.get("item_class", raw_entry.get("type", "")),
                "drop_level": repoe_entry.get("drop_level", req.get("level", 1)),
                "socket_limit": raw_entry.get("socketLimit", 0),
                "tags": tags,
                "influence_tags": raw_entry.get("influenceTags") or {},
                "requirements": req,
                "implicits": raw_entry.get("implicit") or "",
                "implicit_mod_types": raw_entry.get("implicitModTypes") or [],
                "weapon": raw_entry.get("weapon"),
                "armour": raw_entry.get("armour"),
                "flask": raw_entry.get("flask"),
                "tincture": raw_entry.get("tincture"),
                "shield": raw_entry.get("shield"),
            }
            records.append(rec)
            index_entries.append({
                "name": name,
                "base_id": base_id,
                "slot": slot,
                "type": rec["type"],
                "item_class": rec["item_class"],
                "drop_level": rec["drop_level"],
                "tags": tags,
            })

        (out_dir / f"{slot}.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
        total += len(records)
        file_count += 1

    (out_dir / "index.json").write_text(json.dumps(index_entries, indent=2), encoding="utf-8")
    return {"bases": total, "base_files": file_count}
