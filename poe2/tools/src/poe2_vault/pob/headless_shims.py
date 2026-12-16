"""Python-backed shims for running PoB2 HeadlessWrapper.lua inside lupa.luajit21."""

from __future__ import annotations

import glob
import os
import re
import time
import zlib
from pathlib import Path
from typing import Any

import lupa.luajit21 as lj

from poe2_vault.pob.pluto_desugar import desugar_pob2_lua as _desugar_pob2_lua

_START_TIME = time.monotonic()


class _FileSearchHandle:
    """Implements PoB SimpleGraphic FileSearchHandle methods."""

    def __init__(self, entries: list[Path]) -> None:
        self._entries = entries
        self._idx = 0

    def NextFile(self) -> bool:
        self._idx += 1
        return self._idx < len(self._entries)

    def GetFileName(self) -> str:
        return self._entries[self._idx].name if self._idx < len(self._entries) else ""

    def GetFileSize(self) -> int:
        p = self._entries[self._idx]
        return p.stat().st_size if p.is_file() else 0

    def GetFileModifiedTime(self) -> float:
        return self._entries[self._idx].stat().st_mtime


def _make_lua_utf8() -> str:
    return """
    local utf8 = {}
    function utf8.len(s)
        local _, count = tostring(s or ""):gsub("[^\\128-\\191]", "")
        return count
    end
    function utf8.sub(s, i, j) return string.sub(tostring(s or ""), i, j) end
    function utf8.reverse(s) return string.reverse(tostring(s or "")) end
    function utf8.find(s, p, init, plain) return string.find(tostring(s or ""), p, init, plain) end
    function utf8.gsub(s, p, r, n) return string.gsub(tostring(s or ""), p, r, n) end
    function utf8.match(s, p, init) return string.match(tostring(s or ""), p, init) end
    function utf8.gmatch(s, p) return string.gmatch(tostring(s or ""), p) end
    function utf8.lower(s) return string.lower(tostring(s or "")) end
    function utf8.upper(s) return string.upper(tostring(s or "")) end
    return utf8
    """


def install_headless_shims(lua: lj.LuaRuntime, pob_src: Path, user_dir: Path) -> None:
    """Install OS, zlib, filesystem, and lua-utf8 shims into a LuaJIT runtime."""
    src_dir = (pob_src / "src").resolve()
    rt_dir = (pob_src / "runtime").resolve()
    rt_lua = (rt_dir / "lua").resolve()
    user_dir.mkdir(parents=True, exist_ok=True)
    work_dir = {"path": str(src_dir)}

    def _inflate(data: bytes | str) -> tuple[bytes | None, str | None]:
        raw = data.encode("latin-1") if isinstance(data, str) else bytes(data)
        for wbits in (zlib.MAX_WBITS, zlib.MAX_WBITS | 16, -zlib.MAX_WBITS):
            try:
                return zlib.decompress(raw, wbits), None
            except zlib.error:
                continue
        return None, "zlib decompress failed"

    def _deflate(data: bytes | str, is_gzip: bool = False) -> tuple[bytes | None, str | None]:
        raw = data.encode("latin-1") if isinstance(data, str) else bytes(data)
        comp = zlib.compressobj(level=9, wbits=(zlib.MAX_WBITS | 16) if is_gzip else zlib.MAX_WBITS)
        return comp.compress(raw) + comp.flush(), None

    def _new_file_search(spec: str, find_dirs: bool = False) -> Any:
        entries: list[Path] = []
        for match in sorted(glob.glob(spec)):
            p = Path(match)
            if p.name in {".", ".."}:
                continue
            if (find_dirs and p.is_dir()) or (not find_dirs and p.is_file()):
                entries.append(p)
        return _FileSearchHandle(entries) if entries else None

    def _make_dir(path: str) -> bool:
        Path(path).mkdir(parents=True, exist_ok=True)
        return True

    def _set_work_dir(path: str) -> None:
        work_dir["path"] = path
        if Path(path).is_dir():
            os.chdir(path)

    def _get_time() -> int:
        return int((time.monotonic() - _START_TIME) * 1000)

    def _read_lua(filename: str) -> tuple[str | None, str | None]:
        p = Path(filename)
        if not p.is_file():
            return None, f"cannot open {filename}: No such file or directory"
        raw = p.read_text(encoding="utf-8", errors="replace")
        return _desugar_pob2_lua(raw), None

    def _apply_overrides() -> None:
        g = lua.globals()
        g["Inflate"] = _inflate
        g["Deflate"] = _deflate
        g["NewFileSearch"] = _new_file_search
        g["_pyReadLua"] = _read_lua
        g["GetScriptPath"] = lambda: str(src_dir)
        g["GetRuntimePath"] = lambda: str(rt_dir)
        g["GetUserPath"] = lambda: str(user_dir)
        g["GetWorkDir"] = lambda: work_dir["path"]
        g["SetWorkDir"] = _set_work_dir
        g["MakeDir"] = _make_dir
        g["GetTime"] = _get_time
        g["ConPrintf"] = lambda fmt, *args: None
        g["ConPrintTable"] = lambda tbl, no_rec=False: None
        g["ConExecute"] = lambda cmd: None
        g["ConClear"] = lambda: None
        g["SpawnProcess"] = lambda *a: None
        g["OpenURL"] = lambda *a: None
        g["io"]["read"] = lambda *a: ""
        lua.execute(
            r"""
            function loadfile(path)
                local code, err = _pyReadLua(path)
                if not code then return nil, err end
                return loadstring(code, "@" .. tostring(path))
            end
            if not _pyLoaderInstalled then
                _pyLoaderInstalled = true
                table.insert(package.loaders, 2, function(modname)
                    local rel = modname:gsub("%.", "/")
                    for pat in package.path:gmatch("[^;]+") do
                        local candidate = pat:gsub("%?", rel)
                        local fn, err = loadfile(candidate)
                        if fn then return fn end
                        if err and not err:match("No such file") then
                            return "\n\t" .. err
                        end
                    end
                    return "\n\tno file matching " .. modname
                end)
            end
            """
        )

    lua.execute(
        f'arg = arg or {{}}; package.path = "{src_dir.as_posix()}/?.lua;{rt_lua.as_posix()}/?.lua;{rt_lua.as_posix()}/?/init.lua;" .. package.path'
    )
    lua.execute(f'package.preload["lua-utf8"] = function()\n{_make_lua_utf8()}\nend')
    lua.execute('package.preload["Classes.CompareBuySimilar"] = function() return {} end')
    _apply_overrides()
    lua.globals()["_pyApplyOverrides"] = _apply_overrides
    lua.execute(
        """
        function dofile(path)
            local fn, err = loadfile(path)
            if not fn then error(err) end
            local res = fn()
            if path:match("_SimpleGraphic%.def%.lua") then
                _pyApplyOverrides()
            end
            return res
        end
        """
    )
