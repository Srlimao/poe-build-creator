"""Tests for 4-way PoB2 Global Loadouts, unarmed slots, tree skills, and blended overlaps."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from poe2_vault.paths import BUILDS_POE2_ROOT
from poe2_vault.pob.build_to_pob import convert_build_file_to_pob_xml, convert_build_to_pob_xml


def _item_map(root: ET.Element) -> dict[str, str]:
    return {it.attrib["id"]: (it.text or "") for it in root.findall("./Items/Item")}


def _slot_text(iset: ET.Element, items: dict[str, str], slot_name: str) -> str | None:
    sl = iset.find(f"./Slot[@name='{slot_name}']")
    if sl is None:
        return None
    return items.get(sl.attrib.get("itemId", ""), "")


def test_pathfinder_concoction_build_loadouts_unarmed_and_tree_skill() -> None:
    target = BUILDS_POE2_ROOT / "pathfinder-explosive-concoction" / "pathfinder-explosive-concoction.build"
    xml_text, summary = convert_build_file_to_pob_xml(target)

    expected_titles = [
        "Stage 1 (Lv 1-15)",
        "Stage 2 (Lv 16-33)",
        "Stage 3 (Lv 34-55)",
        "Stage 4 (Lv 56-100)",
    ]
    assert [s["title"] for s in summary["stages"]] == expected_titles

    root = ET.fromstring(xml_text)
    assert root.find("./Tree").attrib["activeSpec"] == "4"
    assert root.find("./Skills").attrib["activeSkillSet"] == "4"
    assert root.find("./Items").attrib["activeItemSet"] == "4"
    assert root.find("./Config").attrib["activeConfigSet"] == "4"

    assert [el.attrib["title"] for el in root.findall("./Tree/Spec")] == expected_titles
    assert [el.attrib["title"] for el in root.findall("./Skills/SkillSet")] == expected_titles
    assert [el.attrib["title"] for el in root.findall("./Items/ItemSet")] == expected_titles
    assert [el.attrib["title"] for el in root.findall("./Config/ConfigSet")] == expected_titles

    items = _item_map(root)
    isets = root.findall("./Items/ItemSet")
    assert "Widowhail" in (_slot_text(isets[0], items, "Weapon 1") or "")
    assert "Blackgleam" in (_slot_text(isets[0], items, "Weapon 2") or "")

    for iset, expected_offhand in zip(isets[1:], ("Rondel de Ezo", "Rise of the Phoenix", "Sunsplinter")):
        assert iset.find("./Slot[@name='Weapon 1']") is None
        assert expected_offhand in (_slot_text(iset, items, "Weapon 2") or "")

    ssets = root.findall("./Skills/SkillSet")
    for sset in ssets[1:]:
        ec_groups = [
            sk for sk in sset.findall("./Skill")
            if any(g.attrib.get("nameSpec") == "Explosive Concoction" for g in sk.findall("./Gem"))
        ]
        assert len(ec_groups) == 1
        assert ec_groups[0].attrib.get("source") == "Tree:57141"
        for g in ec_groups[0].findall("./Gem"):
            assert g.attrib.get("skillId")
            assert "gemId" not in g.attrib
        for sk in sset.findall("./Skill"):
            sup_names = [g.attrib.get("nameSpec", "") for g in sk.findall("./Gem")[1:]]
            assert not (any(n.endswith(" I") for n in sup_names) and any(n.endswith(" II") for n in sup_names) and len({n.rsplit(" ", 1)[0] for n in sup_names if n.endswith((" I", " II"))}) < sum(1 for n in sup_names if n.endswith((" I", " II"))))

    main_idx = int(root.find("./Build").attrib["mainSocketGroup"])
    active_groups = ssets[3].findall("./Skill")
    assert active_groups[main_idx - 1].findall("./Gem")[0].attrib["nameSpec"] == "Explosive Concoction"

    notes = root.findtext("./Notes") or ""
    assert "Brew Concoction" in notes
    assert "Select Explosive Concoction" in notes


def test_blended_overlap_prefers_newest_item_empty_slot_and_highest_support_tier() -> None:
    doc = {
        "name": "Blended Overlap Test",
        "author": "pytest",
        "ascendancy": "Ranger3",
        "passives": [
            {"id": "projectiles15", "level_interval": [1, 100]},
            {"id": "projectiles22", "level_interval": [23, 100]},
        ],
        "skills": [
            {
                "id": "Metadata/Items/Gems/SkillGemLightningArrow",
                "level_interval": [1, 100],
                "support_skills": [
                    {"id": "Metadata/Items/Gems/SupportGemMartialTempo", "level_interval": [1, 23]},
                    {"id": "Metadata/Items/Gems/SupportGemMartialTempoTwo", "level_interval": [20, 100]},
                ],
            }
        ],
        "inventory_slots": [
            {
                "inventory_id": "Weapon1",
                "level_interval": [1, 23],
                "unique_name": "Widowhail",
                "additional_text": "<orange>{Widowhail}",
            },
            {
                "inventory_id": "Weapon1",
                "level_interval": [20, 100],
                "additional_text": "<r>{MUST BE EMPTY (UNARMED)}\nLeave empty for unarmed skills.",
            },
            {
                "inventory_id": "Offhand1",
                "level_interval": [8, 23],
                "unique_name": "Blackgleam",
                "additional_text": "<orange>{Blackgleam}",
            },
            {
                "inventory_id": "Offhand1",
                "level_interval": [20, 38],
                "unique_name": "Rondel de Ezo",
                "additional_text": "<orange>{Rondel de Ezo}",
            },
        ],
    }

    xml_text, summary = convert_build_to_pob_xml(doc)
    assert [s["title"] for s in summary["stages"]] == ["Stage 1 (Lv 1-22)", "Stage 2 (Lv 23-100)"]

    root = ET.fromstring(xml_text)
    items = _item_map(root)
    iset1 = root.findall("./Items/ItemSet")[0]
    assert iset1.find("./Slot[@name='Weapon 1']") is None
    assert "Rondel de Ezo" in (_slot_text(iset1, items, "Weapon 2") or "")

    sset1_gems = [g.attrib.get("nameSpec", "") for g in root.findall("./Skills/SkillSet")[0].findall("./Skill/Gem")]
    assert "Rapid Attacks II" in sset1_gems
    assert "Rapid Attacks I" not in sset1_gems
