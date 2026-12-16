"""Compile declarative build config.json into valid Path of Building XML."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from poe1_vault.paths import PROCESSED_ROOT

CLASS_IDS: dict[str, int] = {
    "Scion": 0,
    "Marauder": 1,
    "Ranger": 2,
    "Witch": 3,
    "Duelist": 4,
    "Templar": 5,
    "Shadow": 6,
}

ASCENDANCY_IDS: dict[str, tuple[int, int]] = {
    "None": (0, 0),
    "Ascendant": (0, 1),
    "Juggernaut": (1, 1), "Berserker": (1, 2), "Chieftain": (1, 3),
    "Warden": (2, 1), "Deadeye": (2, 2), "Pathfinder": (2, 3),
    "Occultist": (3, 1), "Elementalist": (3, 2), "Necromancer": (3, 3),
    "Slayer": (4, 1), "Gladiator": (4, 2), "Champion": (4, 3),
    "Inquisitor": (5, 1), "Hierophant": (5, 2), "Guardian": (5, 3),
    "Assassin": (6, 1), "Trickster": (6, 2), "Saboteur": (6, 3),
}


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
            "variantId": g.get("granted_effect_id", ""),
        }
    return lookup


def build_pob_xml(config: dict[str, Any], processed_root: Path = PROCESSED_ROOT) -> str:
    """Convert a build config dictionary into formatted PoB <PathOfBuilding> XML."""
    class_name = config.get("class", "Marauder")
    ascend_name = config.get("ascendancy", "None")
    class_id = CLASS_IDS.get(class_name, 1)
    asc_pair = ASCENDANCY_IDS.get(ascend_name, (class_id, 0))
    if asc_pair[1] != 0:
        class_id, ascend_id = asc_pair
    else:
        ascend_id = 0

    pantheon = config.get("pantheon") or {}
    root = ET.Element("PathOfBuilding")

    ET.SubElement(
        root,
        "Build",
        attrib={
            "level": str(config.get("level", 90)),
            "targetVersion": "3_0",
            "className": class_name,
            "ascendClassName": ascend_name,
            "bandit": config.get("bandit", "None"),
            "pantheonMajorGod": pantheon.get("major", "None"),
            "pantheonMinorGod": pantheon.get("minor", "None"),
            "mainSocketGroup": str(config.get("main_socket_group", 1)),
            "characterLevelAutoMode": "false",
        },
    )

    # Tree
    tree_el = ET.SubElement(root, "Tree", attrib={"activeSpec": "1"})
    nodes_str = ",".join(str(n) for n in (config.get("nodes") or []))
    masteries = config.get("mastery_effects") or {}
    mastery_str = ",".join(f"{{{k},{v}}}" for k, v in masteries.items())
    ET.SubElement(
        tree_el,
        "Spec",
        attrib={
            "title": config.get("name", "Default"),
            "treeVersion": config.get("tree_version", "3_30"),
            "classId": str(class_id),
            "ascendClassId": str(ascend_id),
            "nodes": nodes_str,
            "masteryEffects": mastery_str,
        },
    )

    # Skills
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
                "variantId": meta.get("variantId", ""),
                "level": str(gem.get("level", 20)),
                "quality": str(gem.get("quality", 20)),
                "enabled": str(gem.get("enabled", True)).lower(),
                "count": str(gem.get("count", 1)),
            }
            ET.SubElement(s_el, "Gem", attrib={k: v for k, v in g_attrib.items() if v != ""})

    # Items
    items_el = ET.SubElement(root, "Items", attrib={"activeItemSet": "1"})
    item_set = ET.SubElement(items_el, "ItemSet", attrib={"id": "1", "useSecondWeaponSet": "false"})
    for idx, (slot, raw_item) in enumerate((config.get("items") or {}).items(), start=1):
        item_el = ET.SubElement(items_el, "Item", attrib={"id": str(idx)})
        item_el.text = f"\n{raw_item.strip()}\n"
        ET.SubElement(item_set, "Slot", attrib={"name": slot, "itemId": str(idx)})

    # Config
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
