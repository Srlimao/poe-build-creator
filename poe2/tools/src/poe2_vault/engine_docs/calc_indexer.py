"""Generate source-index.json mapping PoB2 Lua calc modules and functions to line ranges."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from poe2_vault.paths import ENGINE_DOCS_ROOT, POB_SRC_ROOT

TARGET_FILES = [
    "Modules/Calcs.lua",
    "Modules/CalcSetup.lua",
    "Modules/CalcPerform.lua",
    "Modules/CalcOffence.lua",
    "Modules/CalcDefence.lua",
    "Modules/CalcActiveSkill.lua",
    "Modules/CalcTriggers.lua",
    "Modules/CalcMirages.lua",
    "Modules/CalcTools.lua",
    "Modules/CalcBreakdown.lua",
    "Classes/ModDB.lua",
    "Classes/ModStore.lua",
    "Classes/ModList.lua",
    "Modules/ModParser.lua",
    "Modules/ModTools.lua",
    "Data/Global.lua",
]

FUNC_RE = re.compile(r"^(local\s+)?function\s+([A-Za-z0-9_.:]+)\s*\(([^)]*)\)")
SECTION_RE = re.compile(r"^--\s*([A-Z][A-Za-z0-9 /&-]{3,60})\s*$")


def build_calc_source_index(pob_src: Path = POB_SRC_ROOT, docs_root: Path = ENGINE_DOCS_ROOT) -> dict[str, Any]:
    """Scan PoB2 Lua calc & mod files and write `source-index.json`."""
    docs_root.mkdir(parents=True, exist_ok=True)
    src_dir = pob_src / "src"
    if not (src_dir / "Modules").is_dir():
        from poe2_vault.pob.engine_snapshot import resolve_engine_root

        try:
            src_dir = resolve_engine_root("auto") / "src"
        except FileNotFoundError:
            return {"indexed_files": 0}
    files_meta: dict[str, Any] = {}

    for rel in TARGET_FILES:
        fpath = src_dir / rel
        if not fpath.is_file():
            continue
        lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
        functions: list[dict[str, Any]] = []
        sections: list[dict[str, Any]] = []
        for idx, line in enumerate(lines, start=1):
            m_fn = FUNC_RE.match(line.strip())
            if m_fn:
                functions.append({
                    "name": m_fn.group(2),
                    "local": bool(m_fn.group(1)),
                    "params": m_fn.group(3).strip(),
                    "line": idx,
                })
                continue
            m_sec = SECTION_RE.match(line.strip())
            if m_sec:
                sections.append({"title": m_sec.group(1).strip(), "line": idx})

        files_meta[rel] = {
            "line_count": len(lines),
            "functions": functions[:120],
            "sections": sections[:80],
        }

    out_path = docs_root / "source-index.json"
    out_path.write_text(json.dumps(files_meta, indent=2), encoding="utf-8")
    return {"indexed_files": len(files_meta)}
