"""Tests for the PoE2 In-Game Build Planner (.build) JSON validator."""

from __future__ import annotations

from pathlib import Path
import xml.etree.ElementTree as ET

from poe2_vault.paths import BUILDS_POE2_ROOT
from poe2_vault.pob.build_planner_validator import validate_build_data, validate_build_file
from poe2_vault.pob.build_to_pob import convert_build_file_to_pob_xml, convert_build_to_pob_xml
from poe2_vault.pob.inspector import inspect_pob_xml
from poe2_vault.pob.share_code_codec import encode_share_code


def _minimal_valid() -> dict:
    return {
        "name": "Test Ranger",
        "author": "pytest",
        "ascendancy": "Ranger1",
        "passives": [
            {"id": "projectiles15", "level_interval": [1, 100]},
            {"id": "projectiles22", "level_interval": [1, 100]},
            {"id": "AscendancyRanger1Small3", "level_interval": [20, 100]},
            {"id": "AscendancyRanger1Notable3", "level_interval": [20, 100]},
        ],
        "skills": [
            {
                "id": "Metadata/Items/Gems/SkillGemLightningArrow",
                "level_interval": [1, 100],
                "support_skills": [
                    {"id": "Metadata/Items/Gems/SupportGemPrimalArmament", "level_interval": [1, 100]},
                ],
            }
        ],
        "inventory_slots": [
            {
                "inventory_id": "Weapon1",
                "level_interval": [1, 100],
                "additional_text": "<yellow>{Gemini Bow}",
            }
        ],
    }


def test_real_deadeye_build_file_is_valid() -> None:
    target = BUILDS_POE2_ROOT / "deadeye-lightning-arrow" / "deadeye-lightning-arrow.build"
    assert target.is_file()
    report = validate_build_file(target)
    assert report["valid"] is True, f"Errors: {report['errors']}"
    assert report["errors"] == []
    assert report["warnings"] == []
    assert report["summary"]["passive_entries"] == 115
    assert report["summary"]["skills"] == 9
    assert report["summary"]["inventory_slots"] == 30


def test_rejects_pob_xml_saved_as_build(tmp_path: Path) -> None:
    p = tmp_path / "wrong.build"
    p.write_text("<PathOfBuilding2><Build /></PathOfBuilding2>", encoding="utf-8")
    report = validate_build_file(p)
    assert report["valid"] is False
    assert any("XML" in err for err in report["errors"])


def test_rejects_display_ascendancy_name() -> None:
    doc = _minimal_valid()
    doc["ascendancy"] = "Deadeye"
    report = validate_build_data(doc)
    assert report["valid"] is False
    assert any("Ranger1" in err for err in report["errors"])


def test_rejects_numeric_pob_hash_and_start_node() -> None:
    doc = _minimal_valid()
    doc["passives"] = ["50459", "ranger596", "nonexistent_node_xyz"]
    report = validate_build_data(doc)
    assert report["valid"] is False
    assert any("numeric PoB node hash" in e for e in report["errors"])
    assert any("start node" in e for e in report["errors"])
    assert any("unknown PassiveSkills id" in e for e in report["errors"])


def test_detects_disconnected_delta_only_level_intervals() -> None:
    doc = _minimal_valid()
    doc["passives"] = [
        {"id": "projectiles15", "level_interval": [1, 22]},
        {"id": "projectiles22", "level_interval": [23, 100]},  # disconnected once level 23 drops projectiles15
    ]
    report = validate_build_data(doc)
    assert report["valid"] is False
    assert any("disconnected at character levels 23..100" in e for e in report["errors"])
    assert any("not standalone-connected" in w for w in report["warnings"])


def test_rejects_meta_gem_and_invalid_support() -> None:
    doc = _minimal_valid()
    doc["skills"] = [
        {
            "id": "Metadata/Items/Gem/SkillGemAscendanyMetaDeadeyeMarks",
            "level_interval": [1, 100],
            "support_skills": ["Metadata/Items/Gems/SkillGemLightningArrow"],
        }
    ]
    report = validate_build_data(doc)
    assert report["valid"] is False
    assert any("Meta gem" in e for e in report["errors"])
    assert any("not a support gem" in e for e in report["errors"])


def test_rejects_invalid_inventory_interval_and_markup() -> None:
    doc = _minimal_valid()
    doc["inventory_slots"] = [
        {
            "inventory_id": "Weapon 1",
            "level_interval": [50, 20],
            "additional_text": "<yellow>{Unclosed",
        }
    ]
    report = validate_build_data(doc)
    assert report["valid"] is False
    assert any("invalid inventory_id" in e for e in report["errors"])
    assert any("0 <= min <= max <= 100" in e for e in report["errors"])
    assert any("unclosed '{'" in e for e in report["errors"])


