"""LuaJIT bridge for loading Path of Building (PoE2) Lua data tables cleanly."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import lupa.luajit21 as lj

from poe2_vault.paths import POB_SRC_ROOT

_HELPER_PRELUDE = """
function copyTable(tbl, noRecurse)
    if type(tbl) ~= "table" then return tbl end
    local out = {}
    for k, v in pairs(tbl) do
        if not noRecurse and type(v) == "table" then
            out[k] = copyTable(v, false)
        else
            out[k] = v
        end
    end
    return out
end
function makeMod(modName, modType, modVal, flags, keywordFlags, ...)
    return { name = modName, type = modType, value = modVal, flags = flags or 0, keywordFlags = keywordFlags or 0, tags = {...} }
end
function makeFlag(modName, ...)
    return makeMod(modName, "FLAG", true, 0, 0, ...)
end
function makeSkillMod(modName, modType, modVal, flags, keywordFlags, ...)
    return makeMod(modName, modType, modVal, flags, keywordFlags, ...)
end
function makeFlagMod(modName, ...)
    return makeMod(modName, "FLAG", true, 0, 0, ...)
end
function makeSkillDataMod(dataKey, dataValue, ...)
    return makeMod("SkillData", "LIST", { key = dataKey, value = dataValue }, 0, 0, ...)
end
function isValueInTable(tbl, val)
    for k, v in pairs(tbl) do
        if v == val then return k end
    end
    return nil
end
function isValueInArray(tbl, val)
    for i, v in ipairs(tbl) do
        if v == val then return i end
    end
    return nil
end
function pairsSortByKey(t, f)
    local sortedKeys = {}
    for key in pairs(t) do table.insert(sortedKeys, key) end
    table.sort(sortedKeys, f)
    local i = 0
    return function()
        i = i + 1
        if sortedKeys[i] == nil then return nil end
        return sortedKeys[i], t[sortedKeys[i]]
    end
end
function round(val, dec)
    if dec then
        return math.floor(val * 10 ^ dec + 0.5) / 10 ^ dec
    end
    return math.floor(val + 0.5)
end
data = data or { global = {}, itemMods = { Exclusive = {} } }
"""


def create_pob_lua_runtime(pob_src: Path = POB_SRC_ROOT) -> lj.LuaRuntime:
    """Create a LuaJIT runtime initialized with PoB2 Data/Global.lua constants."""
    lua = lj.LuaRuntime(unpack_returned_tuples=True)
    src_dir = pob_src / "src"
    rt_dir = pob_src / "runtime" / "lua"
    pkg_path = f"{src_dir.as_posix()}/?.lua;{rt_dir.as_posix()}/?.lua;{rt_dir.as_posix()}/?/init.lua"
    lua.execute(f'package.path = {pkg_path!r} .. ";" .. package.path')
    lua.execute(_HELPER_PRELUDE)
    global_lua = src_dir / "Data" / "Global.lua"
    if global_lua.is_file():
        lua.execute(global_lua.read_text(encoding="utf-8", errors="replace"))
    return lua


def lua_to_python(value: Any) -> Any:
    """Recursively convert LuaJIT tables to Python dicts or lists."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if lj.lua_type(value) != "table":
        return str(value)

    items = list(value.items())
    if not items:
        return {}
    int_keys = [k for k, _ in items if isinstance(k, int)]
    if len(int_keys) == len(items):
        min_k, max_k = min(int_keys), max(int_keys)
        if min_k == 1 and max_k == len(items):
            ordered = sorted(items, key=lambda pair: pair[0])
            return [lua_to_python(v) for _, v in ordered]
    return {str(k) if not isinstance(k, (str, int)) else k: lua_to_python(v) for k, v in items}


def eval_lua_file(lua: lj.LuaRuntime, file_path: Path) -> Any:
    """Execute a Lua file returning a table and convert to Python."""
    code = file_path.read_text(encoding="utf-8", errors="replace")
    result = lua.execute(code)
    return lua_to_python(result)


def eval_lua_populator(lua: lj.LuaRuntime, file_path: Path, *extra_args: Any) -> Any:
    """Execute a Lua file that returns either a table or a `function(tbl, ...)` populator."""
    code = file_path.read_text(encoding="utf-8", errors="replace")
    res = lua.execute(code)
    if lj.lua_type(res) == "function":
        tbl = lua.table()
        out = res(tbl, *extra_args)
        if out is not None:
            return lua_to_python(out)
        return lua_to_python(tbl)
    return lua_to_python(res)
