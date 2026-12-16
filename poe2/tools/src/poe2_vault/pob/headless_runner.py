"""Headless Path of Building 2 calculation engine runner."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import lupa.luajit21 as lj

from poe2_vault.pob.engine_snapshot import resolve_engine_root
from poe2_vault.pob.headless_shims import install_headless_shims
from poe2_vault.pob.share_code_codec import encode_share_code

_CACHED_RUNTIME: tuple[lj.LuaRuntime, Path] | None = None


def _get_runtime(pob_src: Path | None = None, engine: str = "auto") -> lj.LuaRuntime:
    global _CACHED_RUNTIME
    resolved_src = pob_src if pob_src is not None else resolve_engine_root(engine)
    src_dir = (resolved_src / "src").resolve()
    if not (src_dir / "HeadlessWrapper.lua").is_file():
        raise FileNotFoundError(
            f"HeadlessWrapper.lua not found at {src_dir}. Run `poe2-sync` or `poe2-pob engine-snapshot` first."
        )

    if _CACHED_RUNTIME is not None and _CACHED_RUNTIME[1] == src_dir:
        return _CACHED_RUNTIME[0]

    prev_cwd = Path.cwd()
    os.chdir(src_dir)
    try:
        lua = lj.LuaRuntime(unpack_returned_tuples=True)
        user_dir = (resolved_src / ".headless_user").resolve()
        install_headless_shims(lua, resolved_src, user_dir)
        lua.execute((src_dir / "HeadlessWrapper.lua").read_text(encoding="utf-8", errors="replace"))
        prompt = lua.globals()["__mainObject__"]["promptMsg"]
        if prompt:
            raise RuntimeError(f"PoB2 HeadlessWrapper startup error: {prompt}")
    finally:
        os.chdir(prev_cwd)

    _CACHED_RUNTIME = (lua, src_dir)
    return lua


_STAT_KEYS = {
    "offence": [
        "TotalDPS", "CombinedDPS", "FullDPS", "AverageDamage", "Speed",
        "HitChance", "CritChance", "CritMultiplier", "TotalDotDPS",
        "IgniteDPS", "PoisonDPS", "BleedDPS", "ManaCost", "SpiritCost",
    ],
    "defence": [
        "Life", "LifeUnreserved", "EnergyShield", "Mana", "ManaUnreserved",
        "ManaUnreservedPercent", "Spirit", "SpiritReserved", "SpiritUnreserved",
        "Armour", "Evasion", "DeflectionRating", "DeflectChance", "DeflectEffect",
        "BlockChance", "FireResist", "ColdResist", "LightningResist", "ChaosResist",
        "FireResistOverCap", "ColdResistOverCap", "LightningResistOverCap", "ChaosResistOverCap",
        "PhysicalMaximumHitTaken", "FireMaximumHitTaken", "ColdMaximumHitTaken",
        "LightningMaximumHitTaken", "ChaosMaximumHitTaken", "TotalEHP",
        "LifeRegenRecovery", "NetLifeRegen", "EffectiveMovementSpeedMod",
    ],
    "attributes": ["Str", "Dex", "Int"],
}


def _extract_calc_result(build: Any, fallback_name: str) -> dict[str, Any]:
    """Read Offence, Defence, and Attribute metrics from an active PoB2 build object."""
    calcs_tab = build["calcsTab"]
    output = calcs_tab["mainOutput"]
    main_env = calcs_tab["mainEnv"]

    result: dict[str, Any] = {
        "build_name": str(build["buildName"] or fallback_name),
        "level": int(build["characterLevel"] or 1),
        "class": str(build["spec"]["curClassName"] or ""),
        "ascendancy": str(build["spec"]["curAscendClassName"] or ""),
    }
    try:
        result["active_skill"] = str(main_env["player"]["mainSkill"]["activeEffect"]["grantedEffect"]["name"])
    except Exception:
        result["active_skill"] = ""

    for section, keys in _STAT_KEYS.items():
        sec_dict: dict[str, Any] = {}
        for k in keys:
            val = output[k]
            if isinstance(val, (int, float)):
                sec_dict[k] = round(float(val), 2)
            elif val is not None:
                sec_dict[k] = val
        result[section] = sec_dict
    return result


def _normalize_character_payload(payload: dict[str, Any] | str) -> tuple[dict[str, Any], str]:
    """Unwrap and sanitize a PoE2 character JSON payload for ImportTab.lua."""
    raw = json.loads(payload) if isinstance(payload, str) else payload
    if not isinstance(raw, dict):
        raise ValueError("Character JSON payload must be a JSON object.")
    char = dict(raw["character"]) if isinstance(raw.get("character"), dict) else dict(raw)

    char_name = str(char.get("name") or "Imported Character")
    char.setdefault("name", char_name)
    char.setdefault("level", 1)
    char.setdefault("class", "Warrior")
    char.setdefault("league", "Standard")
    char["equipment"] = list(char.get("equipment") or [])
    char["skills"] = [
        {**s, "properties": list(s.get("properties") or [])} if isinstance(s, dict) else s
        for s in (char.get("skills") or [])
    ]
    char["jewels"] = list(char.get("jewels") or [])

    passives = dict(char.get("passives") or {})
    passives["hashes"] = list(passives.get("hashes") or [])
    passives["specialisations"] = dict(passives.get("specialisations") or {})
    passives["skill_overrides"] = dict(passives.get("skill_overrides") or {})
    passives["jewel_data"] = dict(passives.get("jewel_data") or {})
    passives["quest_stats"] = list(passives.get("quest_stats") or [])
    passives["mastery_effects"] = dict(passives.get("mastery_effects") or {})
    char["passives"] = passives
    return char, char_name


def calculate_build(
    xml_text: str,
    name: str = "Build",
    pob_src: Path | None = None,
    engine: str = "auto",
) -> dict[str, Any]:
    """Load PoB2 XML in HeadlessWrapper and extract exact calculated Offence/Defence metrics."""
    resolved_src = pob_src if pob_src is not None else resolve_engine_root(engine)
    src_dir = (resolved_src / "src").resolve()
    prev_cwd = Path.cwd()
    lua = _get_runtime(resolved_src, engine=engine)
    os.chdir(src_dir)
    try:
        g = lua.globals()
        g["loadBuildFromXML"](xml_text, name)
        g["runCallback"]("OnFrame")
        return _extract_calc_result(g["build"], name)
    finally:
        os.chdir(prev_cwd)


_LUA_IMPORT_CHARACTER_FN = """
function(charJson, buildName)
    if GlobalCache and GlobalCache.cachedData then
        wipeGlobalCache()
    end
    __mainObject__.main:SetMode("BUILD", false, buildName)
    runCallback("OnFrame")
    local dkjson = require "dkjson"
    local input = dkjson.decode(charJson)
    if not input then
        error("Failed to decode character JSON in PoB2 Lua")
    end
    if input.character then
        input = input.character
    end
    build.importTab:ImportItemsAndSkills(input)
    build.importTab:ImportPassiveTreeAndJewels(input)
    runCallback("OnFrame")
    return build:SaveDB("code")