def test_real_knight_build_file_is_valid() -> None:
    target = BUILDS_POE2_ROOT / "knight-blood-cyclone" / "knight-blood-cyclone.build"
    assert target.is_file()
    report = validate_build_file(target)
    assert report["valid"] is True, f"Errors: {report['errors']}"
    assert report["errors"] == []
    assert report["warnings"] == []
    assert report["summary"]["ascendancy"] == "Duelist2"
    assert report["summary"]["passive_entries"] == 90


def test_real_knight_giants_blood_build_is_valid() -> None:
    target = BUILDS_POE2_ROOT / "knight-blood-cyclone-giants-blood" / "knight-blood-cyclone-giants-blood.build"
    assert target.is_file()
    report = validate_build_file(target)
    assert report["valid"] is True, f"Errors: {report['errors']}"
    assert report["errors"] == []
    assert report["warnings"] == []
    assert report["summary"]["ascendancy"] == "Duelist2"
    assert report["summary"]["passive_entries"] == 129
    assert report["summary"]["passive_intervals"] == [[72, 100]]

    xml_text, summary = convert_build_file_to_pob_xml(target)
    assert summary["class"] == "Duelist"
    assert summary["ascendancy"] == "Knight"
    assert len(summary["stages"]) == 1
    inspected = inspect_pob_xml(xml_text, name="KnightGB")
    assert inspected["tree"]["spec_count"] == 1
    assert len(inspected["skills"]) == 10
    assert inspected["skills"][0]["gems"][0]["name"] == "Cyclone"
    assert "Amulet" in inspected["items"]
    assert "Stone of Lazhwar" in "\n".join(inspected["items"]["Amulet"]["lines"])
    assert "Weapon 2" not in inspected["items"]


def test_rejects_mastery_node_fake_charm_slot_and_bare_angle_bracket() -> None:
    doc = _minimal_valid()
    doc["passives"].append({"id": "mastery_armour_and_evasion_6281", "level_interval": [1, 100]})
    doc["skills"][0]["additional_text"] = "<orange>{Acts 1-2 -> Squire}"
    doc["inventory_slots"] = [
        {"inventory_id": "Flask2", "level_interval": [1, 100], "additional_text": "Mana Flask"},
        {"inventory_id": "Charm1", "level_interval": [1, 100], "additional_text": "Thawing Charm"},
    ]
    report = validate_build_data(doc)
    assert report["valid"] is False
    assert any("non-allocatable node 'mastery_armour_and_evasion_6281'" in e for e in report["errors"])
    assert any("bare '<' or '>'" in e for e in report["errors"])
    assert sum("invalid inventory_id" in e for e in report["errors"]) == 2


