"""Tests for PoE2 1.0 gem obtainability classification, SQLite filtering, and .build validation."""

from __future__ import annotations

import sqlite3

from poe2_vault.paths import INDEX_DB_PATH
from poe2_vault.pob.build_planner_data import load_ref_data
from poe2_vault.pob.build_planner_sections import validate_skills


def test_unobtainable_and_removed_gems_flagged_in_sqlite() -> None:
    conn = sqlite3.connect(INDEX_DB_PATH)
    try:
        removed_expected = [
            "Bleed I",
            "Bleed II",
            "Bleed III",
            "Bleed IV",
            "Armour Break",
            "Armour Break II",
            "Armour Break III",
            "Brutus' Brain",
            "Catha's Brilliance",
            "Bloodlust",
            "Poison I",
            "Poison II",
            "Poison III",
            "Pin II",
            "Pin III",
        ]
        for name in removed_expected:
            rows = conn.execute(
                "SELECT obtainable, obtainable_status FROM gems WHERE name = ?",
                (name,),
            ).fetchall()
            assert rows, f"Expected gem '{name}' to exist in index.sqlite"
            for obt, status in rows:
                assert obt == 0, f"Expected '{name}' to have obtainable=0 (got status={status})"
    finally:
        conn.close()


def test_obtainable_supports_and_granted_skills_remain_available() -> None:
    conn = sqlite3.connect(INDEX_DB_PATH)
    try:
        available_expected = [
            "Pure Brutality",
            "Brutality II",
            "Heft",
            "Open Wound II",
            "Burgeon II",
            "Magnified Area II",
            "Momentum",
            "Atalui's Bloodletting",
            "Romira's Requital",
            "Loyalty",
            "Refraction II",
            "Elemental Penetration",
            "Herald of the Royal Queen",
            "Summon Squire",
            "Vaal Standard",
            "Cyclone",
        ]
        for name in available_expected:
            rows = conn.execute(
                "SELECT obtainable, obtainable_status FROM gems WHERE name = ?",
                (name,),
            ).fetchall()
            assert rows, f"Expected gem '{name}' to exist in index.sqlite"
            for obt, status in rows:
                assert obt == 1, f"Expected '{name}' to have obtainable=1 (got status={status})"
    finally:
        conn.close()


def test_validate_skills_rejects_removed_1_0_supports() -> None:
    ref = load_ref_data()
    errors: list[str] = []
    warnings: list[str] = []
    raw_skills = [
        {
            "id": "Metadata/Items/Gem/SkillGemHeraldOfBlood",
            "level_interval": [72, 100],
            "support_skills": [
                {"id": "Metadata/Items/Gems/SupportGemLacerateThree", "level_interval": [72, 100]},
                {"id": "Metadata/Items/Gems/SupportGemSplinterThree", "level_interval": [72, 100]},
                {"id": "Metadata/Items/Gems/SupportGemLightningPenetration", "level_interval": [72, 100]},
                {"id": "Metadata/Items/Gems/SupportGemBrutalityThree", "level_interval": [72, 100]},
            ],
        }
    ]
    validate_skills(raw_skills, ref, errors, warnings)
    assert any("SupportGemLacerateThree" in e and "unobtainable" in e for e in errors), errors
    assert any("SupportGemSplinterThree" in e and "unobtainable" in e for e in errors), errors
    assert any("SupportGemLightningPenetration" in e and "unobtainable" in e for e in errors), errors
    assert not any("SupportGemBrutalityThree" in e for e in errors), errors
