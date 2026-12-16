"""Extract PoB2 & RePoE2 mods, runes/soul cores, and mod legality rules."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from poe2_vault.extract.lua_loader import create_pob_lua_runtime, eval_lua_file
from poe2_vault.extract.repoe_fallback import extract_mods_from_repoe
from poe2_vault.paths import POB_SRC_ROOT, PROCESSED_ROOT, RAW_REPOE_ROOT

POB2_MOD_FILES: dict[str, str] = {
    "ModItem.lua": "explicit",
    "ModItemExclusive.lua": "item_exclusive",
    "ModVeiled.lua": "veiled",
    "ModCorrupted.lua": "corrupted",
    "ModFlask.lua": "flask",
    "ModCharm.lua": "charm",
    "ModJewel.lua": "jewel",
    "ModIncursionLimb.lua": "incursion_limb",
    "ModMap.lua": "map",
}


def _extract_lines(entry: dict[str, Any]) -> list[str]:
    return [val.strip() for key, val in entry.items() if isinstance(key, int) and isinstance(val, str) and val.strip()]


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
        "flask_charm_affix_caps": {"max_prefixes": 1, "max_suffixes": 1},
        "spawn_weight_rule": "Evaluate weights in order; first tag present on item base determines spawn weight. Weight <= 0 blocks spawn.",
        "group_exclusivity_rule": "Only one mod per mod_group may exist on an item.",
        "socket_augments_rule": "Runes, Soul Cores, and Talismans occupy item sockets (up to base socketLimit); mods depend on target item slot.",
        "item_classes": item_classes,
        "known_tags_count": len(tags) if isinstance(tags, (list, dict)) else 0,
    }


def _slot_bucket(mod: dict[str, Any]) -> str:
    keys = {w["tag"] for w in mod.get("weights", []) if w["weight"] > 0}
    if keys & {"ring", "amulet", "belt"}:
        return "jewellery"
    if keys & {"body_armour", "helmet", "gloves", "boots", "shield", "buckler", "focus", "quiver"}:
        return "armour_and_offhand"
    if keys & {"sword", "axe", "mace", "claw", "dagger", "staff", "warstaff", "quarterstaff", "wand", "bow", "crossbow", "spear", "flail", "talisman", "sceptre", "traptool", "two_hand_weapon", "one_hand_weapon"}:
        return "weapons"
    return "other"


def _extract_runes(lua: Any, data_dir: Path, out_dir: Path) -> int:
    runes_path = data_dir / "ModRunes.lua"
    if not runes_path.is_file():
        return 0
    parsed = eval_lua_file(lua, runes_path)
    rows: list[dict[str, Any]] = []
    if isinstance(parsed, dict):
        for item_name, slot_map in sorted(parsed.items()):
            if not isinstance(slot_map, dict):
                continue
            for slot_name, entry in sorted(slot_map.items()):
                if not isinstance(entry, dict):
                    continue
                lines = _extract_lines(entry)
                rank_val = entry.get("rank")
                rank = rank_val[0] if isinstance(rank_val, list) and rank_val else rank_val
                rows.append({
                    "item_name": str(item_name),
                    "slot": str(slot_name),
                    "augment_type": str(entry.get("type", "Rune")),
                    "text": " | ".join(lines),
                    "lines": lines,
                    "rank": rank,
                    "is_socket_bound": bool(entry.get("isSocketBound", False)),
                })
    (out_dir / "runes_soulcores.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return len(rows)


def extract_mods(
    pob_src: Path = POB_SRC_ROOT,
    raw_repoe: Path = RAW_REPOE_ROOT,
    out_root: Path = PROCESSED_ROOT,
    use_pob: bool = True,
) -> dict[str, int]:
    """Extract PoB2 mod pools, Runes/Soul Cores, RePoE spawn weights, and mod rules."""
    data_dir = pob_src / "src" / "Data"
    if not use_pob or not (data_dir / "ModItem.lua").is_file():
        return extract_mods_from_repoe(raw_repoe=raw_repoe, out_root=out_root)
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

    for fname, pool in POB2_MOD_FILES.items():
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

    rune_count = _extract_runes(lua, data_dir, out_dir)
    rules = _build_mod_rules(raw_repoe)
    (out_dir / "mod_rules.json").write_text(json.dumps(rules, indent=2), encoding="utf-8")
    return {"mods": total, "rune_mods": rune_count}
