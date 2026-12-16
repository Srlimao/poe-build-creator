"""Compile declarative build config.json into valid Path of Building 2 XML."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from poe2_vault.paths import PROCESSED_ROOT

DEFAULT_TARGET_VERSION = "0_1"
DEFAULT_TREE_VERSION = "1_0"

_FALLBACK_CLASS_IDS: dict[str, int] = {
    "Witch": 1,
    "Ranger": 2,
    "Duelist": 3,
    "Shadow": 4,
    "Warrior": 6,
    "Sorceress": 7,
    "Huntress": 8,
    "Mercenary": 9,
    "Monk": 10,
    "Druid": 11,
}

_FALLBACK_ASC_IDS: dict[str, tuple[int, int]] = {
    "None": (6, 0),
    "Infernalist": (1, 1), "Blood Mage": (1, 2), "Lich": (1, 3), "Abyssal Lich": (1, 4),
    "Deadeye": (2, 1), "Pathfinder": (2, 2),
    "Master at Arms": (3, 1), "Knight": (3, 2),
    "Assassin": (4, 1), "Infiltrator": (4, 2),
    "Titan": (6, 1), "Warbringer": (6, 2), "Smith of Kitava": (6, 3),
    "Stormweaver": (7, 1), "Chronomancer": (7, 2), "Disciple of Varashta": (7, 3),
    "Amazon": (8, 1), "Spirit Walker": (8, 2), "Ritualist": (8, 3),
    "Tactician": (9, 1), "Witchhunter": (9, 2), "Gemling Legionnaire": (9, 3),
    "Martial Artist": (10, 1), "Invoker": (10, 2), "Acolyte of Chayula": (10, 3),
    "Oracle": (11, 1), "Shaman": (11, 2),
}


def _resolve_class_and_asc(class_name: str, ascend_name: str, processed_root: Path) -> tuple[int, int]:
    ca_path = processed_root / "passives" / "classes_ascendancies.json"
    if ca_path.is_file():
        data = json.loads(ca_path.read_text(encoding="utf-8"))
        class_map: dict[str, int] = {}
        asc_map: dict[str, tuple[int, int]] = {}
        for cls in data.get("classes") or []:
            cid = int(cls.get("class_id", 0))
            cname = cls.get("name", "")
            if cname:
                class_map[cname] = cid
            for asc in cls.get("ascendancies") or []:
                aname = asc.get("name", "")
                if aname:
                    asc_map[aname] = (cid, int(asc.get("ascendancy_id", 0)))
        cid = class_map.get(class_name, _FALLBACK_CLASS_IDS.get(class_name, 2))
        if ascend_name and ascend_name != "None" and ascend_name in asc_map:
            return asc_map[ascend_name]
        return cid, 0

    cid = _FALLBACK_CLASS_IDS.get(class_name, 2)
    if ascend_name and ascend_name != "None" and ascend_name in _FALLBACK_ASC_IDS:
        return _FALLBACK_ASC_IDS[ascend_name]
    return cid, 0


def _gem_lookup(processed_root: Path) -> dict[str, dict[str, str]]:
    idx_path = processed_root / "skills" / "gems_index.json"
    if not idx_path.is_file():
        return {}
    lookup: dict[str, dict[str, str]] = {}
    for g in json.loads(idx_path.read_text(encoding="utf-8")):
        lookup[g["name"].lower()] = {
            "nameSpec": g["name"],
            "skillId": g.get("granted_effect_id", ""),
            "gemId": g.get("id", ""),
            "variantId": g.get("variant_id", g.get("granted_effect_id", "")),
        }
    return lookup


def build_pob_xml(config: dict[str, Any], processed_root: Path = PROCESSED_ROOT) -> str:
    """Convert a build config dictionary into formatted PoB2 <PathOfBuilding2> XML."""
    class_name = config.get("class", "Warrior")
    ascend_name = config.get("ascendancy", "None")
    class_id, ascend_id = _resolve_class_and_asc(class_name, ascend_name, processed_root)

    root = ET.Element("PathOfBuilding2")

    ET.SubElement(
        root,
        "Build",
        attrib={
            "level": str(config.get("level", 90)),
            "targetVersion": str(config.get("target_version", DEFAULT_TARGET_VERSION)),
            "className": class_name,
            "ascendClassName": ascend_name,
            "mainSocketGroup": str(config.get("main_socket_group", 1)),
            "characterLevelAutoMode": "false",
        },
    )

    specs = config.get("tree_specs")
    if specs:
        active_idx = next((i for i, s in enumerate(specs, start=1) if s.get("active")), len(specs))
        tree_el = ET.SubElement(root, "Tree", attrib={"activeSpec": str(active_idx)})
        for s in specs:
            s_nodes = ",".join(str(n) for n in (s.get("nodes") or []))
            ET.SubElement(
                tree_el,
                "Spec",
                attrib={
                    "title": s.get("title", "Default"),
                    "treeVersion": s.get("tree_version", config.get("tree_version", DEFAULT_TREE_VERSION)),
                    "classId": str(class_id),
                    "ascendClassId": str(ascend_id),
                    "nodes": s_nodes,
                },
            )
    else:
        tree_el = ET.SubElement(root, "Tree", attrib={"activeSpec": "1"})
        nodes_str = ",".join(str(n) for n in (config.get("nodes") or []))
        ET.SubElement(
            tree_el,
            "Spec",
            attrib={
                "title": config.get("name", "Default"),
                "treeVersion": config.get("tree_version", DEFAULT_TREE_VERSION),
                "classId": str(class_id),
                "ascendClassId": str(ascend_id),
                "nodes": nodes_str,
            },
        )

    skills_el = ET.SubElement(root, "Skills", attrib={"activeSkillSet": "1"})
    skill_set = ET.SubElement(skills_el, "SkillSet", attrib={"id": "1"})
    gems_map = _gem_lookup(processed_root)
    for grp in config.get("skills") or []:
        s_attrib = {
            "enabled": str(grp.get("enabled", True)).lower(),
            "includeInFullDPS": str(grp.get("include_in_full_dps", True)).lower(),
            "label": grp.get("label", ""),
            "slot": grp.get("slot", ""),
            "mainActiveSkill": str(grp.get("main_active_skill", 1)),
            "mainActiveSkillCalcs": str(grp.get("main_active_skill", 1)),
        }
        s_el = ET.SubElement(skill_set, "Skill", attrib={k: v for k, v in s_attrib.items() if v != ""})
        for gem in grp.get("gems") or []:
            gname = gem["name"]
            meta = gems_map.get(gname.lower(), {})
            g_attrib = {
                "nameSpec": meta.get("nameSpec", gname),
                "skillId": gem.get("skill_id") or meta.get("skillId", ""),
                "gemId": gem.get("gem_id") or meta.get("gemId", ""),
                "variantId": gem.get("variant_id") or meta.get("variantId", ""),
                "level": str(gem.get("level", 20)),
                "quality": str(gem.get("quality", 20)),
                "enabled": str(gem.get("enabled", True)).lower(),
                "count": str(gem.get("count", 1)),
            }
            gem_el = ET.SubElement(s_el, "Gem", attrib={k: v for k, v in g_attrib.items() if v != ""})
            stat_set = gem.get("stat_set")
            if stat_set is not None and g_attrib.get("skillId"):
                stat_set_calcs = gem.get("stat_set_calcs", stat_set)
                ET.SubElement(
                    gem_el,
                    "StatSetIndex",
                    attrib={"grantedEffect": g_attrib["skillId"], "index": str(stat_set)},
                )
                ET.SubElement(
                    gem_el,
                    "StatSetCalcsIndex",
                    attrib={"grantedEffect": g_attrib["skillId"], "index": str(stat_set_calcs)},
                )

    items_el = ET.SubElement(root, "Items", attrib={"activeItemSet": "1"})
    item_set = ET.SubElement(items_el, "ItemSet", attrib={"id": "1", "useSecondWeaponSet": "false"})
    for idx, (slot, raw_item) in enumerate((config.get("items") or {}).items(), start=1):
        item_el = ET.SubElement(items_el, "Item", attrib={"id": str(idx)})
        item_el.text = f"\n{raw_item.strip()}\n"
        ET.SubElement(item_set, "Slot", attrib={"name": slot, "itemId": str(idx)})

    cfg_el = ET.SubElement(root, "Config", attrib={"activeConfigSet": "1"})
    cfg_set = ET.SubElement(cfg_el, "ConfigSet", attrib={"id": "1"})
    for k, v in (config.get("config") or {}).items():
        if isinstance(v, bool):
            ET.SubElement(cfg_set, "Input", attrib={"name": k, "boolean": str(v).lower()})
        elif isinstance(v, (int, float)):
            ET.SubElement(cfg_set, "Input", attrib={"name": k, "number": str(v)})
        elif isinstance(v, str):
            ET.SubElement(cfg_set, "Input", attrib={"name": k, "string": v})

    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="unicode")
