"""End-to-end headless Path of Building 2 calculation verification tests."""

from __future__ import annotations

from poe2_vault.paths import BUILDS_POE2_ROOT
from poe2_vault.pob.headless_runner import calculate_build
from poe2_vault.pob.share_code_codec import decode_share_code, encode_share_code


def test_smoke_build_headless_calculation() -> None:
    pob_xml_path = BUILDS_POE2_ROOT / "_smoke-test" / "pob.xml"
    share_path = BUILDS_POE2_ROOT / "_smoke-test" / "share-code.txt"
    assert pob_xml_path.is_file()
    assert share_path.is_file()

    xml_text = pob_xml_path.read_text(encoding="utf-8")
    code = share_path.read_text(encoding="utf-8").strip()
    assert decode_share_code(code) == xml_text
    assert encode_share_code(xml_text) == code

    res = calculate_build(xml_text, name="SmokeTest")
    assert res["class"] == "Warrior"
    assert res["ascendancy"] == "Titan"
    assert res["active_skill"] == "Rolling Slam"
    assert res["offence"]["HitChance"] >= 90.0
    assert res["offence"]["CritChance"] == 0.0
    assert res["offence"]["CombinedDPS"] > 500.0
    assert res["defence"]["Life"] > 1500.0
    assert res["defence"]["Armour"] > 2000.0
    assert res["defence"]["Spirit"] >= 100.0
    assert res["defence"]["SpiritUnreserved"] >= 50.0
    assert res["defence"]["FireResist"] >= 75.0
    assert res["defence"]["ColdResist"] >= 75.0
    assert res["defence"]["LightningResist"] >= 75.0
    assert res["defence"]["TotalEHP"] > 2500.0
