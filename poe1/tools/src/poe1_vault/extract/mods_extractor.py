"""Extract PoB & RePoE mods and mod legality rules into category-split JSONs."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from poe1_vault.extract.lua_loader import create_pob_lua_runtime, eval_lua_file
from poe1_vault.paths import POB_SRC_ROOT, PROCESSED_ROOT, RAW_REPOE_ROOT

POB_MOD_FILES: dict[str, str] = {
    "ModExplicit.lua": "explicit",
    "ModMaster.lua": "master_bench",
    "ModVeiled.lua": "veiled",
    "ModDelve.lua": "delve",
    "ModCorrupted.lua": "corrupted",
    "ModEldritch.lua": "eldritch",
    "ModSynthesis.lua": "synthesis",
    "ModFlask.lua": "flask",
    "ModTincture.lua": "tincture",
    "ModJewel.lua": "jewel",
    "ModJewelAbyss.lua": "abyss_jewel",
    "ModJewelCluster.lua": "cluster_jewel",
    "ModItemExclusive.lua": "item_exclusive",
}


def _extract_lines(entry: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    for key, val in entry.items():
        if isinstance(key, int) and isinstance(val, str) and val.strip():
            lines.append(val.strip())
    return lines


def _normalize_pob_mod(mod_id: str, entry: dict[str, Any], pool: str) -> dict[str, Any]:
    lines = _extract_lines(entry)
    weight_keys = entry.get("weightKey") or []
    weight_vals = entry.get("weightVal") or []
    weights = [
        {"tag": str(k), "weight": int(v)}
        for k, v in zip(weight_keys, weight_vals)
        if isinstance(v, (int, float))
    ]
    types_dict = entry.get("types")
    allowed_types = sorted([k for k, v in types_dict.items() if v]) if isinstance(types_dict, dict) else []
    mod_tags = entry.get("modTags") or []
    if isinstance(mod_tags, dict):
        mod_tags = list(mod_tags.values())
    return {
        "id": mod_id,
        "pool": pool,
        "generation_type": str(entry.get("type", "")).lower(),
        "affix": entry.get("affix", ""),
        "text": " | ".join(lines),
        "lines": lines,
        "level": int(entry.get("level") or 1),
        "mod_group": entry.get("group", ""),
        "mod_tags": [str(t) for t in mod_tags],
        "weights": weights,
        "allowed_types": allowed_types,
    }


def _build_mod_rules(raw_repoe: Path) -> dict[str, Any]:
    item_classes = json.loads((raw_repoe / "item_classes.json").read_text(encoding="utf-8")) if (raw_repoe / "item_classes.json").is_file() else {}
    tags = json.loads((raw_repoe / "tags.json").read_text(encoding="utf-8")) if (raw_repoe / "tags.json").is_file() else []
    return {
        "rare_affix_caps": {"max_prefixes": 3, "max_suffixes": 3, "magic_max_prefixes": 1, "magic_max_suffixes": 1},
        "jewel_affix_caps": {"max_prefixes": 2, "max_suffixes": 2},
        "spawn_weight_rule": "Evaluate weights in order; first tag present on item base (+ influence tags) determines spawn weight. Weight <= 0 blocks spawn.",
        "group_exclusivity_rule": "Only one mod per mod_group may exist on an item (except special multi-mod crafts).",
        "eldritch_implicit_rule": "Searing Exarch and Eater of Worlds implicits replace base implicits on non-influenced/non-synthesised/non-fractured Helmet, Body Armour, Gloves, Boots.",
        "influence_types": ["shaper", "elder", "crusader", "redeemer", "hunter", "warlord"],
        "item_classes": item_classes,
        "known_tags_count": len(tags) if isinstance(tags, (list, dict)) else 0,
    }


def _slot_bucket(mod: dict[str, Any]) -> str:
    keys = {w["tag"] for w in mod.get("weights", []) if w["weight"] > 0}
    if keys & {"ring", "amulet", "belt"}:
        return "jewellery"
    if keys & {"body_armour", "helmet", "gloves", "boots", "shield", "quiver"}:
        return "armour_and_offhand"
    if keys & {"sword", "axe", "mace", "claw", "dagger", "staff", "wand", "bow", "sceptre", "two_hand_weapon", "one_hand_weapon"}:
        return "weapons"
    return "other"


def extract_mods(pob_src: Path = POB_SRC_ROOT, raw_repoe: Path = RAW_REPOE_ROOT, out_root: Path = PROCESSED_ROOT) -> dict[str, int]:
    """Extract PoB mod pools, RePoE spawn weights, and mod rules."""
    data_dir = pob_src / "src" / "Data"
    out_dir = out_root / "mods"
    explicit_dir = out_dir / "explicit_by_slot"
    out_dir.mkdir(parents=True, exist_ok=True)
    explicit_dir.mkdir(parents=True, exist_ok=True)

    repoe_mods: dict[str, Any] = {}
    rm_path = raw_repoe / "mods.min.json"
    if rm_path.is_file():
        repoe_mods = json.loads(rm_path.read_text(encoding="utf-8"))

    lua = create_pob_lua_runtime(pob_src)
    total = 0
    explicit_buckets: dict[str, list[dict[str, Any]]] = {"jewellery": [], "armour_and_offhand": [], "weapons": [], "other": []}

    for fname, pool in POB_MOD_FILES.items():
        fpath = data_dir / fname
        if not fpath.is_file():
            continue
        parsed = eval_lua_file(lua, fpath)
        mods_out: list[dict[str, Any]] = []
        if isinstance(parsed, dict):
            for mod_id, entry in parsed.items():
                if not isinstance(entry, dict):
                    continue
                rec = _normalize_pob_mod(str(mod_id), entry, pool)
                rm = repoe_mods.get(str(mod_id))
                if isinstance(rm, dict):
                    rec["domain"] = rm.get("domain", "")
                    rec["groups"] = rm.get("groups", [rec["mod_group"]] if rec["mod_group"] else [])
                    rec["repoe_weights"] = rm.get("spawn_weights", [])
                    rec["adds_tags"] = rm.get("adds_tags", [])
                    rec["implicit_tags"] = rm.get("implicit_tags", [])
                else:
                    rec["groups"] = [rec["mod_group"]] if rec["mod_group"] else []
                mods_out.append(rec)
        elif isinstance(parsed, list):
            for idx, entry in enumerate(parsed):
                if isinstance(entry, dict):
                    rec = _normalize_pob_mod(f"{pool}_{idx}", entry, pool)
                    rec["groups"] = [rec["mod_group"]] if rec["mod_group"] else []
                    mods_out.append(rec)

        total += len(mods_out)
        if pool == "explicit":
            for m in mods_out:
                explicit_buckets[_slot_bucket(m)].append(m)
        else:
            (out_dir / f"{pool}.json").write_text(json.dumps(mods_out, indent=2), encoding="utf-8")

    for bucket, rows in explicit_buckets.items():
        (explicit_dir / f"{bucket}.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")

    rules = _build_mod_rules(raw_repoe)
    (out_dir / "mod_rules.json").write_text(json.dumps(rules, indent=2), encoding="utf-8")
    return {"mods": total}
