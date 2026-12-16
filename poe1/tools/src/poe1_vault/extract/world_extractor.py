"""Extract world/combat datasets: bosses, pantheons, bandits, minions, spectres, monster stats."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from poe1_vault.extract.lua_loader import create_pob_lua_runtime, eval_lua_file, lua_to_python
from poe1_vault.paths import POB_SRC_ROOT, PROCESSED_ROOT, RAW_REPOE_ROOT


def _load_minion_file(lua: Any, fpath: Path) -> dict[str, Any]:
    if not fpath.is_file():
        return {}
    fn = lua.execute(fpath.read_text(encoding="utf-8", errors="replace"))
    if callable(fn):
        res = fn(lua.globals()["makeMod"], lua.globals()["makeFlag"])
        if res is not None:
            return lua_to_python(res) or {}
    # Fallback: file assigns local minions and returns nothing or table
    return {}


def extract_world(pob_src: Path = POB_SRC_ROOT, raw_repoe: Path = RAW_REPOE_ROOT, out_root: Path = PROCESSED_ROOT) -> dict[str, int]:
    """Extract bosses, pantheons, bandits, minions, spectres, and monster stats."""
    out_dir = out_root / "world"
    out_dir.mkdir(parents=True, exist_ok=True)
    data_dir = pob_src / "src" / "Data"
    lua = create_pob_lua_runtime(pob_src)

    # Bosses (from Data/Bosses.lua + Data/BossSkills.lua + PoB preset summary)
    bosses_raw = eval_lua_file(lua, data_dir / "Bosses.lua") if (data_dir / "Bosses.lua").is_file() else {}
    boss_skills = eval_lua_file(lua, data_dir / "BossSkills.lua") if (data_dir / "BossSkills.lua").is_file() else {}
    boss_presets = {
        "presets": [
            {"id": "None", "label": "Standard Enemy", "ele_res": 0, "chaos_res": 0, "curse_effect_mult": 1.0},
            {"id": "Boss", "label": "Standard Boss", "ele_res": 40, "chaos_res": 25, "curse_effect_mult": 0.67},
            {"id": "Pinnacle", "label": "Guardian / Pinnacle Boss", "ele_res": 50, "chaos_res": 30, "curse_effect_mult": 0.34},
            {"id": "Uber", "label": "Uber Pinnacle Boss", "ele_res": 50, "chaos_res": 30, "curse_effect_mult": 0.34, "damage_taken_mult": 0.3},
        ],
        "bosses": bosses_raw if isinstance(bosses_raw, dict) else {},
        "boss_skills": boss_skills if isinstance(boss_skills, dict) else {},
    }
    (out_dir / "bosses.json").write_text(json.dumps(boss_presets, indent=2), encoding="utf-8")

    # Pantheons
    pantheons = eval_lua_file(lua, data_dir / "Pantheons.lua") if (data_dir / "Pantheons.lua").is_file() else {}
    (out_dir / "pantheons.json").write_text(json.dumps(pantheons, indent=2), encoding="utf-8")

    # Bandits (directly matching PoB CalcSetup.lua / ConfigOptions.lua for 3.25+)
    bandits = [
        {"id": "None", "label": "Kill all", "benefit": "+1 Passive Skill Point"},
        {"id": "Oak", "label": "Help Oak", "benefit": "+40 to Maximum Life"},
        {"id": "Kraityn", "label": "Help Kraityn", "benefit": "8% increased Movement Speed"},
        {"id": "Alira", "label": "Help Alira", "benefit": "+15% to all Elemental Resistances"},
    ]
    (out_dir / "bandits.json").write_text(json.dumps(bandits, indent=2), encoding="utf-8")

    # Minions & Spectres (note: Minions.lua/Spectres.lua return local minions at end? Let's inspect via helper)
    minions = _extract_minions_table(lua, data_dir / "Minions.lua")
    spectres = _extract_minions_table(lua, data_dir / "Spectres.lua")
    (out_dir / "minions.json").write_text(json.dumps(minions, indent=2), encoding="utf-8")
    (out_dir / "spectres.json").write_text(json.dumps(spectres, indent=2), encoding="utf-8")

    misc = eval_lua_file(lua, data_dir / "Misc.lua") if (data_dir / "Misc.lua").is_file() else {}
    repoe_monsters = json.loads((raw_repoe / "default_monster_stats.json").read_text(encoding="utf-8")) if (raw_repoe / "default_monster_stats.json").is_file() else {}
    monster_stats = {
        "monsterEvasionTable": misc.get("monsterEvasionTable", []) if isinstance(misc, dict) else [],
        "monsterAccuracyTable": misc.get("monsterAccuracyTable", []) if isinstance(misc, dict) else [],
        "monsterLifeTable": misc.get("monsterLifeTable", []) if isinstance(misc, dict) else [],
        "monsterArmourTable": misc.get("monsterArmourTable", []) if isinstance(misc, dict) else [],
        "monsterAilmentThresholdTable": misc.get("monsterAilmentThresholdTable", []) if isinstance(misc, dict) else [],
        "monsterDamageTable": misc.get("monsterDamageTable", []) if isinstance(misc, dict) else [],
        "repoe_default_monster_stats": repoe_monsters,
    }
    (out_dir / "monster_stats.json").write_text(json.dumps(monster_stats, indent=2), encoding="utf-8")

    return {"bosses": len(boss_presets["bosses"]), "pantheons": len(pantheons) if isinstance(pantheons, dict) else 0, "minions": len(minions), "spectres": len(spectres)}


def _extract_minions_table(lua: Any, fpath: Path) -> dict[str, Any]:
    if not fpath.is_file():
        return {}
    code = fpath.read_text(encoding="utf-8", errors="replace")
    fn = lua.execute(code)
    if callable(fn):
        res = fn(lua.globals()["makeMod"], lua.globals()["makeFlag"])
        if res is not None:
            return lua_to_python(res) or {}
    return {}
