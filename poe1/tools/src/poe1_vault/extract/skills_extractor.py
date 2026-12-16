"""Extract PoB gems, active/support skill definitions, and compatibility rules."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from poe1_vault.extract.lua_loader import create_pob_lua_runtime, eval_lua_file, lua_to_python
from poe1_vault.paths import POB_SRC_ROOT, PROCESSED_ROOT, RAW_REPOE_ROOT

SKILL_FILES = [
    "act_str.lua", "act_dex.lua", "act_int.lua",
    "sup_str.lua", "sup_dex.lua", "sup_int.lua",
    "other.lua", "glove.lua", "minion.lua",
]
COLOR_MAP = {1: "str", 2: "dex", 3: "int", 4: "white"}


def _skill_type_reverse_map(lua: Any) -> dict[int, str]:
    raw = lua_to_python(lua.globals()["SkillType"])
    if not isinstance(raw, dict):
        return {}
    return {int(v): str(k) for k, v in raw.items() if isinstance(v, (int, float))}


def _decode_type_list(items: Any, rev: dict[int, str]) -> list[str]:
    if isinstance(items, list):
        return [rev.get(int(v), str(v)) for v in items if isinstance(v, (int, float))]
    if isinstance(items, dict):
        return [rev.get(int(k), str(k)) for k, flag in items.items() if flag and str(k).isdigit()]
    return []


def extract_skills(pob_src: Path = POB_SRC_ROOT, raw_repoe: Path = RAW_REPOE_ROOT, out_root: Path = PROCESSED_ROOT) -> dict[str, int]:
    """Extract PoB Gems.lua + Skills/*.lua + RePoE gem tags and support rules."""
    data_dir = pob_src / "src" / "Data"
    out_dir = out_root / "skills"
    out_dir.mkdir(parents=True, exist_ok=True)

    lua = create_pob_lua_runtime(pob_src)
    rev_skill_type = _skill_type_reverse_map(lua)

    skills_tbl = lua.table()
    for fname in SKILL_FILES:
        fpath = data_dir / "Skills" / fname
        if fpath.is_file():
            fn = lua.execute(fpath.read_text(encoding="utf-8", errors="replace"))
            if callable(fn):
                fn(skills_tbl, lua.globals()["makeSkillMod"], lua.globals()["makeFlagMod"], lua.globals()["makeSkillDataMod"])
    skills_py = lua_to_python(skills_tbl)
    if not isinstance(skills_py, dict):
        skills_py = {}

    gems_py = eval_lua_file(lua, data_dir / "Gems.lua") if (data_dir / "Gems.lua").is_file() else {}
    if not isinstance(gems_py, dict):
        gems_py = {}

    gem_by_effect: dict[str, dict[str, Any]] = {}
    special_gems: list[dict[str, Any]] = []
    gems_index: list[dict[str, Any]] = []

    for game_id, g in gems_py.items():
        if not isinstance(g, dict):
            continue
        ge_id = g.get("grantedEffectId") or ""
        tags = sorted([k for k, v in (g.get("tags") or {}).items() if v]) if isinstance(g.get("tags"), dict) else []
        eff = skills_py.get(ge_id, {})
        is_support = bool(eff.get("support"))
        name = g.get("name", ge_id)
        is_vaal = "Vaal" in name or g.get("secondaryGrantedEffectId") is not None
        is_awakened = name.startswith("Awakened ")
        is_transfigured = bool(g.get("variantId") and g.get("variantId") != g.get("grantedEffectId")) or " of " in name
        skill_types = _decode_type_list(eff.get("skillTypes"), rev_skill_type)
        req_types = _decode_type_list(eff.get("requireSkillTypes"), rev_skill_type)
        exc_types = _decode_type_list(eff.get("excludeSkillTypes"), rev_skill_type)
        add_types = _decode_type_list(eff.get("addSkillTypes"), rev_skill_type)

        rec = {
            "id": str(game_id),
            "name": name,
            "base_type_name": g.get("baseTypeName", name),
            "granted_effect_id": ge_id,
            "secondary_effect_id": g.get("secondaryGrantedEffectId", ""),
            "is_support": is_support,
            "is_transfigured": is_transfigured,
            "is_vaal": is_vaal,
            "is_awakened": is_awakened,
            "color": COLOR_MAP.get(int(eff.get("color") or 4), "white"),
            "tags": tags,
            "tag_string": g.get("tagString", ""),
            "req_str": g.get("reqStr", 0),
            "req_dex": g.get("reqDex", 0),
            "req_int": g.get("reqInt", 0),
            "cast_time": eff.get("castTime"),
            "base_effectiveness": eff.get("baseEffectiveness"),
            "incremental_effectiveness": eff.get("incrementalEffectiveness"),
            "description": eff.get("description", ""),
            "skill_types": skill_types,
            "require_skill_types": req_types,
            "exclude_skill_types": exc_types,
            "add_skill_types": add_types,
            "support_gems_only": bool(eff.get("supportGemsOnly", False)),
            "mana_multiplier": (eff.get("levels") or {}).get(20, {}).get("manaMultiplier") if isinstance(eff.get("levels"), dict) else None,
        }
        gem_by_effect[ge_id] = rec
        gems_index.append(rec)
        if is_vaal or is_awakened or is_transfigured:
            special_gems.append(rec)

    buckets: dict[str, list[dict[str, Any]]] = {
        "active_str": [], "active_dex": [], "active_int": [],
        "supports_str": [], "supports_dex": [], "supports_int": [], "other": [],
    }
    for rec in gems_index:
        prefix = "supports" if rec["is_support"] else "active"
        key = f"{prefix}_{rec['color']}"
        buckets[key if key in buckets else "other"].append(rec)

    for bname, rows in buckets.items():
        (out_dir / f"{bname}.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    (out_dir / "special_gems.json").write_text(json.dumps(special_gems, indent=2), encoding="utf-8")
    (out_dir / "gems_index.json").write_text(json.dumps(gems_index, indent=2), encoding="utf-8")

    gem_tags = json.loads((raw_repoe / "gem_tags.json").read_text(encoding="utf-8")) if (raw_repoe / "gem_tags.json").is_file() else {}
    active_types = json.loads((raw_repoe / "active_skill_types.json").read_text(encoding="utf-8")) if (raw_repoe / "active_skill_types.json").is_file() else []
    (out_dir / "gem_tags.json").write_text(json.dumps({"gem_tags": gem_tags, "active_skill_types": active_types}, indent=2), encoding="utf-8")
    (out_dir / "skill_support_rules.json").write_text(json.dumps({
        "skill_types": rev_skill_type,
        "evaluation_rule": "PoB evaluates requireSkillTypes left-to-right in RPN (AND, OR, NOT operators on SkillType stack) and rejects if any excludeSkillTypes matches active skillTypes.",
    }, indent=2), encoding="utf-8")
    return {"gems": len(gems_index), "special_gems": len(special_gems)}
