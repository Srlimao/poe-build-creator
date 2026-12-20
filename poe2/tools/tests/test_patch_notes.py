"""Tests for PoE2 1.0.0 patch notes extraction, SQLite indexing, overlay, and build audit."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from poe2_vault.paths import PATCH_NOTES_DOCS_ROOT, PATCH_NOTES_PROCESSED_ROOT, POE2_ROOT, VAULT_ROOT


def _run_q(*args: str) -> dict | list:
    res = subprocess.run(
        ["uv", "run", "--project", "poe2/tools", "poe2-query", *args, "--json"],
        cwd=VAULT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(res.stdout)


def test_patch_notes_extracted_and_deduplicated() -> None:
    entries_path = PATCH_NOTES_PROCESSED_ROOT / "1.0.0_entries.json"
    summary_path = PATCH_NOTES_PROCESSED_ROOT / "1.0.0_summary.json"
    index_path = PATCH_NOTES_PROCESSED_ROOT / "index.json"
    full_md_path = PATCH_NOTES_DOCS_ROOT / "1.0.0-full.md"

    assert entries_path.is_file()
    assert summary_path.is_file()
    assert index_path.is_file()
    assert full_md_path.is_file()

    entries = json.loads(entries_path.read_text(encoding="utf-8"))
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert len(entries) > 1400
    assert summary["total_entries"] == len(entries)
    assert len(summary["new_uniques"]) == 66
    assert sum(1 for s in summary["new_supports"] if "lineage" in s.lower() or "Darktongue" in s) >= 1
    assert len(summary["new_keystones"]) >= 6

    alpha_entries = [e for e in entries if e.get("entity_name") == "Alpha's Howl"]
    assert len(alpha_entries) == 1

    lineage_entries = [e for e in entries if e["category"] == "support" and e["change_type"] == "added" and e["summary"].startswith("New Lineage Support:")]
    assert len(lineage_entries) >= 12


def test_patch_cli_commands() -> None:
    summary = _run_q("patch", "summary")
    assert summary["patch"] == "1.0.0"
    assert summary["total_entries"] > 1400

    cb = _run_q("patch", "search", "Corrupted Blood")
    assert any("Corrupted Blood" in item["summary"] for item in cb)

    warbringer = _run_q("patch", "section", "Warbringer")
    assert len(warbringer) >= 8
    assert all("Warbringer" in item["subsection"] for item in warbringer)


def test_overlay_on_existing_0_5_entities() -> None:
    alpha = _run_q("unique", "Alpha's Howl")
    alpha_hit = next(u for u in alpha if u["name"] == "Alpha's Howl")
    assert "patch_notes_1_0" in alpha_hit
    note = alpha_hit["patch_notes_1_0"][0]
    assert note["change_type"] == "reworked"
    joined = note["summary"] + " " + " ".join(note["details"])
    assert "Werewolf Pack" in joined
    assert "+60 to Spirit" in joined

    gas = _run_q("skill", "search", "Gas Arrow")
    gas_hit = next(g for g in gas if g["name"] == "Gas Arrow")
    assert "patch_notes_1_0" in gas_hit
    assert any("Necrotic Poison" in n["summary"] for n in gas_hit["patch_notes_1_0"])

    ball = _run_q("skill", "search", "Ball Lightning")
    ball_hit = next(g for g in ball if g["name"] == "Ball Lightning")
    assert "patch_notes_1_0" in ball_hit
    assert any("Advanced Thaumaturgy" in n["subsection"] for n in ball_hit["patch_notes_1_0"])
    assert all("Ancestral Warrior Totem" not in n["summary"] for n in ball_hit["patch_notes_1_0"])

    pain = _run_q("passive", "search", "Pain Attunement")
    pain_hit = next(p for p in pain if p["name"] == "Pain Attunement")
    assert "patch_notes_1_0" in pain_hit
    assert any(n["change_type"] == "reworked" for n in pain_hit["patch_notes_1_0"])

    supports = _run_q("skill", "supports-for", "Rolling Slam")
    assert supports["active_skill"] == "Rolling Slam"
    assert "patch_1_0_summary" in supports
    assert supports["patch_1_0_summary"]["changed_supports"] > 0


def test_multi_tier_and_rename_entity_lookup() -> None:
    align = _run_q("patch", "entity", "Alignment II")
    assert any("Alignment I, II, and III" in it["summary"] and it["change_type"] == "removed" for it in align)

    fw = _run_q("patch", "entity", "Find Weakness")
    assert any("Ambush Support" in it["summary"] and it["renamed_to"] == "Find Weakness" for it in fw)


def test_1_0_added_entity_stubs_in_standard_queries() -> None:
    abyssus = _run_q("unique", "Abyssus")
    assert any(u["name"] == "Abyssus" and u.get("source") == "patch_1.0.0_notes" for u in abyssus)

    cyclone = _run_q("skill", "search", "Cyclone")
    assert any(g["name"] == "Cyclone" and (g.get("source") == "patch_1.0.0_notes" or g.get("patch_notes_1_0")) for g in cyclone)

    embrace = _run_q("passive", "search", "Embrace the Night")
    assert any(p["name"] == "Embrace the Night" and (p.get("source") == "patch_1.0.0_notes" or p.get("patch_notes_1_0")) for p in embrace)


def test_audit_build_and_python_file_size_limit() -> None:
    audit = _run_q("patch", "audit-build", "builds/poe2/tactician-passive-aurabot/config.json")
    flagged_asc = {item["name"] for item in audit["ascendancy"]}
    flagged_uniques = {item["name"] for item in audit["uniques"]}
    flagged_skills = {item["name"] for item in audit["skills_and_supports"]}
    assert "Tactician" in flagged_asc
    assert "Alpha's Howl" in flagged_uniques
    assert "Arctic Armour" in flagged_skills

    src_root = Path(POE2_ROOT / "tools" / "src" / "poe2_vault")
    for py_file in src_root.rglob("*.py"):
        line_count = len(py_file.read_text(encoding="utf-8").splitlines())
        assert line_count < 300, f"{py_file} has {line_count} lines (>= 300)"
