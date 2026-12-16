"""Extract crafting rules: essences, fossils, crafting bench, beastcraft, enchantments, and tags."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from poe1_vault.extract.lua_loader import create_pob_lua_runtime, eval_lua_file
from poe1_vault.paths import POB_SRC_ROOT, PROCESSED_ROOT, RAW_REPOE_ROOT


def _copy_repoe(raw_repoe: Path, filename: str) -> Any:
    path = raw_repoe / filename
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def extract_crafting(pob_src: Path = POB_SRC_ROOT, raw_repoe: Path = RAW_REPOE_ROOT, out_root: Path = PROCESSED_ROOT) -> dict[str, int]:
    """Extract crafting datasets from RePoE and PoB Data files."""
    out_dir = out_root / "crafting"
    out_dir.mkdir(parents=True, exist_ok=True)
    data_dir = pob_src / "src" / "Data"
    lua = create_pob_lua_runtime(pob_src)

    essences_repoe = _copy_repoe(raw_repoe, "essences.json")
    essences_pob = eval_lua_file(lua, data_dir / "Essence.lua") if (data_dir / "Essence.lua").is_file() else {}
    (out_dir / "essences.json").write_text(json.dumps({"repoe": essences_repoe, "pob": essences_pob}, indent=2), encoding="utf-8")

    fossils = _copy_repoe(raw_repoe, "fossils.json")
    (out_dir / "fossils.json").write_text(json.dumps(fossils, indent=2), encoding="utf-8")

    bench = _copy_repoe(raw_repoe, "crafting_bench_options.json")
    (out_dir / "crafting_bench.json").write_text(json.dumps(bench, indent=2), encoding="utf-8")

    beast = eval_lua_file(lua, data_dir / "BeastCraft.lua") if (data_dir / "BeastCraft.lua").is_file() else {}
    (out_dir / "beastcraft.json").write_text(json.dumps(beast, indent=2), encoding="utf-8")

    enchants: dict[str, Any] = {}
    for slot in ("Helmet", "Boots", "Gloves", "Body", "Belt", "Weapon", "Flask"):
        fpath = data_dir / f"Enchantment{slot}.lua"
        if fpath.is_file():
            enchants[slot.lower()] = eval_lua_file(lua, fpath)
    (out_dir / "enchantments.json").write_text(json.dumps(enchants, indent=2), encoding="utf-8")

    item_classes = _copy_repoe(raw_repoe, "item_classes.json")
    tags = _copy_repoe(raw_repoe, "tags.json")
    tag_details = _copy_repoe(raw_repoe, "tag_details.json")
    (out_dir / "item_classes_tags.json").write_text(
        json.dumps({"item_classes": item_classes, "tags": tags, "tag_details": tag_details}, indent=2),
        encoding="utf-8",
    )

    return {
        "essences": len(essences_repoe) if isinstance(essences_repoe, dict) else 0,
        "fossils": len(fossils) if isinstance(fossils, dict) else 0,
        "crafting_bench": len(bench) if isinstance(bench, list) else len(bench) if isinstance(bench, dict) else 0,
    }
