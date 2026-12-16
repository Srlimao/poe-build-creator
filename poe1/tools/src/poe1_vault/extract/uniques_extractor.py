"""Extract PoB unique items and enrich with RePoE metadata."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from poe1_vault.extract.lua_loader import create_pob_lua_runtime, eval_lua_file, lua_to_python
from poe1_vault.paths import POB_SRC_ROOT, PROCESSED_ROOT, RAW_REPOE_ROOT

_TAG_PREFIX_RE = re.compile(r"^\{([^}]+)\}")


def _parse_unique_block(raw_text: str, slot: str) -> dict[str, Any] | None:
    lines = [line.strip() for line in raw_text.strip().splitlines() if line.strip()]
    if len(lines) < 2:
        return None
    name = lines[0]
    base_type = lines[1]
    variants: list[str] = []
    league = ""
    source = ""
    requires_level = 0
    implicits_count = 0
    mod_lines: list[str] = []
    all_tags: set[str] = set()

    for line in lines[2:]:
        if line.startswith("Variant:"):
            variants.append(line.split(":", 1)[1].strip())
        elif line.startswith("League:"):
            league = line.split(":", 1)[1].strip()
        elif line.startswith("Source:"):
            source = line.split(":", 1)[1].strip()
        elif line.startswith("Requires Level"):
            m = re.search(r"Requires Level\s+(\d+)", line)
            if m:
                requires_level = int(m.group(1))
        elif line.startswith("Implicits:"):
            m = re.search(r"Implicits:\s*(\d+)", line)
            if m:
                implicits_count = int(m.group(1))
        elif line.startswith(("Has Alt Variant", "Selected Variant", "Limited to:", "Radius:", "Armour:", "Evasion:", "Energy Shield:")):
            mod_lines.append(line)
        else:
            for brace in re.findall(r"\{([^}]+)\}", line):
                if brace.startswith("tags:"):
                    all_tags.update(t.strip() for t in brace[5:].split(",") if t.strip())
            mod_lines.append(line)

    implicits = mod_lines[:implicits_count] if implicits_count > 0 else []
    explicits = mod_lines[implicits_count:] if implicits_count > 0 else mod_lines
    return {
        "name": name,
        "base_type": base_type,
        "slot": slot,
        "league": league,
        "source": source,
        "requires_level": requires_level,
        "variants": variants,
        "implicits": implicits,
        "explicits": explicits,
        "tags": sorted(all_tags),
        "raw_text": raw_text.strip(),
    }


def extract_uniques(pob_src: Path = POB_SRC_ROOT, raw_repoe: Path = RAW_REPOE_ROOT, out_root: Path = PROCESSED_ROOT) -> dict[str, int]:
    """Extract all PoB unique items into slot-split JSONs + index.json."""
    uniques_dir = pob_src / "src" / "Data" / "Uniques"
    out_dir = out_root / "uniques"
    out_dir.mkdir(parents=True, exist_ok=True)

    repoe_uniques: dict[str, Any] = {}
    ru_path = raw_repoe / "uniques.json"
    if ru_path.is_file():
        data = json.loads(ru_path.read_text(encoding="utf-8"))
        for entry in data.values():
            if isinstance(entry, dict) and entry.get("name"):
                repoe_uniques[entry["name"]] = entry

    lua = create_pob_lua_runtime(pob_src)
    gems_path = pob_src / "src" / "Data" / "Gems.lua"
    cj_path = pob_src / "src" / "Data" / "ClusterJewels.lua"
    skills_dir = pob_src / "src" / "Data" / "Skills"
    lua.execute("data.uniques = {}; data.gems = {}; data.skills = {}; data.clusterJewels = { notableSortOrder = {} }")
    for sfile in ("act_str.lua", "act_dex.lua", "act_int.lua", "sup_str.lua", "sup_dex.lua", "sup_int.lua", "other.lua", "glove.lua", "minion.lua"):
        sp = skills_dir / sfile
        if sp.is_file():
            fn = lua.execute(sp.read_text(encoding="utf-8", errors="replace"))
            if callable(fn):
                fn(lua.globals()["data"]["skills"], lua.globals()["makeSkillMod"], lua.globals()["makeFlagMod"], lua.globals()["makeSkillDataMod"])
    if gems_path.is_file():
        lua.globals()["data"]["gems"] = lua.execute(gems_path.read_text(encoding="utf-8", errors="replace"))
        lua.execute("for _, g in pairs(data.gems) do g.grantedEffect = data.skills[g.grantedEffectId] or { name = g.name, support = false } end")
    if cj_path.is_file():
        lua.globals()["data"]["clusterJewels"] = lua.execute(cj_path.read_text(encoding="utf-8", errors="replace"))

    by_slot: dict[str, list[dict[str, Any]]] = {}
    for lua_file in sorted(uniques_dir.rglob("*.lua")):
        rel = lua_file.relative_to(uniques_dir)
        slot = rel.as_posix().replace("/", "_").removesuffix(".lua").lower()
        if rel.parts[0] == "Special":
            if lua_file.name in {"WatchersEye.lua", "BoundByDestiny.lua"}:
                raw_mods = eval_lua_file(lua, lua_file)
                if isinstance(raw_mods, dict):
                    (out_dir / f"{slot}_mods.json").write_text(json.dumps(raw_mods, indent=2), encoding="utf-8")
                continue
            if lua_file.name == "Generated.lua":
                continue
            raw_res = eval_lua_file(lua, lua_file)
            blocks = raw_res if isinstance(raw_res, list) else []
        else:
            raw_res = eval_lua_file(lua, lua_file)
            blocks = raw_res if isinstance(raw_res, list) else []

        parsed_list: list[dict[str, Any]] = []
        for block in blocks:
            if not isinstance(block, str):
                continue
            item = _parse_unique_block(block, slot)
            if not item:
                continue
            rm = repoe_uniques.get(item["name"])
            if rm:
                item["item_class"] = rm.get("item_class", "")
                item["inventory_width"] = rm.get("inventory_width")
                item["inventory_height"] = rm.get("inventory_height")
            parsed_list.append(item)
        if parsed_list:
            by_slot[slot] = parsed_list

    index_entries: list[dict[str, Any]] = []
    total = 0
    for slot, items in sorted(by_slot.items()):
        (out_dir / f"{slot}.json").write_text(json.dumps(items, indent=2), encoding="utf-8")
        total += len(items)
        for it in items:
            index_entries.append({
                "name": it["name"],
                "base_type": it["base_type"],
                "slot": slot,
                "league": it["league"],
                "requires_level": it["requires_level"],
                "tags": it["tags"],
            })

    (out_dir / "index.json").write_text(json.dumps(index_entries, indent=2), encoding="utf-8")
    return {"uniques": total, "unique_files": len(by_slot)}
