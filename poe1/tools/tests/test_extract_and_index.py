"""Tests for processed PoE1 JSON datasets and SQLite FTS5 query logic."""

from __future__ import annotations

import json
import subprocess

from poe1_vault.index.query_skills import does_type_expression_match
from poe1_vault.paths import INDEX_DB_PATH, MANIFEST_PATH, PROCESSED_ROOT, VAULT_ROOT


def test_manifest_and_processed_files_exist() -> None:
    assert MANIFEST_PATH.is_file()
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["counts"]["uniques"] > 1000
    assert manifest["counts"]["bases"] > 1000
    assert manifest["counts"]["mods"] > 15000
    assert manifest["counts"]["gems"] > 500
    assert manifest["counts"]["passive_nodes"] > 2000
    assert INDEX_DB_PATH.is_file()
    assert (PROCESSED_ROOT / "mods" / "mod_rules.json").is_file()
    assert (PROCESSED_ROOT / "passives" / "classes_ascendancies.json").is_file()
    assert (PROCESSED_ROOT / "world" / "bosses.json").is_file()


def test_rpn_skill_type_matching() -> None:
    active = {"Attack", "Melee", "Area", "Slam"}
    assert does_type_expression_match(["Attack", "Spell", "OR"], active)
    assert does_type_expression_match(["Attack", "Melee", "AND"], active)
    assert not does_type_expression_match(["Spell"], active)
    assert not does_type_expression_match(["Attack", "Minion", "AND"], active)
    assert does_type_expression_match(["Minion", "NOT"], active)


def test_poe_query_cli_end_to_end() -> None:
    def run_q(*args: str) -> dict | list:
        res = subprocess.run(
            ["uv", "run", "--project", "poe1/tools", "poe-query", *args, "--json"],
            cwd=VAULT_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(res.stdout)

    uniques = run_q("unique", "The Anvil")
    assert any(u["name"] == "The Anvil" for u in uniques)

    supports = run_q("skill", "supports-for", "Fireball")
    names = {s["name"] for s in supports["supports"]}
    assert "Spell Echo" in names
    assert "Multistrike" not in names

    path = run_q("passive", "path", "--from", "Marauder", "--to", "Resolute Technique")
    assert path["points_required"] > 0
    assert path["nodes"][-1]["name"] == "Resolute Technique"

    bad_check = run_q(
        "mod", "check-item",
        "--base", "Vaal Regalia",
        "--ilvl", "84",
        "--mods", "+(42-45)% to Fire Resistance;+(36-41)% to Fire Resistance",
    )
    assert bad_check["legal"] is False
    assert any("Mod group conflict" in err for err in bad_check["errors"])
