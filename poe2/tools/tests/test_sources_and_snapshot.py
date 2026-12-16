"""Tests for GGG skilltree-export, RePoE fallback extractors, upstream checker, and engine snapshots."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from poe2_vault.extract.ggg_passives_extractor import extract_passives_from_ggg
from poe2_vault.extract.repoe_fallback import (
    extract_bases_from_repoe,
    extract_mods_from_repoe,
    extract_skills_from_repoe,
    extract_uniques_from_repoe,
)
from poe2_vault.paths import BUILDS_POE2_ROOT, RAW_GGG_TREE_ROOT, RAW_REPOE_ROOT, VAULT_ROOT
from poe2_vault.pob.engine_snapshot import list_engine_snapshots, resolve_engine_root
from poe2_vault.pob.headless_runner import calculate_build


def test_ggg_passives_extractor_from_cached_export(tmp_path: Path) -> None:
    if not (RAW_GGG_TREE_ROOT / "data.json").is_file():
        return
    counts = extract_passives_from_ggg(raw_ggg=RAW_GGG_TREE_ROOT, raw_repoe=RAW_REPOE_ROOT, out_root=tmp_path)
    assert counts["passive_nodes"] > 4000
    assert counts["keystones"] > 20
    assert counts["notables"] > 500
    assert counts["anoints"] > 500

    graph = json.loads((tmp_path / "passives" / "tree_graph.json").read_text(encoding="utf-8"))
    nodes = graph["nodes"]
    assert any("Warrior" in (n.get("classes_start") or []) for n in nodes.values())
    assert any(n.get("ascendancy") == "Titan" for n in nodes.values())


def test_repoe_fallback_extractors_without_pob(tmp_path: Path) -> None:
    bases_counts = extract_bases_from_repoe(raw_repoe=RAW_REPOE_ROOT, out_root=tmp_path)
    mods_counts = extract_mods_from_repoe(raw_repoe=RAW_REPOE_ROOT, out_root=tmp_path)
    skills_counts = extract_skills_from_repoe(raw_repoe=RAW_REPOE_ROOT, out_root=tmp_path)
    uniques_counts = extract_uniques_from_repoe(raw_repoe=RAW_REPOE_ROOT, out_root=tmp_path)

    assert bases_counts["bases"] > 500
    assert mods_counts["mods"] > 5000
    assert skills_counts["gems"] > 300
    assert uniques_counts["uniques"] > 300

    gems_idx = json.loads((tmp_path / "skills" / "gems_index.json").read_text(encoding="utf-8"))
    names = {g["name"] for g in gems_idx}
    assert "Boneshatter" in names
    assert "Brutality I" in names


def test_preserved_engine_snapshot_calculates_smoke_build() -> None:
    snaps = list_engine_snapshots()
    assert len(snaps) >= 1
    latest = snaps[-1]
    assert latest["verified"] is True
    assert latest["size_mb"] < 120.0

    snap_root = resolve_engine_root("snapshot")
    xml_text = (BUILDS_POE2_ROOT / "_smoke-test" / "pob.xml").read_text(encoding="utf-8")
    res = calculate_build(xml_text, name="SnapshotTest", pob_src=snap_root)
    assert res["class"] == "Warrior"
    assert res["offence"]["CombinedDPS"] > 500.0
    assert res["defence"]["Life"] > 1500.0


def test_cli_check_sources_and_engine_snapshot() -> None:
    res = subprocess.run(
        ["uv", "run", "--project", "poe2/tools", "poe2-sync", "--check-sources", "--json"],
        cwd=VAULT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    report = json.loads(res.stdout)
    source_names = {s["source"] for s in report["sources"]}
    assert {"pob2_github", "ggg_skilltree", "repoe_poe2", "trade2_api", "pob2_engine_snapshot"}.issubset(source_names)

    list_res = subprocess.run(
        ["uv", "run", "--project", "poe2/tools", "poe2-pob", "engine-list", "--json"],
        cwd=VAULT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    snaps = json.loads(list_res.stdout)
    assert len(snaps) >= 1
    assert snaps[-1]["verified"] is True
