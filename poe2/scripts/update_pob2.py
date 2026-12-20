"""Check and update Path of Building 2 (PoB2), RePoE2, SQLite index, and engine snapshot."""

from __future__ import annotations

import contextlib
import io
import json
from typing import Any

import typer
from rich.console import Console

from poe2_vault.paths import POB_SRC_ROOT
from poe2_vault.pob.engine_snapshot import save_engine_snapshot
from poe2_vault.sync.pob_fetcher import _detect_versions, sync_pob_source
from poe2_vault.sync.source_checker import check_all_sources
from poe2_vault.sync.sync_pipeline import run_sync_pipeline

app = typer.Typer(
    name="update_pob2.py",
    help="Check for PoB2 / RePoE2 / GGG Tree updates and pull + rebuild local engine & SQLite index.",
)
console = Console()


def _source_status(report: dict[str, Any], name: str) -> str:
    for entry in report.get("sources") or []:
        if entry.get("source") == name:
            return str(entry.get("status") or "UNKNOWN")
    return "UNKNOWN"


@app.command()
def main(
    check: bool = typer.Option(False, "--check", "--check-only", help="Check status only; exit 2 if updates are available."),
    branch: str = typer.Option("dev", "--branch", help="PoB2 GitHub branch to track (dev or master)."),
    local: bool = typer.Option(False, "--local", help="Copy PoB2 source from local desktop install instead of GitHub."),
    pob_only: bool = typer.Option(False, "--pob-only", help="Only update poe2/engine/pob-src and engine snapshot (skip RePoE/SQLite)."),
    force: bool = typer.Option(False, "--force", help="Force update and rebuild even if already up to date."),
    no_snapshot: bool = typer.Option(False, "--no-snapshot", help="Skip saving/verifying an engine snapshot after update."),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON output."),
) -> None:
    """Check upstream PoB2/data sources and update local PoB2 engine + index when needed."""
    before = _detect_versions(POB_SRC_ROOT)
    # Silence rich table output during --json mode so stdout stays valid JSON.
    if as_json:
        with contextlib.redirect_stdout(io.StringIO()):
            pre_report = check_all_sources(as_json=False, branch=branch)
    else:
        pre_report = check_all_sources(as_json=False, branch=branch)

    pob_needs_update = _source_status(pre_report, "pob2_github") in {"NOT_CACHED", "UPDATE_AVAILABLE"}
    snap_needs_update = _source_status(pre_report, "pob2_engine_snapshot") in {"NOT_CACHED", "UPDATE_AVAILABLE"}
    any_needs_update = bool(pre_report.get("has_updates"))

    if check:
        if as_json:
            typer.echo(json.dumps({"before": before, **pre_report}, indent=2))
        exit_code = 2 if (pob_needs_update if pob_only else any_needs_update) else 0
        raise typer.Exit(code=exit_code)

    should_run = force or local or (pob_needs_update or snap_needs_update if pob_only else any_needs_update)
    if not should_run:
        payload = {"updated": False, "before": before, "after": before, "report": pre_report}
        if as_json:
            typer.echo(json.dumps(payload, indent=2))
        else:
            console.print("[green]PoB2 and all upstream data sources are already up to date.[/green]")
        return

    snap_meta: dict[str, Any] | None = None
    pob_meta: dict[str, str] | None = None
    mode = "pob-only" if pob_only else "full-sync"

    def _run_update() -> None:
        nonlocal pob_meta, snap_meta
        if pob_only:
            pob_meta = sync_pob_source(use_local=local, branch=branch)
            if not no_snapshot:
                snap = save_engine_snapshot(POB_SRC_ROOT, verify=True)
                snap_meta = {"id": snap["id"], "size_mb": snap["size_mb"], "verified": snap["verified"]}
        else:
            run_sync_pipeline(
                use_local=local,
                snapshot_engine=not no_snapshot,
                branch=branch,
            )

    if as_json:
        with contextlib.redirect_stdout(io.StringIO()):
            _run_update()
    else:
        console.print(f"[cyan]Updating PoB2 ({mode}, branch={branch})...[/cyan]")
        _run_update()

    after = _detect_versions(POB_SRC_ROOT)
    if as_json:
        with contextlib.redirect_stdout(io.StringIO()):
            post_report = check_all_sources(as_json=False, branch=branch)
    else:
        post_report = check_all_sources(as_json=False, branch=branch)

    if pob_meta and pob_meta.get("warning") and not as_json:
        console.print(f"[yellow]Warning: {pob_meta['warning']}[/yellow]")

    summary = {
        "updated": True,
        "mode": mode,
        "before": before,
        "after": after,
        "pob_meta": pob_meta,
        "snapshot": snap_meta,
        "report": post_report,
    }
    if as_json:
        typer.echo(json.dumps(summary, indent=2))
        return

    console.print(
        f"[green]PoB2 updated:[/green] "
        f"{before.get('commit')} ({before.get('pob_version')}, tree={before.get('latest_tree_version')}) -> "
        f"{after.get('commit')} ({after.get('pob_version')}, tree={after.get('latest_tree_version')})"
    )


if __name__ == "__main__":
    app()
