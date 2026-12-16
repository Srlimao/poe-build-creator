"""Structured PoB2 XML inspector for skills, gear, passives, and config."""

from __future__ import annotations

import sqlite3
import xml.etree.ElementTree as ET
from typing import Any

from poe2_vault.paths import INDEX_DB_PATH


def _resolve_passives(node_ids: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "keystones": [],
        "ascendancies": [],
        "notables": [],
    }
    if node_ids and INDEX_DB_PATH.is_file():
        conn = sqlite3.connect(INDEX_DB_PATH)
        try:
            ph = ",".join("?" for _ in node_ids)
            rows = conn.execute(
                f"SELECT node_id, name, kind, ascendancy, stats_text FROM passives WHERE node_id IN ({ph})",
                node_ids,
            ).fetchall()
        finally:
            conn.close()
        for nid, nname, kind, asc, stats in sorted(rows, key=lambda r: (r[2], r[1])):
            entry = {"id": nid, "name": nname, "stats": stats}
            if kind == "keystone":
                out["keystones"].append(entry)
            elif kind == "ascendancy" and stats:
                entry["ascendancy"] = asc
                out["ascendancies"].append(entry)
            elif kind == "notable":
                out["notables"].append(entry)
    return out


def inspect_pob_xml(xml_text: str, name: str = "Build") -> dict[str, Any]:
    """Parse PoB2 XML into a clean structured summary of build, tree, skills, items, and config."""
    root = ET.fromstring(xml_text)
    build_el = root.find("Build")
    build_meta = dict(build_el.attrib) if build_el is not None else {}

    tree_el = root.find("Tree")
    active_spec_idx = int(tree_el.attrib.get("activeSpec", "1")) if tree_el is not None else 1
    specs = tree_el.findall("Spec") if tree_el is not None else []
    spec = specs[active_spec_idx - 1] if 1 <= active_spec_idx <= len(specs) else (specs[0] if specs else None)
    node_ids = [n for n in spec.attrib.get("nodes", "").split(",") if n] if spec is not None else []

    skills_el = root.find("Skills")
    skill_groups: list[dict[str, Any]] = []
    if skills_el is not None:
        active_ss = skills_el.attrib.get("activeSkillSet", "1")
        ss = skills_el.find(f"SkillSet[@id='{active_ss}']")
        if ss is None:
            ss = skills_el
        for idx, sk in enumerate(ss.findall("Skill"), start=1):
            gems = [
                {
                    "name": g.attrib.get("nameSpec", ""),
                    "level": int(g.attrib.get("level", "1") or 1),
                    "quality": int(g.attrib.get("quality", "0") or 0),
                    "enabled": g.attrib.get("enabled", "true") == "true",
                }
                for g in sk.findall("Gem")
            ]
            skill_groups.append({
                "index": idx,
                "slot": sk.attrib.get("slot", ""),
                "label": sk.attrib.get("label", ""),
                "enabled": sk.attrib.get("enabled", "true") == "true",
                "gems": gems,
            })

    items_el = root.find("Items")
    equipped: dict[str, dict[str, Any]] = {}
    jewels: dict[str, dict[str, Any]] = {}
    if items_el is not None:
        active_is = items_el.attrib.get("activeItemSet", "1")
        item_map = {
            it.attrib["id"]: [line.strip() for line in (it.text or "").strip().splitlines() if line.strip()]
            for it in items_el.findall("Item")
            if "id" in it.attrib
        }
        iset = items_el.find(f"ItemSet[@id='{active_is}']")
        if iset is None:
            iset = items_el
        for sl in iset.findall("Slot"):
            iid = sl.attrib.get("itemId", "0")
            if iid != "0" and iid in item_map:
                lines = item_map[iid]
                equipped[sl.attrib["name"]] = {"id": iid, "header": lines[:3], "lines": lines}
        if spec is not None:
            for sock in spec.findall("Sockets/Socket"):
                iid = sock.attrib.get("itemId", "0")
                if iid != "0" and iid in item_map:
                    lines = item_map[iid]
                    jewels[sock.attrib.get("nodeId", "")] = {"id": iid, "header": lines[:3], "lines": lines}

    cfg_el = root.find("Config")
    config_inputs: dict[str, Any] = {}
    if cfg_el is not None:
        active_cs = cfg_el.attrib.get("activeConfigSet", "1")
        cset = cfg_el.find(f"ConfigSet[@id='{active_cs}']")
        if cset is None:
            cset = cfg_el
        for inp in cset.findall("Input"):
            key = inp.attrib.get("name")
            if not key:
                continue
            if "boolean" in inp.attrib:
                config_inputs[key] = inp.attrib["boolean"].lower() == "true"
            elif "number" in inp.attrib:
                num = float(inp.attrib["number"])
                config_inputs[key] = int(num) if num.is_integer() else num
            elif "string" in inp.attrib:
                config_inputs[key] = inp.attrib["string"]

    return {
        "name": name,
        "build": build_meta,
        "tree": {
            "tree_version": spec.attrib.get("treeVersion", "") if spec is not None else "",
            "node_count": len(node_ids),
            "spec_count": len(specs),
            **_resolve_passives(node_ids),
        },
        "skills": skill_groups,
        "items": equipped,
        "jewels": jewels,
        "config": config_inputs,
    }
