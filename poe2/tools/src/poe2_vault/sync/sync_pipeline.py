"""Orchestrate PoB2 + GGG Tree + RePoE2 sync, snapshot preservation, extraction, and SQLite build."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from rich.console import Console

from poe2_vault.engine_docs.calc_indexer import build_calc_source_index
from poe2_vault.extract.bases_extractor import extract_bases
from poe2_vault.extract.crafting_extractor import extract_crafting
from poe2_vault.extract.mods_extractor import extract_mods
from poe2_vault.extract.passives_extractor import extract_passives
from poe2_vault.extract.patch_notes_extractor import extract_patch_notes
from poe2_vault.extract.skills_extractor import extract_skills
from poe2_vault.extract.uniques_extractor import extract_uniques
from poe2_vault.extract.world_extractor import extract_world
from poe2_vault.index.builder import build_sqlite_index
from poe2_vault.paths import (
    MANIFEST_PATH,
    PATCH_NOTES_PROCESSED_ROOT,
    POB_SRC_ROOT,
    PROCESSED_ROOT,
    RAW_GGG_TREE_ROOT,
    RAW_REPOE_ROOT,
)
from poe2_vault.pob.engine_snapshot import list_engine_snapshots, save_engine_snapshot
from poe2_vault.sync.ggg_tree_fetcher import sync_ggg_tree
from poe2_vault.sync.pob_fetcher import _detect_versions, sync_pob_source
from poe2_vault.sync.repoe_fetcher import sync_repoe_data

console = Console()


def _cached_ggg_meta() -> dict[str, Any]:
    mfile = RAW_GGG_TREE_ROOT / "_meta.json"
    if mfile.is_file():
        data = json.loads(mfile.read_text(encoding="utf-8"))
        return {"ggg_tree_tag": data.get("tag", "unknown"), "status": "cached", "bytes": data.get("bytes", 0)}
    return {"ggg_tree_tag": "missing", "status": "missing", "bytes": 0}


def run_sync_pipeline(
    skip_fetch: bool = False,
    use_local: bool = False,
    only: str | None = None,
    no_pob: bool = False,
    tree_source: str = "auto",
    snapshot_engine: bool = False,
    branch: str = "dev",
) -> None:
    """Run the full PoE2 multi-source sync -> extract -> calc-index -> sqlite pipeline."""
    stages = {only} if only else {"fetch", "extract", "docs-index", "sqlite"}
    pob_meta: dict[str, str] = {}
    ggg_meta: dict[str, Any] = {}
    repoe_meta: dict[str, str] = {}
    snap_meta: dict[str, Any] = {}
    counts: dict[str, int] = {}

    if "fetch" in stages and not skip_fetch:
        if not no_pob:
            console.print("[cyan]1/4 Fetching Path of Building Community (PoE2) source...[/cyan]")
            try:
                pob_meta = sync_pob_source(use_local=use_local, branch=branch)
                console.print(f"    PoB2: {pob_meta}")
            except Exception as exc:
                console.print(f"[yellow]    Warning: PoB2 fetch failed ({exc}); falling back to cached/GGG/RePoE.[/yellow]")
                if (POB_SRC_ROOT / "src" / "HeadlessWrapper.lua").is_file():
                    pob_meta = _detect_versions(POB_SRC_ROOT)
                    pob_meta["source_mode"] = "cached-fallback"
                else:
                    no_pob = True
                    pob_meta = {"source_mode": "disabled-fallback"}
        else:
            pob_meta = {"source_mode": "disabled (--no-pob)"}

        console.print("[cyan]    Fetching GGG official poe2-skilltree-export...[/cyan]")
        ggg_meta = sync_ggg_tree()
        console.print(f"    GGG Tree: {ggg_meta}")

        console.print("[cyan]    Fetching RePoE PoE2 JSONs...[/cyan]")
        repoe_meta = sync_repoe_data()
        console.print(f"    RePoE2: {repoe_meta}")
    else:
        pob_meta = _detect_versions(POB_SRC_ROOT) if not no_pob else {"source_mode": "disabled (--no-pob)"}
        if not no_pob:
            pob_meta["source_mode"] = "cached"
        ggg_meta = _cached_ggg_meta()
        v_file = RAW_REPOE_ROOT / "version.txt"
        repoe_meta = {"repoe_version": v_file.read_text(encoding="utf-8").strip() if v_file.is_file() else "unknown"}

    pob_ready = (not no_pob) and (POB_SRC_ROOT / "src" / "HeadlessWrapper.lua").is_file()
    if only in {None, "fetch"} and (snapshot_engine or (pob_ready and not list_engine_snapshots())):
        console.print("[cyan]    Saving verified slim PoB2 damage engine snapshot...[/cyan]")
        snap_entry = save_engine_snapshot(POB_SRC_ROOT, verify=True)
        snap_meta = {
            "id": snap_entry["id"],
            "size_mb": snap_entry["size_mb"],
            "verified": snap_entry["verified"],
            "saved_at": snap_entry["saved_at"],
        }
        console.print(f"    Snapshot: {snap_meta}")
    elif list_engine_snapshots():
        latest = list_engine_snapshots()[-1]
        snap_meta = {"id": latest["id"], "size_mb": latest.get("size_mb"), "verified": latest.get("verified")}

    tree_ver = pob_meta.get("latest_tree_version", "0_5")
    use_pob = not no_pob
    effective_tree_source = "ggg" if no_pob else tree_source

    if "extract" in stages:
        console.print("[cyan]2/4 Extracting normalized category-split JSONs...[/cyan]")
        PROCESSED_ROOT.mkdir(parents=True, exist_ok=True)
        counts.update(extract_uniques(use_pob=use_pob))
        counts.update(extract_bases(use_pob=use_pob))
        counts.update(extract_mods(use_pob=use_pob))
        counts.update(extract_skills(use_pob=use_pob))
        counts.update(extract_passives(tree_version=tree_ver, source=effective_tree_source))
        counts.update(extract_crafting(use_pob=use_pob))
        counts.update(extract_world(use_pob=use_pob))
        counts.update(extract_patch_notes())
        console.print(f"    Extracted: {counts}")

    if "docs-index" in stages:
        console.print("[cyan]3/4 Indexing PoB2 calculation engine Lua modules...[/cyan]")
        doc_counts = build_calc_source_index()
        counts.update(doc_counts)
        console.print(f"    Indexed: {doc_counts}")

    if "sqlite" in stages:
        console.print("[cyan]4/4 Building SQLite FTS5 index...[/cyan]")
        db_counts = build_sqlite_index()
        counts.update(db_counts)
        console.print(f"    SQLite: {db_counts}")

    pn_idx_file = PATCH_NOTES_PROCESSED_ROOT / "index.json"
    patch_meta = json.loads(pn_idx_file.read_text(encoding="utf-8")) if pn_idx_file.is_file() else {}
    manifest = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "pob": pob_meta,
        "ggg_tree": ggg_meta,
        "repoe": repoe_meta,
        "engine_snapshot": snap_meta,
        "patch_notes": patch_meta,
        "counts": counts,
    }
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    console.print(f"[green]Sync complete! Manifest written to {MANIFEST_PATH}[/green]")
