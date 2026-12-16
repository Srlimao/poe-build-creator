"""Extract PoE2 world/combat datasets: bosses, quest rewards, minions, spectres, areas, monster stats."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import lupa.luajit21 as lj

from poe2_vault.extract.lua_loader import create_pob_lua_runtime, eval_lua_file, eval_lua_populator, lua_to_python
from poe2_vault.paths import POB_SRC_ROOT, PROCESSED_ROOT, RAW_REPOE_ROOT


def _extract_minions_table(lua: Any, fpath: Path) -> dict[str, Any]:
    if not fpath.is_file():
        return {}
    code = fpath.read_text(encoding="utf-8", errors="replace")
    fn = lua.execute(code)
    if lj.lua_type(fn) == "function":
        res = fn(lua.globals()["makeMod"], lua.globals()["makeFlag"])
        if res is not None:
            return lua_to_python(res) or {}
    return lua_to_python(fn) if lj.lua_type(fn) == "table" else {}


def extract_world(
    pob_src: Path = POB_SRC_ROOT,
    raw_repoe: Path = RAW_REPOE_ROOT,
    out_root: Path = PROCESSED_ROOT,
    use_pob: bool = True,
) -> dict[str, int]:
    """Extract bosses, quest rewards, minions, spectres, world areas, and monster stats."""
    out_dir = out_root / "world"
    out_dir.mkdir(parents=True, exist_ok=True)
    data_dir = pob_src / "src" / "Data"
    has_pob = use_pob and (data_dir / "Global.lua").is_file()
    lua = create_pob_lua_runtime(pob_src) if has_pob else None

    bosses_raw = eval_lua_populator(lua, data_dir / "Bosses.lua") if lua and (data_dir / "Bosses.lua").is_file() else {}
    boss_skills = eval_lua_file(lua, data_dir / "BossSkills.lua") if lua and (data_dir / "BossSkills.lua").is_file() else {}
    boss_presets = {
        "presets": [
            {"id": "None", "label": "Standard Enemy", "ele_res": 0, "chaos_res": 0, "curse_effect_more": 0, "exposure_effect_more": 0},
            {"id": "Boss", "label": "Standard Boss", "curse_effect_more": -50, "exposure_effect_more": -50},
            {"id": "Pinnacle", "label": "Guardian / Pinnacle Boss", "ele_res": 50, "chaos_res": 0, "curse_effect_more": -50, "exposure_effect_more": -50},
            {"id": "Uber", "label": "Uber Pinnacle Boss", "ele_res": 50, "chaos_res": 0, "curse_effect_more": -50, "exposure_effect_more": -50, "damage_taken_mult": 0.3},
        ],
        "bosses": bosses_raw if isinstance(bosses_raw, dict) else {},
        "boss_skills": boss_skills if isinstance(boss_skills, dict) else {},
    }
    (out_dir / "bosses.json").write_text(json.dumps(boss_presets, indent=2), encoding="utf-8")

    quest_rewards = eval_lua_file(lua, data_dir / "QuestRewards.lua") if lua and (data_dir / "QuestRewards.lua").is_file() else []
    (out_dir / "quest_rewards.json").write_text(json.dumps(quest_rewards, indent=2), encoding="utf-8")

    minions = _extract_minions_table(lua, data_dir / "Minions.lua") if lua else {}
    spectres = _extract_minions_table(lua, data_dir / "Spectres.lua") if lua else {}
    (out_dir / "minions.json").write_text(json.dumps(minions, indent=2), encoding="utf-8")
    (out_dir / "spectres.json").write_text(json.dumps(spectres, indent=2), encoding="utf-8")

    world_areas_pob = eval_lua_populator(lua, data_dir / "WorldAreas.lua") if lua and (data_dir / "WorldAreas.lua").is_file() else {}
    world_areas_repoe = json.loads((raw_repoe / "world_areas.json").read_text(encoding="utf-8")) if (raw_repoe / "world_areas.json").is_file() else {}
    (out_dir / "world_areas.json").write_text(
        json.dumps({"pob": world_areas_pob, "repoe": world_areas_repoe}, indent=2),
        encoding="utf-8",
    )

    misc = eval_lua_file(lua, data_dir / "Misc.lua") if lua and (data_dir / "Misc.lua").is_file() else {}
    repoe_monsters = json.loads((raw_repoe / "default_monster_stats.json").read_text(encoding="utf-8")) if (raw_repoe / "default_monster_stats.json").is_file() else {}
    monster_stats = {
        "monsterEvasionTable": misc.get("monsterEvasionTable", []) if isinstance(misc, dict) else [],
        "monsterAccuracyTable": misc.get("monsterAccuracyTable", []) if isinstance(misc, dict) else [],
        "monsterLifeTable": misc.get("monsterLifeTable", []) if isinstance(misc, dict) else [],
        "monsterArmourTable": misc.get("monsterArmourTable", []) if isinstance(misc, dict) else [],
        "monsterAilmentThresholdTable": misc.get("monsterAilmentThresholdTable", []) if isinstance(misc, dict) else [],
        "monsterPoiseThresholdTable": misc.get("monsterPoiseThresholdTable", []) if isinstance(misc, dict) else [],
        "monsterDamageTable": misc.get("monsterDamageTable", []) if isinstance(misc, dict) else [],
        "repoe_default_monster_stats": repoe_monsters,
    }
    (out_dir / "monster_stats.json").write_text(json.dumps(monster_stats, indent=2), encoding="utf-8")

    return {
        "bosses": len(boss_presets["bosses"]),
        "quest_rewards": len(quest_rewards) if isinstance(quest_rewards, list) else 0,
        "minions": len(minions),
        "spectres": len(spectres),
        "world_areas": len(world_areas_pob) if isinstance(world_areas_pob, dict) else 0,
    }