def test_convert_knight_build_to_pob_xml_multi_stage() -> None:
    target = BUILDS_POE2_ROOT / "knight-blood-cyclone" / "knight-blood-cyclone.build"
    xml_text, summary = convert_build_file_to_pob_xml(target)
    assert summary["class"] == "Duelist"
    assert summary["ascendancy"] == "Knight"
    assert len(summary["stages"]) == 3

    root = ET.fromstring(xml_text)
    specs = root.findall("Tree/Spec")
    skill_sets = root.findall("Skills/SkillSet")
    item_sets = root.findall("Items/ItemSet")
    assert [s.attrib["title"] for s in specs] == [
        "Stage 1 (Lv 1-22)",
        "Stage 2 (Lv 23-40)",
        "Stage 3 (Lv 41-100)",
    ]
    assert len(skill_sets) == 3
    assert len(item_sets) == 3

    # Duelist start (50986) in all stages; Knight start (39383) only in Stages 2-3
    assert "50986" in specs[0].attrib["nodes"].split(",")
    assert "39383" not in specs[0].attrib["nodes"].split(",")
    for spec in specs[1:]:
        nlist = spec.attrib["nodes"].split(",")
        assert "50986" in nlist
        assert "39383" in nlist

    # AttributeOverride always emits strNodes, dexNodes, intNodes
    attr_ov = specs[2].find("Overrides/AttributeOverride")
    assert attr_ov is not None
    assert {"strNodes", "dexNodes", "intNodes"} <= set(attr_ov.attrib)
    assert attr_ov.attrib["strNodes"] != ""
    assert attr_ov.attrib["dexNodes"] != ""

    # Stage 2 has Bloodied Blade with Rapid Attacks I; Stage 3 retires Bloodied Blade and Cyclone uses Rapid Attacks II
    s2_bb = skill_sets[1].find("Skill[@label]")
    assert s2_bb is not None
    s2_gems = [g.attrib["nameSpec"] for g in s2_bb.findall("Gem")]
    assert "Bloodied Blade" in s2_gems
    assert "Rapid Attacks I" in s2_gems
    assert "Rapid Attacks II" not in s2_gems

    s3_names = [g.attrib["nameSpec"] for sk in skill_sets[2].findall("Skill") for g in sk.findall("Gem")]
    assert "Bloodied Blade" not in s3_names
    s3_cyc = next(sk for sk in skill_sets[2].findall("Skill") if any(g.attrib["nameSpec"] == "Cyclone" for g in sk.findall("Gem")))
    s3_cyc_gems = [g.attrib["nameSpec"] for g in s3_cyc.findall("Gem")]
    assert "Rapid Attacks II" in s3_cyc_gems
    assert "Rapid Attacks I" not in s3_cyc_gems

    notes_text = root.findtext("Notes") or ""
    assert "=== Progression Milestones ===" in notes_text
    assert "=== Skills Overview ===" in notes_text
    assert "=== Gear Priorities ===" in notes_text
    assert notes_text.count("--- Lv 1-35 ---") == 1
    assert notes_text.count("- [Lv 14-100] Blade Plunge:") == 1

    inspected = inspect_pob_xml(xml_text, name="Knight")
    assert inspected["tree"]["spec_count"] == 3
    assert len(inspected["skills"]) == 9
    assert summary["synthesized_items"] > 0
    for iset in item_sets:
        assert len(iset.findall("Slot")) == 9
        assert iset.find("Slot[@name='Weapon 1 Swap']") is None
    assert len(inspected["items"]) == 9
    amulet_lines = "\n".join(inspected["items"]["Amulet"]["lines"])
    assert "Allocates Barbed Head" in amulet_lines
    w1_lines = "\n".join(inspected["items"]["Weapon 1"]["lines"])
    assert any(b in w1_lines for b in ("Saw Blade", "Claymore", "Montante", "Dread Longsword"))
    assert "increased Physical Damage" in w1_lines
    code = encode_share_code(xml_text)
    assert len(code) > 40


def test_convert_knight_build_no_synth_gear() -> None:
    target = BUILDS_POE2_ROOT / "knight-blood-cyclone" / "knight-blood-cyclone.build"
    xml_text, summary = convert_build_file_to_pob_xml(target, synth_gear=False)
    assert summary["synthesized_items"] == 0
    root = ET.fromstring(xml_text)
    for iset in root.findall("Items/ItemSet"):
        assert len(iset.findall("Slot")) == 0


def test_convert_deadeye_build_to_pob_xml() -> None:
    target = BUILDS_POE2_ROOT / "deadeye-lightning-arrow" / "deadeye-lightning-arrow.build"
    xml_text, summary = convert_build_file_to_pob_xml(target)
    assert summary["class"] == "Ranger"
    assert summary["ascendancy"] == "Deadeye"
    assert len(summary["stages"]) >= 2
    inspected = inspect_pob_xml(xml_text, name="Deadeye")
    assert inspected["tree"]["spec_count"] == len(summary["stages"])
    assert len(inspected["skills"]) > 0


def test_convert_unique_slot_and_weapon_set_nodes() -> None:
    doc = _minimal_valid()
    doc["passives"] = [
        {"id": "projectiles15", "level_interval": [1, 100], "weapon_set": 1},
        {"id": "projectiles22", "level_interval": [23, 100], "weapon_set": 2},
    ]
    doc["inventory_slots"] = [
        {
            "inventory_id": "Boots1",
            "level_interval": [23, 100],
            "unique_name": "Atziri's Step",
            "additional_text": "<orange>{Atziri's Step}",
        }
    ]
    xml_text, summary = convert_build_to_pob_xml(doc)
    assert summary["unique_items"] == 1
    root = ET.fromstring(xml_text)
    specs = root.findall("Tree/Spec")
    assert specs[0].find("WeaponSet1") is not None
    assert specs[1].find("WeaponSet2") is not None
    items = root.findall("Items/Item")
    assert len(items) == 1
    assert "Atziri's Step" in (items[0].text or "")
    item_sets = root.findall("Items/ItemSet")
    assert item_sets[0].find("Slot") is None
    assert item_sets[1].find("Slot[@name='Boots']") is not None
