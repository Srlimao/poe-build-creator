"""Audit the synced PoE2 workspace for 1.0 / major-patch schema or version drift."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.table import Table

from poe2_vault.extract.mods_extractor import POB2_MOD_FILES
from poe2_vault.extract.skills_extractor import SKILL_FILES
from poe2_vault.paths import MANIFEST_PATH, POB_SRC_ROOT, PROCESSED_ROOT, VAULT_ROOT, get_local_pob2_install
from poe2_vault.pob.xml_builder import DEFAULT_TARGET_VERSION, DEFAULT_TREE_VERSION, _FALLBACK_ASC_IDS, _FALLBACK_CLASS_IDS

_IGNORED_MOD_LUA = {"ModCache.lua", "ModRunes.lua", "ModScalability.lua"}
_IGNORED_SKILL_LUA = {"SkillAssets.lua"}
_LARGE_JSON_BYTES = 5_000_000


def _read_game_versions(gv_path: Path) -> dict[str, str]:
    out = {"live_target_version": "unknown", "latest_tree_version": "unknown"}
    if not gv_path.is_file():
        return out
    text = gv_path.read_text(encoding="utf-8", errors="replace")
    m_live = re.search(r'liveTargetVersion\s*=\s*"([^"]+)"', text)
    if m_live:
        out["live_target_version"] = m_live.group(1)
    m_list = re.search(r"treeVersionList\s*=\s*\{([^}]+)\}", text, re.S)
    if m_list:
        versions = re.findall(r'"([^"]+)"', m_list.group(1))
        if versions:
            out["latest_tree_version"] = versions[-1]
    return out


def _read_manifest_version(manifest_xml: Path) -> str:
    if not manifest_xml.is_file():
        return "unknown"
    m = re.search(r'number="([^"]+)"', manifest_xml.read_text(encoding="utf-8", errors="replace"))
    return m.group(1) if m else "unknown"


def _load_gitignore_lines() -> set[str]:
    gi = VAULT_ROOT / ".gitignore"
    if not gi.is_file():
        return set()
    return {line.strip().lstrip("/") for line in gi.read_text(encoding="utf-8").splitlines() if line.strip() and not line.lstrip().startswith("#")}


def run_release_audit(as_json: bool = False) -> dict[str, Any]:
    """Inspect synced PoB2 data for new versions, classes, Lua files, and large JSONs."""
    src_dir = POB_SRC_ROOT / "src"
    gv_src = _read_game_versions(src_dir / "GameVersions.lua")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")) if MANIFEST_PATH.is_file() else {}
    manifest_tree = (manifest.get("pob") or {}).get("latest_tree_version", "unknown")

    actions: list[str] = []
    if gv_src["latest_tree_version"] not in {"unknown", DEFAULT_TREE_VERSION}:
        actions.append(f"Update DEFAULT_TREE_VERSION in xml_builder.py and _template/config.json ({DEFAULT_TREE_VERSION} -> {gv_src['latest_tree_version']}).")
    if gv_src["live_target_version"] not in {"unknown", DEFAULT_TARGET_VERSION}:
        actions.append(f"Update DEFAULT_TARGET_VERSION in xml_builder.py ({DEFAULT_TARGET_VERSION} -> {gv_src['live_target_version']}).")
    if manifest_tree not in {"unknown", gv_src["latest_tree_version"]}:
        actions.append(f"Re-run `poe2-sync` (manifest tree {manifest_tree} != pob-src tree {gv_src['latest_tree_version']}).")

    # Classes & Ascendancies
    missing_classes: list[str] = []
    missing_ascendancies: list[str] = []
    ca_path = PROCESSED_ROOT / "passives" / "classes_ascendancies.json"
    if ca_path.is_file():
        ca_data = json.loads(ca_path.read_text(encoding="utf-8"))
        for cls in ca_data.get("classes") or []:
            cname = cls.get("name", "")
            if cname and cname not in _FALLBACK_CLASS_IDS:
                missing_classes.append(cname)
            for asc in cls.get("ascendancies") or []:
                aname = asc.get("name", "")
                if aname and aname not in _FALLBACK_ASC_IDS:
                    missing_ascendancies.append(aname)
    if missing_classes or missing_ascendancies:
        actions.append(f"Add new fallback class/ascendancy IDs to xml_builder.py: classes={missing_classes}, ascendancies={missing_ascendancies}.")

    # Unmapped Mod*.lua & Skills/*.lua
    data_dir = src_dir / "Data"
    unmapped_mod_files = sorted(
        p.name for p in data_dir.glob("Mod*.lua")
        if p.name not in POB2_MOD_FILES and p.name not in _IGNORED_MOD_LUA
    ) if data_dir.is_dir() else []
    skills_dir = data_dir / "Skills"
    unmapped_skill_files = sorted(
        p.name for p in skills_dir.glob("*.lua")
        if p.name not in SKILL_FILES and p.name not in _IGNORED_SKILL_LUA
    ) if skills_dir.is_dir() else []
    if unmapped_mod_files:
        actions.append(f"Inspect new Data/Mod*.lua files for mods_extractor.py: {unmapped_mod_files}.")
    if unmapped_skill_files:
        actions.append(f"Inspect new Data/Skills/*.lua files for skills_extractor.py: {unmapped_skill_files}.")

    # Large JSONs > 5 MB
    ignored = _load_gitignore_lines()
    unignored_large_files: list[str] = []
    if PROCESSED_ROOT.is_dir():
        for jp in sorted(PROCESSED_ROOT.rglob("*.json")):
            if jp.stat().st_size > _LARGE_JSON_BYTES:
                rel = jp.relative_to(VAULT_ROOT).as_posix()
                if rel not in ignored:
                    unignored_large_files.append(rel)
    if unignored_large_files:
        actions.append(f"Add >5MB processed JSONs to .gitignore: {unignored_large_files}.")

    # Local PoB2 comparison
    local_dir = get_local_pob2_install()
    local_info: dict[str, Any] = {"installed": local_dir is not None}
    if local_dir is not None:
        local_gv = _read_game_versions(local_dir / "GameVersions.lua")
        local_ver = _read_manifest_version(local_dir / "manifest.xml")
        local_info.update({
            "path": str(local_dir),
            "pob_version": local_ver,
            "latest_tree_version": local_gv["latest_tree_version"],
            "live_target_version": local_gv["live_target_version"],
        })
        pob_src_ver = (manifest.get("pob") or {}).get("pob_version", "unknown")
        if local_gv["latest_tree_version"] != "unknown" and local_gv["latest_tree_version"] != gv_src["latest_tree_version"]:
            actions.append(f"Local PoB2 tree ({local_gv['latest_tree_version']}) differs from pob-src ({gv_src['latest_tree_version']}); consider `poe2-sync --local`.")
        elif local_ver != "unknown" and pob_src_ver != "unknown" and local_ver != pob_src_ver:
            actions.append(f"Local PoB2 version ({local_ver}) differs from pob-src ({pob_src_ver}).")

    report = {
        "status": "ACTION_NEEDED" if actions else "OK",
        "versions": {
            "pob_src_tree": gv_src["latest_tree_version"],
            "pob_src_target": gv_src["live_target_version"],
            "xml_builder_tree": DEFAULT_TREE_VERSION,
            "xml_builder_target": DEFAULT_TARGET_VERSION,
            "manifest_tree": manifest_tree,
        },
        "missing_classes": missing_classes,
        "missing_ascendancies": missing_ascendancies,
        "unmapped_mod_files": unmapped_mod_files,
        "unmapped_skill_files": unmapped_skill_files,
        "unignored_large_files": unignored_large_files,
        "local_pob2": local_info,
        "actions": actions,
    }

    if as_json:
        print(json.dumps(report, indent=2))
    else:
        console = Console()
        tbl = Table(title=f"PoE2 Release Audit -> {report['status']}")
        tbl.add_column("Check")
        tbl.add_column("Result")
        tbl.add_row("Tree Version (pob-src / xml_builder)", f"{gv_src['latest_tree_version']} / {DEFAULT_TREE_VERSION}")
        tbl.add_row("Target Version (pob-src / xml_builder)", f"{gv_src['live_target_version']} / {DEFAULT_TARGET_VERSION}")
        tbl.add_row("New Classes / Ascendancies", f"{len(missing_classes)} / {len(missing_ascendancies)}")
        tbl.add_row("Unmapped Mod / Skill Lua Files", f"{len(unmapped_mod_files)} / {len(unmapped_skill_files)}")
        tbl.add_row("Unignored >5MB JSONs", str(len(unignored_large_files)))
        if local_info["installed"]:
            tbl.add_row("Local PoB2 Install", f"v{local_info['pob_version']} (tree {local_info['latest_tree_version']})")
        console.print(tbl)
        for act in actions:
            console.print(f"[yellow]- {act}[/yellow]")
    return report
