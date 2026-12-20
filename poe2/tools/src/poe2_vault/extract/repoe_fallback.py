"""Pure-JSON fallback extractors from RePoE PoE2 (zero Path of Building Lua dependency)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from poe2_vault.extract.gem_obtainability import classify_gem_obtainability, load_removed_1_0_gem_names
from poe2_vault.paths import PROCESSED_ROOT, RAW_REPOE_ROOT

_COLOR_MAP = {"r": "str", "g": "dex", "b": "int", "w": "white"}
_PIPE_RE = re.compile(r"\[[^|\]]+\|([^\]]+)\]")
_BARE_RE = re.compile(r"\[([A-Za-z0-9_ ]+)\]")


def _clean_text(text: str) -> str:
    return _BARE_RE.sub(r"\1", _PIPE_RE.sub(r"\1", text)).strip()


def _slug(val: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", val.lower()).strip("_") or "other"


def _load_json(path: Path, default: Any) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def extract_bases_from_repoe(raw_repoe: Path = RAW_REPOE_ROOT, out_root: Path = PROCESSED_ROOT) -> dict[str, int]:
    """Extract normalized item bases from RePoE `base_items.json`."""
    raw = _load_json(raw_repoe / "base_items.json", {})
    out_dir = out_root / "bases"
    out_dir.mkdir(parents=True, exist_ok=True)

    buckets: dict[str, list[dict[str, Any]]] = {}
    index_entries: list[dict[str, Any]] = []
    for base_id, entry in sorted(raw.items()):
        if not isinstance(entry, dict) or not entry.get("name"):
            continue
        if entry.get("domain") not in {"item", "flask", "charm"}:
            continue
        if entry.get("release_state") == "unreleased":
            continue
        item_class = str(entry.get("item_class") or "Other")
        slot = _slug(item_class)
        tags = sorted(str(t) for t in (entry.get("tags") or []))
        rec = {
            "name": str(entry["name"]),
            "base_id": str(base_id),
            "slot": slot,
            "type": item_class,
            "sub_type": "",
            "item_class": item_class,
            "drop_level": int(entry.get("drop_level") or 1),
            "socket_limit": int((entry.get("properties") or {}).get("sockets") or 0),
            "spirit": (entry.get("properties") or {}).get("spirit"),
            "charm_limit": None,
            "tags": tags,
            "requirements": entry.get("requirements") or {},
            "implicits": ", ".join(str(x) for x in (entry.get("implicits") or [])),
            "implicit_mod_types": [],
            "weapon": entry.get("properties") if "Weapon" in item_class or "Mace" in item_class or "Sword" in item_class or "Bow" in item_class or "Staff" in item_class or "Wand" in item_class else None,
            "armour": entry.get("properties") if item_class in {"Body Armour", "Helmet", "Gloves", "Boots", "Shield", "Buckler", "Focus"} else None,
            "flask": entry.get("properties") if "Flask" in item_class else None,
            "charm": entry.get("properties") if "Charm" in item_class else None,
            "shield": entry.get("properties") if item_class in {"Shield", "Buckler"} else None,
        }
        buckets.setdefault(slot, []).append(rec)
        index_entries.append({
            "name": rec["name"],
            "base_id": rec["base_id"],
            "slot": slot,
            "type": item_class,
            "item_class": item_class,
            "drop_level": rec["drop_level"],
            "tags": tags,
        })

    for slot, rows in sorted(buckets.items()):
        (out_dir / f"{slot}.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    (out_dir / "index.json").write_text(json.dumps(index_entries, indent=2), encoding="utf-8")
    return {"bases": len(index_entries), "base_files": len(buckets)}


def _repoe_mod_pool(entry: dict[str, Any]) -> str:
    domain = str(entry.get("domain", "")).lower()
    gtype = str(entry.get("generation_type", "")).lower()
    if gtype == "corrupted":
        return "corrupted"
    if domain == "flask":
        return "flask"
    if domain == "charm":
        return "charm"
    if domain == "jewel":
        return "jewel"
    if domain in {"area", "map", "waystone"}:
        return "map"
    if domain == "item" and gtype in {"prefix", "suffix"} and not entry.get("is_essence_only"):
        return "explicit"
    return "other"


def _repoe_slot_bucket(weights: list[dict[str, Any]]) -> str:
    keys = {w["tag"] for w in weights if w["weight"] > 0}
    if keys & {"ring", "amulet", "belt"}:
        return "jewellery"
    if keys & {"body_armour", "helmet", "gloves", "boots", "shield", "buckler", "focus", "quiver"}:
        return "armour_and_offhand"
    if keys & {"sword", "axe", "mace", "claw", "dagger", "staff", "warstaff", "quarterstaff", "wand", "bow", "crossbow", "spear", "flail", "talisman", "sceptre", "two_hand_weapon", "one_hand_weapon"}:
        return "weapons"
    return "other"


def extract_mods_from_repoe(raw_repoe: Path = RAW_REPOE_ROOT, out_root: Path = PROCESSED_ROOT) -> dict[str, int]:
    """Extract mod pools, weights, rules, and augments from RePoE JSONs."""
    raw_mods = _load_json(raw_repoe / "mods.min.json", {})
    out_dir = out_root / "mods"
    explicit_dir = out_dir / "explicit_by_slot"
    out_dir.mkdir(parents=True, exist_ok=True)
    explicit_dir.mkdir(parents=True, exist_ok=True)

    pools: dict[str, list[dict[str, Any]]] = {}
    explicit_buckets: dict[str, list[dict[str, Any]]] = {"jewellery": [], "armour_and_offhand": [], "weapons": [], "other": []}
    total = 0
    for mod_id, entry in raw_mods.items():
        if not isinstance(entry, dict) or not entry.get("text"):
            continue
        pool = _repoe_mod_pool(entry)
        weights = [{"tag": str(w.get("tag", "")), "weight": int(w.get("weight") or 0)} for w in (entry.get("spawn_weights") or []) if isinstance(w, dict)]
        groups = [str(g) for g in (entry.get("groups") or [])]
        text = _clean_text(str(entry.get("text", "")))
        gtype = str(entry.get("generation_type", "")).lower()
        rec = {
            "id": str(mod_id),
            "pool": pool,
            "generation_type": gtype,
            "affix": gtype.title() if gtype in {"prefix", "suffix"} else "",
            "text": text,
            "lines": [ln.strip() for ln in text.splitlines() if ln.strip()],
            "level": int(entry.get("required_level") or 1),
            "mod_group": groups[0] if groups else str(entry.get("type") or ""),
            "mod_tags": [str(t) for t in (entry.get("implicit_tags") or [])],
            "weights": weights,
            "allowed_types": [],
            "domain": str(entry.get("domain", "")),
            "groups": groups,
            "repoe_weights": entry.get("spawn_weights") or [],
            "adds_tags": entry.get("adds_tags") or [],
            "implicit_tags": entry.get("implicit_tags") or [],
        }
        total += 1
        if pool == "explicit":
            explicit_buckets[_repoe_slot_bucket(weights)].append(rec)
        else:
            pools.setdefault(pool, []).append(rec)

    for bucket, rows in explicit_buckets.items():
        (explicit_dir / f"{bucket}.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    for pool_name, rows in pools.items():
        (out_dir / f"{pool_name}.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")

    aug_raw = _load_json(raw_repoe / "augments.json", {})
    aug_rows: list[dict[str, Any]] = []
    for aug_id, aentry in sorted(aug_raw.items()):
        if not isinstance(aentry, dict):
            continue
        atype = _clean_text(str(aentry.get("type_name") or aentry.get("type_id") or "Augment"))
        iname = str(aug_id).rsplit("/", 1)[-1]
        for slot_name, cat in sorted((aentry.get("categories") or {}).items()):
            if not isinstance(cat, dict):
                continue
            lines = [_clean_text(str(s)) for s in (cat.get("stat_text") or [])]
            aug_rows.append({"item_name": iname, "slot": str(slot_name), "augment_type": atype, "text": " | ".join(lines), "lines": lines, "rank": None, "is_socket_bound": True})
    (out_dir / "runes_soulcores.json").write_text(json.dumps(aug_rows, indent=2), encoding="utf-8")

    item_classes = _load_json(raw_repoe / "item_classes.json", {})
    tags = _load_json(raw_repoe / "tags.json", [])
    (out_dir / "mod_rules.json").write_text(json.dumps({
        "rare_affix_caps": {"max_prefixes": 3, "max_suffixes": 3, "magic_max_prefixes": 1, "magic_max_suffixes": 1},
        "jewel_affix_caps": {"max_prefixes": 2, "max_suffixes": 2},
        "flask_charm_affix_caps": {"max_prefixes": 1, "max_suffixes": 1},
        "spawn_weight_rule": "Evaluate weights in order; first tag present on item base determines spawn weight. Weight <= 0 blocks spawn.",
        "group_exclusivity_rule": "Only one mod per mod_group may exist on an item.",
        "socket_augments_rule": "Runes, Soul Cores, and Talismans occupy item sockets.",
        "item_classes": item_classes,
        "known_tags_count": len(tags) if isinstance(tags, (list, dict)) else 0,
    }, indent=2), encoding="utf-8")
    return {"mods": total, "rune_mods": len(aug_rows)}


def extract_skills_from_repoe(raw_repoe: Path = RAW_REPOE_ROOT, out_root: Path = PROCESSED_ROOT) -> dict[str, int]:
    """Extract skills, gems, Spirit costs, and support compatibility from RePoE JSONs."""
    skill_gems, skills = _load_json(raw_repoe / "skill_gems.json", {}), _load_json(raw_repoe / "skills.json", {})
    removed_names = load_removed_1_0_gem_names(out_root)
    out_dir = out_root / "skills"
    out_dir.mkdir(parents=True, exist_ok=True)

    gems_index: list[dict[str, Any]] = []
    buckets: dict[str, list[dict[str, Any]]] = {"active_str": [], "active_dex": [], "active_int": [], "supports_str": [], "supports_dex": [], "supports_int": [], "other": []}
    for game_id, g in sorted(skill_gems.items()):
        if not isinstance(g, dict):
            continue
        base_item = g.get("base_item") if isinstance(g.get("base_item"), dict) else {}
        if base_item.get("release_state") == "unreleased":
            continue
        ge_list = g.get("grants_skills") or []
        ge_id = str(ge_list[0]) if ge_list else ""
        eff = skills.get(ge_id) if isinstance(skills.get(ge_id), dict) else {}
        is_support = bool(eff.get("is_support") or str(g.get("gem_type", "")).lower() == "support")
        color = _COLOR_MAP.get(str(g.get("color", "")).lower(), "white")
        name = str(base_item.get("display_name") or (eff.get("active_skill") or {}).get("display_name") or ge_id or game_id)
        sup_meta = eff.get("support_gem") if isinstance(eff.get("support_gem"), dict) else {}
        act_meta = eff.get("active_skill") if isinstance(eff.get("active_skill"), dict) else {}
        per_lvl = eff.get("per_level") if isinstance(eff.get("per_level"), dict) else {}
        lvl_entry = per_lvl.get("20") or per_lvl.get("1") or (next(iter(per_lvl.values()), {}) if per_lvl else {})
        costs = lvl_entry.get("cost") if isinstance(lvl_entry, dict) and isinstance(lvl_entry.get("cost"), dict) else {}
        stat_sets = eff.get("stat_sets") if isinstance(eff.get("stat_sets"), list) else []
        rec = {
            "id": str(base_item.get("id") or game_id),
            "name": name,
            "base_type_name": name,
            "granted_effect_id": ge_id,
            "variant_id": ge_id,
            "gem_type": "Support" if is_support else "Skill",
            "tier": 1,
            "natural_max_level": 20,
            "is_support": is_support,
            "color": color,
            "tags": [str(t) for t in (g.get("tags") or [])],
            "tag_string": ", ".join(str(t) for t in (g.get("tags") or [])),
            "req_str": int((g.get("requirement_weights") or {}).get("strength") or 0),
            "req_dex": int((g.get("requirement_weights") or {}).get("dexterity") or 0),
            "req_int": int((g.get("requirement_weights") or {}).get("intelligence") or 0),
            "weapon_types": [str(w) for w in (act_meta.get("weapon_restrictions") or [])],
            "cast_time": eff.get("cast_time"),
            "description": _clean_text(str(g.get("support_text") or act_meta.get("description") or "")),
            "skill_types": [str(x) for x in (act_meta.get("types") or [])],
            "require_skill_types": [str(x) for x in (sup_meta.get("allowed_types") or [])],
            "exclude_skill_types": [str(x) for x in (sup_meta.get("excluded_types") or [])],
            "add_skill_types": [str(x) for x in (sup_meta.get("added_types") or [])],
            "support_gems_only": bool(sup_meta.get("supports_gems_only", False)),
            "spirit_cost": lvl_entry.get("spirit_reservation_flat") if isinstance(lvl_entry, dict) else None,
            "mana_cost": costs.get("Mana"),
            "mana_multiplier": lvl_entry.get("mana_multiplier") if isinstance(lvl_entry, dict) else None,
            "stat_sets_count": len(stat_sets),
            "constant_stats": (stat_sets[0].get("constant_stats") or []) if stat_sets and isinstance(stat_sets[0], dict) else [],
            **classify_gem_obtainability(name, is_support, g, removed_names),
        }
        gems_index.append(rec)
        bkey = f"{'supports' if is_support else 'active'}_{color}"
        buckets[bkey if bkey in buckets else "other"].append(rec)

    for bname, rows in buckets.items():
        (out_dir / f"{bname}.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    (out_dir / "gems_index.json").write_text(json.dumps(gems_index, indent=2), encoding="utf-8")
    (out_dir / "gem_tags.json").write_text(json.dumps({"gem_tags": _load_json(raw_repoe / "gem_tags.json", {}), "active_skill_types": _load_json(raw_repoe / "active_skill_types.json", []), "keywords": _load_json(raw_repoe / "keywords.json", {})}, indent=2), encoding="utf-8")
    (out_dir / "skill_support_rules.json").write_text(json.dumps({"evaluation_rule": "RePoE active_skill.types matched against support_gem.allowed_types / excluded_types RPN expressions."}, indent=2), encoding="utf-8")
    return {"gems": len(gems_index)}


def extract_uniques_from_repoe(raw_repoe: Path = RAW_REPOE_ROOT, out_root: Path = PROCESSED_ROOT) -> dict[str, int]:
    """Extract unique item catalog metadata from RePoE `uniques.json`."""
    raw = _load_json(raw_repoe / "uniques.json", {})
    out_dir = out_root / "uniques"
    out_dir.mkdir(parents=True, exist_ok=True)

    by_slot: dict[str, list[dict[str, Any]]] = {}
    index_entries: list[dict[str, Any]] = []
    for entry in (raw.values() if isinstance(raw, dict) else raw):
        if not isinstance(entry, dict) or not entry.get("name"):
            continue
        item_class = str(entry.get("item_class") or "Other")
        slot = _slug(item_class)
        rec = {
            "name": str(entry["name"]),
            "base_type": item_class,
            "slot": slot,
            "item_class": item_class,
            "inventory_width": entry.get("inventory_width"),
            "inventory_height": entry.get("inventory_height"),
            "league": "",
            "source": "repoe",
            "requires_level": 0,
            "variants": [],
            "implicits": [],
            "explicits": [],
            "tags": [],
            "raw_text": f"{entry['name']}\n{item_class}",
        }
        by_slot.setdefault(slot, []).append(rec)
        index_entries.append({"name": rec["name"], "base_type": item_class, "slot": slot, "league": "", "requires_level": 0, "tags": []})

    for slot, rows in sorted(by_slot.items()):
        (out_dir / f"{slot}.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    (out_dir / "index.json").write_text(json.dumps(index_entries, indent=2), encoding="utf-8")
    return {"uniques": len(index_entries), "unique_files": len(by_slot)}
