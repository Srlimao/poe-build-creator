"""CLI entrypoints for poe-sync, poe-query, and poe-pob."""

from __future__ import annotations

import typer

from poe1_vault.index.query_items import register_item_commands
from poe1_vault.index.query_mods import register_mod_commands
from poe1_vault.index.query_passives import register_passive_commands
from poe1_vault.index.query_skills import register_skill_commands
from poe1_vault.index.query_world import register_world_commands
from poe1_vault.pob.pob_commands import register_pob_commands

sync_app = typer.Typer(name="poe-sync", help="Sync PoB + RePoE data and build SQLite FTS5 index.")
query_app = typer.Typer(name="poe-query", help="Query PoE1 items, mods, skills, passives, and world data.")
pob_app = typer.Typer(name="poe-pob", help="Decode/encode PoB share codes, build XML, and run headless PoB.")


@sync_app.callback(invoke_without_command=True)
def sync_main(
    skip_fetch: bool = typer.Option(False, "--skip-fetch", help="Reuse existing pob-src and raw/repoe data."),
    only: str | None = typer.Option(None, "--only", help="Run a single stage: fetch|extract|docs-index|sqlite"),
) -> None:
    """Run the full PoE1 data synchronization and indexing pipeline."""
    from poe1_vault.sync.sync_pipeline import run_sync_pipeline

    run_sync_pipeline(skip_fetch=skip_fetch, only=only)


register_item_commands(query_app)
register_mod_commands(query_app)
register_skill_commands(query_app)
register_passive_commands(query_app)
register_world_commands(query_app)
register_pob_commands(pob_app)
