"""Tests for PoB share-code codec and XML builder."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from poe1_vault.paths import BUILDS_POE1_ROOT
from poe1_vault.pob.inspector import inspect_pob_xml
from poe1_vault.pob.share_code_codec import decode_share_code, encode_share_code
from poe1_vault.pob.source_loader import load_pob_source
from poe1_vault.pob.xml_builder import build_pob_xml


def test_share_code_roundtrip() -> None:
    xml_in = '<PathOfBuilding><Build level="90" className="Marauder" ascendClassName="Juggernaut"/></PathOfBuilding>'
    code = encode_share_code(xml_in)
    assert code
    assert "+" not in code
    assert "/" not in code
    assert decode_share_code(code) == xml_in


def test_build_pob_xml_structure() -> None:
    cfg = {
        "name": "Unit Test Build",
        "class": "Marauder",
        "ascendancy": "Juggernaut",
        "level": 90,
        "bandit": "Oak",
        "pantheon": {"major": "TheBrineKing", "minor": "Abberath"},
        "tree_version": "3_30",
        "nodes": [47175, 31628, 31961],
        "skills": [
            {
                "label": "Main",
                "slot": "Body Armour",
                "gems": [{"name": "Ground Slam", "level": 20, "quality": 20}],
            }
        ],
        "items": {"Body Armour": "Rarity: RARE\nTest Plate\nAstral Plate\n+100 to maximum Life"},
        "config": {"enemyIsBoss": "Pinnacle"},
    }
    xml_text = build_pob_xml(cfg)
    root = ET.fromstring(xml_text)
    assert root.tag == "PathOfBuilding"
    assert root.find("Build").attrib["ascendClassName"] == "Juggernaut"
    assert root.find("Tree/Spec").attrib["nodes"] == "47175,31628,31961"
    assert root.find("Skills/SkillSet/Skill/Gem").attrib["nameSpec"] == "Ground Slam"
    assert root.find("Items/ItemSet/Slot").attrib["name"] == "Body Armour"
    assert root.find("Config/ConfigSet/Input").attrib["string"] == "Pinnacle"


def test_source_loader_and_inspector() -> None:
    smoke_dir = BUILDS_POE1_ROOT / "_smoke-test"
    xml_from_file, name1 = load_pob_source(str(smoke_dir / "pob.xml"))
    xml_from_dir, name2 = load_pob_source(str(smoke_dir))
    xml_from_code_file, _ = load_pob_source(str(smoke_dir / "share-code.txt"))
    xml_from_name, name4 = load_pob_source("_smoke-test")
    assert xml_from_file == xml_from_dir == xml_from_code_file == xml_from_name
    assert name1 == "_smoke-test"
    assert name2 == "_smoke-test"
    assert name4 == "_smoke-test"

    info = inspect_pob_xml(xml_from_file, name=name1)
    assert info["build"]["ascendClassName"] == "Juggernaut"
    assert info["tree"]["node_count"] > 10
    assert any(g["name"] == "Ground Slam" for sg in info["skills"] for g in sg["gems"])
    assert "Amulet" in info["items"]
