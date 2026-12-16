"""Orchestrate PoB + RePoE sync, extraction, source indexing, and SQLite build."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from rich.console import Console

from poe1_vault.engine_docs.calc_indexer import build_calc_source_index
from poe1_vault.extract.bases_extractor import extract_bases
from poe1_vault.extract.crafting_extractor import extract_crafting
from poe1_vault.extract.mods_extractor import extract_mods
from poe1_vault.extract.passives_extractor import extract_passives
from poe1_vault.extract.skills_extractor import extract_skills
from poe1_vault.extract.uniques_extractor import extract_uniques
from poe1_vault.extract.world_extractor import extract_world
from poe1_vault.index.builder import build_sqlite_index
from poe1_vault.paths import MANIFEST_PATH, POB_SRC_ROOT, PROCESSED_ROOT, RAW_REPOE_ROOT
from poe1_vault.sync.pob_fetcher import _detect_versions, sync_pob_source
from poe1_vault.sync.repoe_fetcher import sync_repoe_data

console = Console()


def run_sync_pipeline(skip_fetch: bool = False, only: str | None = None) -> None:
    """Run the full PoE1 sync -> extract -> calc-index -> sqlite pipeline."""
    stages = {only} if only else {"fetch", "extract", "docs-index", "sqlite"}
    pob_meta: dict[str, str] = {}
    repoe_meta: dict[str, str] = {}
    counts: dict[str, int] = {}

    if "fetch" in stages and not skip_fetch:
        console.print("[cyan]1/4 Fetching Path of Building Community source...[/cyan]")
        pob_meta = sync_pob_source()
        console.print(f"    PoB: {pob_meta}")
        console.print("[cyan]    Fetching RePoE PoE1 JSONs...[/cyan]")
        repoe_meta = sync_repoe_data()
        console.print(f"    RePoE: {repoe_meta}")
    else:
        pob_meta = _detect_versions(POB_SRC_ROOT)
        pob_meta["source_mode"] = "cached"
        v_file = RAW_REPOE_ROOT / "version.txt"
        ev_file = RAW_REPOE_ROOT / "exported-version.txt"
        repoe_meta = {
            "repoe_version": v_file.read_text(encoding="utf-8").strip() if v_file.is_file() else "unknown",
            "repoe_exported_version": ev_file.read_text(encoding="utf-8").strip() if ev_file.is_file() else "unknown",
        }

    tree_ver = pob_meta.get("latest_tree_version", "3_30")

    if "extract" in stages:
        console.print("[cyan]2/4 Extracting normalized category-split JSONs...[/cyan]")
        PROCESSED_ROOT.mkdir(parents=True, exist_ok=True)
        counts.update(extract_uniques())
        counts.update(extract_bases())
        counts.update(extract_mods())
        counts.update(extract_skills())
        counts.update(extract_passives(tree_version=tree_ver))
        counts.update(extract_crafting())
        counts.update(extract_world())
        console.print(f"    Extracted: {counts}")

    if "docs-index" in stages:
        console.print("[cyan]3/4 Indexing PoB calculation engine Lua modules...[/cyan]")
        doc_counts = build_calc_source_index()
        counts.update(doc_counts)
        console.print(f"    Indexed: {doc_counts}")

    if "sqlite" in stages:
        console.print("[cyan]4/4 Building SQLite FTS5 index...[/cyan]")
        db_counts = build_sqlite_index()
        counts.update(db_counts)
        console.print(f"    SQLite: {db_counts}")

    manifest = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "pob": pob_meta,
        "repoe": repoe_meta,
        "counts": counts,
    }
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    console.print(f"[green]Sync complete! Manifest written to {MANIFEST_PATH}[/green]")
