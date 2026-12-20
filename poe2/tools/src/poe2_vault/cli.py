"""CLI entrypoints for poe2-sync, poe2-query, and poe2-pob."""

from __future__ import annotations

import typer

from poe2_vault.index.query_items import register_item_commands
from poe2_vault.index.query_mods import register_mod_commands
from poe2_vault.index.query_passives import register_passive_commands
from poe2_vault.index.query_patch import register_patch_commands
from poe2_vault.index.query_skills import register_skill_commands
from poe2_vault.index.query_world import register_world_commands
from poe2_vault.pob.pob_commands import register_pob_commands

sync_app = typer.Typer(name="poe2-sync", help="Sync PoB2 + RePoE PoE2 data and build SQLite FTS5 index.")
query_app = typer.Typer(name="poe2-query", help="Query PoE2 items, mods, skills, passives, and world data.")
pob_app = typer.Typer(name="poe2-pob", help="Decode/encode PoB2 share codes, build XML, and run headless PoB2.")


@sync_app.callback(invoke_without_command=True)
def sync_main(
    skip_fetch: bool = typer.Option(False, "--skip-fetch", help="Reuse existing pob-src, ggg_tree, and raw/repoe data."),
    local: bool = typer.Option(False, "--local", help="Copy PoB2 source from local AppData/Program Files install."),
    only: str | None = typer.Option(None, "--only", help="Run a single stage: fetch|extract|docs-index|sqlite"),
    audit: bool = typer.Option(False, "--audit", help="Audit synced PoB2 data for 1.0 / major-patch drift without re-syncing."),
    check_sources: bool = typer.Option(False, "--check-sources", help="Check PoB2 GitHub, GGG skilltree-export, RePoE2, Trade2 API, and engine snapshot."),
    no_pob: bool = typer.Option(False, "--no-pob", help="Extract strictly from official GGG Tree + RePoE2 JSONs without PoB Lua."),
    tree_source: str = typer.Option("auto", "--tree-source", help="Passive tree source: auto|pob|ggg"),
    snapshot_engine: bool = typer.Option(False, "--snapshot-engine", help="Save and verify a slim preserved headless PoB2 damage engine snapshot."),
    branch: str = typer.Option("dev", "--branch", help="PoB2 GitHub branch to check/sync (dev|master)."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output (with --audit or --check-sources)."),
) -> None:
    """Run the full PoE2 data synchronization and indexing pipeline (or --audit / --check-sources)."""
    if check_sources:
        from poe2_vault.sync.source_checker import check_all_sources

        check_all_sources(as_json=as_json, branch=branch)
        return
    if audit:
        from poe2_vault.sync.release_audit import run_release_audit

        run_release_audit(as_json=as_json)
        return
    from poe2_vault.sync.sync_pipeline import run_sync_pipeline

    run_sync_pipeline(
        skip_fetch=skip_fetch,
        use_local=local,
        only=only,
        no_pob=no_pob,
        tree_source=tree_source,
        snapshot_engine=snapshot_engine,
        branch=branch,
    )


register_item_commands(query_app)
register_mod_commands(query_app)
register_skill_commands(query_app)
register_passive_commands(query_app)
register_world_commands(query_app)
register_patch_commands(query_app)
register_pob_commands(pob_app)
