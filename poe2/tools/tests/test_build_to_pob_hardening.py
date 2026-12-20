"""Tests for hardened .build -> PoB2 XML conversion (Maxroll, Mobalytics, PoB2, zip bundles)."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from poe2_vault.pob.build_to_pob import convert_build_to_pob_xml
from poe2_vault.pob.build_to_pob_bundle import convert_build_bundle_to_pob_xml


def _caster_maxroll_doc() -> dict:
    return {
        "name": "Havoc ED Lich Test",
        "author": "havoc616",
        "description": "<s>{Written: <i>{<rgb(162, 207, 251)>{https://example.com}}}",
        "ascendancy": "Witch3",
        "passives": [
            {"id": "spells18", "level_interval": [0, 100]},
            {"id": "spells15", "level_interval": [0, 100]},
            {"id": "removed_legacy_node_xyz", "level_interval": [0, 100]},
        ],
        "skills": [
            {
                "id": "Metadata/Items/Gems/SkillGemChaosbolt",
                "level_interval": [0, 100],
                "support_skills": [
                    {"id": "Metadata/Items/Gems/SupportGemChaosMastery", "level_interval": [0, 100]},
                ],
            },
            {
                "id": "Metadata/Items/Gems/SkillGemEssenceDrain",
                "level_interval": [0, 100],
                "support_skills": [
                    {"id": "Metadata/Items/Gems/SupportGemChainTwo", "level_interval": [0, 100]},
                    {"id": "Metadata/Items/Gem/SupportGemZenithTwo", "level_interval": [0, 100]},
                    {"id": "Metadata/Items/Gem/SupportGemSwiftAfflictionTwo", "level_interval": [0, 100]},
                ],
            },
        ],
        "inventory_slots": [
            {
                "inventory_id": "Weapon1",
                "level_interval": [0, 100],
                "additional_text": (
                    "Withered Wand\n\n<b>{<m>{Stat Priority}}\n-------------------\n"
                    "<s>{1. Gain #% of Damage as Extra Lightning Damage\n"
                    "2. #% increased Spell Damage\n"
                    "3. #% increased Chaos Damage\n"
                    "4. # to Level of all Chaos Spell Skills}"
                ),
            },
            {
                "inventory_id": "Ring2",
                "level_interval": [0, 100],
                "additional_text": (
                    "Prismatic Ring\n\nStat Priority\n-------------------\n"
                    "1. #% increased Chaos Damage\n"
                    "2. # to maximum Life"
                ),
            },
            {
                "inventory_id": "Helm1",
                "level_interval": [0, 100],
                "additional_text": (
                    "Sandsworn Tiara (Int Base)\n\nStat Priority\n-------------------\n"
                    "1. # to maximum Energy Shield\n"
                    "2. #% increased Energy Shield\n"
                    "3. Pseudo +#% total Resistance"
                ),
            },
        ],
    }


def test_caster_es_synthesis_and_main_socket_group() -> None:
    xml_text, summary = convert_build_to_pob_xml(_caster_maxroll_doc())
    assert summary["class"] == "Witch"
    assert summary["ascendancy"] == "Lich"
    assert summary["dropped_passives"] == ["removed_legacy_node_xyz"]

    root = ET.fromstring(xml_text)
    assert root.find("Build").attrib["mainSocketGroup"] == "2"
    assert "<rgb(" not in (root.findtext("Notes") or "")

    items_txt = "\n".join((el.text or "") for el in root.findall("Items/Item"))
    assert "Withered Wand" in items_txt
    assert "Damage as Extra Lightning Damage" in items_txt
    assert "more Spell Damage" in items_txt
    assert "increased Chaos Damage" in items_txt
    assert "Level of all Chaos Spell Skills" in items_txt
    assert "Sandsworn Tiara" in items_txt
    assert "to maximum Energy Shield" in items_txt
    assert "increased Energy Shield" in items_txt
    assert "Fire Resistance" in items_txt


def test_verbatim_concrete_mods_and_single_stage_slot_levels() -> None:
    doc = {
        "name": "Mobalytics LA",
        "ascendancy": "Ranger1",
        "passives": [{"id": "projectiles15"}, {"id": "projectiles22"}],
        "skills": [
            {
                "id": "Metadata/Items/Gems/SkillGemLightningArrow",
                "level_interval": [1, 100],
                "support_skills": [],
            }
        ],
        "inventory_slots": [
            {
                "inventory_id": "Weapon1",
                "level_interval": [78, 100],
                "additional_text": (
                    "Obliterator Bow\n"
                    "1. Adds 3 to 59 Lightning damage to Attacks\n"
                    "2. Adds 31 to 53 Physical Damage\n"
                    "3. 169% increased Physical Damage\n"
                    "4. +2 to Level of all Attack Skills"
                ),
            },
            {
                "inventory_id": "Helm1",
                "level_interval": [65, 100],
                "additional_text": "Armoured Cap\n1. +149 to maximum Life\n2. +30% to Fire Resistance",
            },
            {
                "inventory_id": "BodyArmour1",
                "level_interval": [26, 100],
                "additional_text": "Studded Vest\n1. +27 to Dexterity\n2. +35% to Cold Resistance",
            },
        ],
    }
    xml_text, summary = convert_build_to_pob_xml(doc)
    assert len(summary["stages"]) == 1
    items_txt = "\n".join((el.text or "") for el in ET.fromstring(xml_text).findall("Items/Item"))
    assert "169% increased Physical Damage" in items_txt
    assert "Adds 31 to 53 Physical Damage" in items_txt
    assert "+149 to maximum Life" in items_txt
    assert "+27 to Dexterity" in items_txt


def test_third_party_items_alias_unnumbered_slots_and_active_subgem() -> None:
    doc = {
        "name": "ThirdParty Totem",
        "ascendancy": "Druid1",
        "passives": [{"id": "spells18"}],
        "skills": [
            {
                "id": "Metadata/Items/Gems/SkillGemSpellTotem",
                "level_interval": [23, 100],
                "support_skills": [
                    {"id": "Metadata/Items/Gems/SkillGemSpark", "level_interval": [1, 100]},
                    {"id": "Metadata/Items/Gem/SupportGemAncestralUrgencyThree", "level_interval": [1, 100]},
                ],
            }
        ],
        "items": [
            {
                "inventory_id": "Helm",
                "level_interval": [10, 100],
                "additional_text": "Face Mask\n1. +30 to maximum Life\n2. +10% to Fire Resistance",
            },
            {
                "inventory_id": "Ring",
                "level_interval": [1, 100],
                "additional_text": "Lazuli Ring\n1. +20 to maximum Mana\n2. +15% to Cold Resistance",
            },
            {
                "inventory_id": "Charm1",
                "level_interval": [1, 100],
                "additional_text": "Thawing Charm\n1. Recover 50 Life when Used",
            },
        ],
    }
    xml_text, _ = convert_build_to_pob_xml(doc)
    root = ET.fromstring(xml_text)
    gems = {g.attrib["nameSpec"]: g.attrib for g in root.findall(".//Skills/SkillSet/Skill/Gem")}
    assert gems["Spark"]["level"] == "20"
    assert gems["Urgent Totems III"]["level"] == "1"
    slot_names = {s.attrib["name"] for s in root.findall(".//Items/ItemSet/Slot")}
    assert {"Helmet", "Ring 1"} <= slot_names
    assert "Charm 1" not in slot_names


def test_zip_multi_variant_bundle_merges_in_progression_order(tmp_path: Path) -> None:
    zpath = tmp_path / "ED_Lich_Test.zip"
    base_skill = [{"id": "Metadata/Items/Gems/SkillGemEssenceDrain", "level_interval": [1, 100], "support_skills": []}]
    variants = {
        "Endgame - ED Lich.build": {"name": "Endgame", "ascendancy": "Witch3", "passives": ["spells18", "spells15", "spells16"], "skills": base_skill, "inventory_slots": []},
        "Acts 3 - ED Lich.build": {"name": "Acts 3", "ascendancy": "Witch3", "passives": ["spells18", "spells15"], "skills": base_skill, "inventory_slots": []},
        "Act 1 - ED Lich.build": {"name": "Act 1", "ascendancy": "Witch3", "passives": ["spells18"], "skills": base_skill, "inventory_slots": []},
        "Early Endgame - ED Lich.build": {"name": "Early Endgame", "ascendancy": "Witch3", "passives": ["spells18", "spells15"], "skills": base_skill, "inventory_slots": []},
    }
    with zipfile.ZipFile(zpath, "w") as zf:
        for fn, payload in variants.items():
            zf.writestr(fn, json.dumps(payload))

    xml_text, summary = convert_build_bundle_to_pob_xml(zpath)
    expected = ["Act 1", "Acts 3", "Early Endgame", "Endgame"]
    assert [s["title"] for s in summary["stages"]] == expected
    root = ET.fromstring(xml_text)
    assert [s.attrib["title"] for s in root.findall("Tree/Spec")] == expected
    assert root.find("Tree").attrib["activeSpec"] == "4"
    assert len(root.findall("Skills/SkillSet")) == 4
    assert len(root.findall("Items/ItemSet")) == 4
