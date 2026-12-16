"""End-to-end headless Path of Building calculation verification tests."""

from __future__ import annotations

from poe1_vault.paths import BUILDS_POE1_ROOT
from poe1_vault.pob.headless_runner import calculate_build
from poe1_vault.pob.share_code_codec import decode_share_code, encode_share_code


def test_smoke_build_headless_calculation() -> None:
    pob_xml_path = BUILDS_POE1_ROOT / "_smoke-test" / "pob.xml"
    share_path = BUILDS_POE1_ROOT / "_smoke-test" / "share-code.txt"
    assert pob_xml_path.is_file()
    assert share_path.is_file()

    xml_text = pob_xml_path.read_text(encoding="utf-8")
    code = share_path.read_text(encoding="utf-8").strip()
    assert decode_share_code(code) == xml_text
    assert encode_share_code(xml_text) == code

    res = calculate_build(xml_text, name="SmokeTest")
    assert res["class"] == "Marauder"
    assert res["ascendancy"] == "Juggernaut"
    assert res["active_skill"] == "Ground Slam"
    assert res["offence"]["HitChance"] == 100.0
    assert res["offence"]["CritChance"] == 0.0
    assert res["offence"]["CombinedDPS"] > 1000.0
    assert res["defence"]["Life"] > 1000.0
    assert res["defence"]["Armour"] > 5000.0
    assert res["defence"]["FireResist"] == 76.0
    assert res["defence"]["TotalEHP"] > 2000.0
