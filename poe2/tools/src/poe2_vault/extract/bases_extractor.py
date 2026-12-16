"""Extract PoB2 item bases and enrich with RePoE PoE2 base_items metadata."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from poe2_vault.extract.lua_loader import create_pob_lua_runtime, lua_to_python
from poe2_vault.extract.repoe_fallback import extract_bases_from_repoe
from poe2_vault.paths import POB_SRC_ROOT, PROCESSED_ROOT, RAW_REPOE_ROOT


def extract_bases(
    pob_src: Path = POB_SRC_ROOT,
    raw_repoe: Path = RAW_REPOE_ROOT,
    out_root: Path = PROCESSED_ROOT,
    use_pob: bool = True,
) -> dict[str, int]:
    """Extract all PoB2 Data/Bases/*.lua into slot-split JSONs + index.json (RePoE fallback if PoB absent)."""
    bases_dir = pob_src / "src" / "Data" / "Bases"
    if not use_pob or not bases_dir.is_dir():
        return extract_bases_from_repoe(raw_repoe=raw_repoe, out_root=out_root)
    out_dir = out_root / "bases"
    out_dir.mkdir(parents=True, exist_ok=True)

    repoe_bases: dict[str, Any] = {}
    repoe_by_name: dict[str, Any] = {}
    rb_path = raw_repoe / "base_items.json"
    if rb_path.is_file():
        repoe_bases = json.loads(rb_path.read_text(encoding="utf-8"))
        for bid, entry in repoe_bases.items():
            if isinstance(entry, dict) and entry.get("name"):
                repoe_by_name[entry["name"].lower()] = (bid, entry)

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
        for raw_key, raw_entry in sorted(parsed.items()):
            if not isinstance(raw_entry, dict):
                continue
            name = str(raw_entry.get("name") or raw_key)
            tags_raw = raw_entry.get("tags") or {}
            tags = sorted([k for k, v in tags_raw.items() if v]) if isinstance(tags_raw, dict) else []
            base_id = str(raw_entry.get("baseId") or (raw_key if str(raw_key).startswith("Metadata/") else ""))
            repoe_entry = repoe_bases.get(base_id, {})
            if not repoe_entry and name.lower() in repoe_by_name:
                inferred_id, repoe_entry = repoe_by_name[name.lower()]
                if not base_id:
                    base_id = inferred_id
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
                "spirit": raw_entry.get("spirit") or (raw_entry.get("weapon") or {}).get("Spirit") or (raw_entry.get("armour") or {}).get("Spirit"),
                "charm_limit": raw_entry.get("charmLimit"),
                "tags": tags,
                "requirements": req,
                "implicits": raw_entry.get("implicit") or "",
                "implicit_mod_types": raw_entry.get("implicitModTypes") or [],
                "weapon": raw_entry.get("weapon"),
                "armour": raw_entry.get("armour"),
                "flask": raw_entry.get("flask"),
                "charm": raw_entry.get("charm"),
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
