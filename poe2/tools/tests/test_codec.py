"""Tests for PoB2 share-code codec, XML builder, source loader, and inspector."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from poe2_vault.paths import BUILDS_POE2_ROOT
from poe2_vault.pob.inspector import inspect_pob_xml
from poe2_vault.pob.share_code_codec import decode_share_code, encode_share_code
from poe2_vault.pob.source_loader import load_pob_source
from poe2_vault.pob.xml_builder import build_pob_xml


def test_share_code_roundtrip() -> None:
    xml_in = '<PathOfBuilding2><Build level="90" className="Warrior" ascendClassName="Titan"/></PathOfBuilding2>'
    code = encode_share_code(xml_in)
    assert code
    assert "+" not in code
    assert "/" not in code
    assert decode_share_code(code) == xml_in


def test_build_pob_xml_structure() -> None:
    cfg = {
        "name": "Unit Test Build",
        "class": "Warrior",
        "ascendancy": "Titan",
        "level": 90,
        "tree_version": "0_5",
        "nodes": [47175, 38646, 44017],
        "skills": [
            {
                "label": "Main",
                "gems": [{"name": "Rolling Slam", "level": 20, "quality": 20}],
            }
        ],
        "items": {"Body Armour": "Rarity: RARE\nTest Plate\nConqueror Plate\n+150 to maximum Life"},
        "config": {"enemyIsBoss": "Pinnacle"},
    }
    xml_text = build_pob_xml(cfg)
    root = ET.fromstring(xml_text)
    assert root.tag == "PathOfBuilding2"
    assert root.find("Build").attrib["ascendClassName"] == "Titan"
    assert root.find("Build").attrib["targetVersion"] == "0_1"
    assert root.find("Tree/Spec").attrib["classId"] == "6"
    assert root.find("Tree/Spec").attrib["ascendClassId"] == "1"
    assert root.find("Tree/Spec").attrib["nodes"] == "47175,38646,44017"
    assert root.find("Skills/SkillSet/Skill/Gem").attrib["nameSpec"] == "Rolling Slam"
    assert root.find("Items/ItemSet/Slot").attrib["name"] == "Body Armour"
    assert root.find("Config/ConfigSet/Input").attrib["string"] == "Pinnacle"


def test_source_loader_and_inspector() -> None:
    smoke_dir = BUILDS_POE2_ROOT / "_smoke-test"
    xml_from_file, name1 = load_pob_source(str(smoke_dir / "pob.xml"))
    xml_from_dir, name2 = load_pob_source(str(smoke_dir))
    xml_from_code_file, _ = load_pob_source(str(smoke_dir / "share-code.txt"))
    xml_from_name, name4 = load_pob_source("_smoke-test")
    assert xml_from_file == xml_from_dir == xml_from_code_file == xml_from_name
    assert name1 == "_smoke-test"
    assert name2 == "_smoke-test"
    assert name4 == "_smoke-test"

    info = inspect_pob_xml(xml_from_file, name=name1)
    assert info["build"]["ascendClassName"] == "Titan"
    assert info["tree"]["node_count"] > 10
    assert any(g["name"] == "Rolling Slam" for sg in info["skills"] for g in sg["gems"])
    assert "Amulet" in info["items"]
