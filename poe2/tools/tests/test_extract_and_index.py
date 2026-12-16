"""Tests for processed PoE2 JSON datasets and SQLite FTS5 query logic."""

from __future__ import annotations

import json
import subprocess

from poe2_vault.index.query_skills import does_type_expression_match
from poe2_vault.paths import INDEX_DB_PATH, MANIFEST_PATH, PROCESSED_ROOT, VAULT_ROOT


def test_manifest_and_processed_files_exist() -> None:
    assert MANIFEST_PATH.is_file()
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["counts"]["uniques"] > 300
    assert manifest["counts"]["bases"] > 1000
    assert manifest["counts"]["mods"] > 5000
    assert manifest["counts"]["gems"] > 500
    assert manifest["counts"]["passive_nodes"] > 3000
    assert manifest["counts"]["augments"] > 200
    assert manifest["counts"]["liquid_emotions"] > 10
    assert manifest["counts"]["quest_rewards"] > 15
    assert INDEX_DB_PATH.is_file()
    assert (PROCESSED_ROOT / "mods" / "mod_rules.json").is_file()
    assert (PROCESSED_ROOT / "mods" / "runes_soulcores.json").is_file()
    assert (PROCESSED_ROOT / "passives" / "classes_ascendancies.json").is_file()
    assert (PROCESSED_ROOT / "world" / "bosses.json").is_file()
    assert (PROCESSED_ROOT / "world" / "quest_rewards.json").is_file()


def test_rpn_skill_type_matching() -> None:
    active = {"Attack", "Melee", "Area", "Slam"}
    assert does_type_expression_match(["Attack", "Spell", "OR"], active)
    assert does_type_expression_match(["Attack", "Melee", "AND"], active)
    assert not does_type_expression_match(["Spell"], active)
    assert not does_type_expression_match(["Attack", "Minion", "AND"], active)
    assert does_type_expression_match(["Minion", "NOT"], active)


def test_poe2_query_cli_end_to_end() -> None:
    def run_q(*args: str) -> dict | list:
        res = subprocess.run(
            ["uv", "run", "--project", "poe2/tools", "poe2-query", *args, "--json"],
            cwd=VAULT_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(res.stdout)

    uniques = run_q("unique", "Kaom's Heart")
    assert any(u["name"] == "Kaom's Heart" for u in uniques)

    bases = run_q("base", "Massive Greathammer")
    assert any(b["name"] == "Massive Greathammer" for b in bases)

    supports = run_q("skill", "supports-for", "Rolling Slam")
    names = {s["name"] for s in supports["supports"]}
    assert "Heavy Swing" in names
    assert "Spell Echo" not in names

    path = run_q("passive", "path", "--from", "Warrior", "--to", "Resolute Technique")
    assert path["points_required"] > 0
    assert path["nodes"][-1]["name"] == "Resolute Technique"

    good_check = run_q(
        "mod", "check-item",
        "--base", "Conqueror Plate",
        "--ilvl", "82",
        "--mods", "+(175-189) to maximum Life;+(41-45)% to Fire Resistance",
    )
    assert good_check["legal"] is True

    bad_check = run_q(
        "mod", "check-item",
        "--base", "Conqueror Plate",
        "--ilvl", "82",
        "--mods", "+(41-45)% to Fire Resistance;+(36-40)% to Fire Resistance",
    )
    assert bad_check["legal"] is False
    assert any("Mod group conflict" in err for err in bad_check["errors"])

    augments = run_q("crafting", "augments", "Soul Core")
    assert len(augments) > 0

    anoints = run_q("crafting", "anoints", "Fast Acting Toxins")
    assert len(anoints) > 0

    quests = run_q("world", "quests", "Spirit")
    assert len(quests) > 0


def test_release_audit() -> None:
    res = subprocess.run(
        ["uv", "run", "--project", "poe2/tools", "poe2-sync", "--audit", "--json"],
        cwd=VAULT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    report = json.loads(res.stdout)
    for key in (
        "status",
        "versions",
        "missing_classes",
        "missing_ascendancies",
        "unmapped_mod_files",
        "unmapped_skill_files",
        "unignored_large_files",
        "local_pob2",
        "actions",
    ):
        assert key in report
    assert report["unignored_large_files"] == []
