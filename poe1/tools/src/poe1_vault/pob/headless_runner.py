"""Headless Path of Building calculation engine runner."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import lupa.luajit21 as lj

from poe1_vault.paths import POB_SRC_ROOT
from poe1_vault.pob.headless_shims import install_headless_shims

_CACHED_RUNTIME: tuple[lj.LuaRuntime, Path] | None = None


def _get_runtime(pob_src: Path = POB_SRC_ROOT) -> lj.LuaRuntime:
    global _CACHED_RUNTIME
    src_dir = (pob_src / "src").resolve()
    if not (src_dir / "HeadlessWrapper.lua").is_file():
        raise FileNotFoundError(
            f"HeadlessWrapper.lua not found at {src_dir}. Run `poe-sync` first."
        )

    if _CACHED_RUNTIME is not None and _CACHED_RUNTIME[1] == src_dir:
        return _CACHED_RUNTIME[0]

    prev_cwd = Path.cwd()
    os.chdir(src_dir)
    try:
        lua = lj.LuaRuntime(unpack_returned_tuples=True)
        user_dir = (pob_src / ".headless_user").resolve()
        install_headless_shims(lua, pob_src, user_dir)
        lua.execute((src_dir / "HeadlessWrapper.lua").read_text(encoding="utf-8", errors="replace"))
        prompt = lua.globals()["__mainObject__"]["promptMsg"]
        if prompt:
            raise RuntimeError(f"PoB HeadlessWrapper startup error: {prompt}")
    finally:
        os.chdir(prev_cwd)

    _CACHED_RUNTIME = (lua, src_dir)
    return lua


_STAT_KEYS = {
    "offence": [
        "TotalDPS", "CombinedDPS", "FullDPS", "AverageDamage", "Speed",
        "HitChance", "CritChance", "CritMultiplier", "TotalDotDPS",
        "IgniteDPS", "PoisonDPS", "BleedDPS", "WithImpaleDPS", "ManaCost",
    ],
    "defence": [
        "Life", "LifeUnreserved", "EnergyShield", "Mana", "ManaUnreserved",
        "ManaUnreservedPercent", "Armour", "Evasion", "Ward",
        "FireResist", "ColdResist", "LightningResist", "ChaosResist",
        "FireResistOverCap", "ColdResistOverCap", "LightningResistOverCap", "ChaosResistOverCap",
        "SpellSuppressionChance", "BlockChance", "SpellBlockChance",
        "PhysicalMaximumHitTaken", "FireMaximumHitTaken", "ColdMaximumHitTaken",
        "LightningMaximumHitTaken", "ChaosMaximumHitTaken", "TotalEHP",
        "LifeRegenRecovery", "NetLifeRegen", "EffectiveMovementSpeedMod",
    ],
    "attributes": ["Str", "Dex", "Int"],
}


def calculate_build(xml_text: str, name: str = "Build", pob_src: Path = POB_SRC_ROOT) -> dict[str, Any]:
    """Load PoB XML in HeadlessWrapper and extract exact calculated Offence/Defence metrics."""
    src_dir = (pob_src / "src").resolve()
    prev_cwd = Path.cwd()
    lua = _get_runtime(pob_src)
    os.chdir(src_dir)
    try:
        g = lua.globals()
        g["loadBuildFromXML"](xml_text, name)
        g["runCallback"]("OnFrame")
        build = g["build"]
        calcs_tab = build["calcsTab"]
        output = calcs_tab["mainOutput"]
        main_env = calcs_tab["mainEnv"]

        result: dict[str, Any] = {
            "build_name": str(build["buildName"] or name),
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
    finally:
        os.chdir(prev_cwd)