end
"""


def import_character_json(
    char_payload: dict[str, Any] | str,
    name: str | None = None,
    pob_src: Path | None = None,
    engine: str = "auto",
    calculate: bool = False,
) -> dict[str, Any]:
    """Import a PoE2 API character JSON via headless PoB2 into XML, share code, and optional calcs."""
    normalized, detected_name = _normalize_character_payload(char_payload)
    build_name = name or detected_name
    char_json_str = json.dumps(normalized)

    resolved_src = pob_src if pob_src is not None else resolve_engine_root(engine)
    src_dir = (resolved_src / "src").resolve()
    prev_cwd = Path.cwd()
    lua = _get_runtime(resolved_src, engine=engine)
    os.chdir(src_dir)
    try:
        importer = lua.eval(_LUA_IMPORT_CHARACTER_FN)
        xml_text = importer(char_json_str, build_name)
        if not xml_text or not str(xml_text).strip():
            raise RuntimeError("PoB2 SaveDB returned empty XML after character import.")
        xml_str = str(xml_text)
        calc = _extract_calc_result(lua.globals()["build"], build_name) if calculate else None
        return {
            "name": build_name,
            "xml": xml_str,
            "share_code": encode_share_code(xml_str),
            "calc": calc,
        }
    finally:
        os.chdir(prev_cwd)
