"""Passive tree connectivity and level-progression inspector for PoE2 .build files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.table import Table

from poe2_vault.paths import BUILDS_POE2_ROOT
from poe2_vault.pob.build_planner_data import (
    find_unreachable,
    infer_node_ascendancy,
    load_ref_data,
    parse_level_interval,
)

app = typer.Typer(add_completion=False)
console = Console()


def _discover(paths: list[Path]) -> list[Path]:
    if not paths:
        return sorted(BUILDS_POE2_ROOT.rglob("*.build"))
    out: list[Path] = []
    for p in paths:
        out.extend(sorted(p.rglob("*.build")) if p.is_dir() else [p])
    return out


def _resolve_starts(asc: str | None, ref) -> tuple[list[str], str | None, str | None]:
    cls_name = ref.asc_id_to_class.get(asc) or (asc if asc in ref.valid_classes else None) if asc else None
    cls_num = ref.class_starts.get(cls_name) if cls_name else None
    asc_num = ref.asc_starts.get(asc) if asc in ref.asc_starts else None
    starts = [s for s in (cls_num, asc_num) if s] or list(ref.class_starts.values())
    cls_sid = ref.nodes[cls_num].get("id") if cls_num in ref.nodes else None
    asc_sid = ref.nodes[asc_num].get("id") if asc_num in ref.nodes else None
    return starts, cls_sid, asc_sid


def inspect_tree(path: Path) -> dict[str, Any]:
    """Analyze connectivity, non-allocatable nodes, and stage notables for one .build file."""
    ref = load_ref_data()
    data = json.loads(path.read_text(encoding="utf-8"))
    asc = data.get("ascendancy")
    starts, cls_sid, asc_sid = _resolve_starts(asc, ref)

    parsed: list[tuple[str, str, tuple[int, int]]] = []
    illegal: list[str] = []
    dummy_errs: list[str] = []
    for item in data.get("passives") or []:
        pid = item if isinstance(item, str) else item.get("id") if isinstance(item, dict) else None
        iv = (0, 100) if isinstance(item, str) else parse_level_interval(item.get("level_interval"), "passives", dummy_errs) if isinstance(item, dict) else None
        if not isinstance(pid, str) or iv is None:
            continue
        num = ref.str_to_num.get(pid)
        if not num:
            illegal.append(f"{pid} (unknown)")
            continue
        node = ref.nodes[num]
        if node.get("classStartIndex") or node.get("isAscendancyStart") or node.get("isMastery") or node.get("isProxy") or node.get("isOnlyImage"):
            illegal.append(f"{pid} ({node.get('name') or 'non-allocatable'})")
        parsed.append((pid, num, iv))

    bad_levels: list[tuple[int, list[str]]] = []
    for lvl in range(1, 101):
        active = {num for _, num, (lo, hi) in parsed if lo <= lvl <= hi}
        if not active:
            continue
        unreach = find_unreachable(starts, active, ref.adj)
        if unreach:
            bad_levels.append((lvl, sorted(str(ref.nodes[k].get("id") or k) for k in unreach)))

    intervals = sorted({iv for _, _, iv in parsed})
    stage_rows: list[dict[str, Any]] = []
    seen_notables: set[str] = set()
    for iv in intervals:
        active_at_lo = {num for _, num, (lo, hi) in parsed if lo <= iv[0] <= hi}
        iv_nums = {num for _, num, node_iv in parsed if node_iv == iv}
        unreach = find_unreachable(starts, active_at_lo, ref.adj)
        main_cnt = sum(1 for num in active_at_lo if not infer_node_ascendancy(ref.nodes[num]))
        asc_cnt = len(active_at_lo) - main_cnt
        new_notables: list[str] = []
        for num in sorted(iv_nums, key=lambda n: str(ref.nodes[n].get("name") or "")):
            node = ref.nodes[num]
            if (node.get("isNotable") or node.get("isKeystone")) and num not in seen_notables:
                seen_notables.add(num)
                new_notables.append(str(node.get("name") or node.get("id")))
        stage_rows.append({
            "interval": list(iv),
            "main": main_cnt,
            "ascendancy": asc_cnt,
            "total": len(active_at_lo),
            "unreachable": sorted(str(ref.nodes[k].get("id") or k) for k in unreach),
            "new_highlights": new_notables,
        })

    return {
        "path": str(path),
        "name": data.get("name") or path.stem,
        "ascendancy": asc,
        "class_start": cls_sid,
        "ascendancy_start": asc_sid,
        "illegal_nodes": sorted(set(illegal)),
        "broken_levels": bad_levels,
        "stages": stage_rows,
        "ok": len(illegal) == 0 and len(bad_levels) == 0,
    }


@app.command()
def main(
    paths: list[Path] = typer.Argument(None, help="Optional .build files or directories (defaults to builds/poe2/**/*.build)."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Verify every passive node connects back to the class/ascendancy start across all levels."""
    files = _discover(paths or [])
    if not files:
        console.print("[red]No .build files found.[/red]")
        raise typer.Exit(code=1)

    reports = [inspect_tree(p) for p in files]
    all_ok = all(r["ok"] for r in reports)
    if as_json:
        typer.echo(json.dumps({"ok": all_ok, "files": reports}, indent=2))
        if not all_ok:
            raise typer.Exit(code=1)
        return

    for r in reports:
        tbl = Table(title=f"{r['name']} ({r['ascendancy']}) — Starts: {r['class_start']} / {r['ascendancy_start']}")
        for col in ("Interval", "Main", "Asc", "Total", "Connected", "New Keystones & Notables"):
            tbl.add_column(col)
        for st in r["stages"]:
            conn_txt = "[green]OK[/green]" if not st["unreachable"] else f"[red]BROKEN ({len(st['unreachable'])}: {st['unreachable'][:3]})[/red]"
            hl = ", ".join(st["new_highlights"][:8]) + (" ..." if len(st["new_highlights"]) > 8 else "")
            tbl.add_row(str(st["interval"]), str(st["main"]), str(st["ascendancy"]), str(st["total"]), conn_txt, hl or "-")
        console.print(tbl)
        if r["illegal_nodes"]:
            console.print(f"  [red]Illegal non-allocatable nodes:[/red] {r['illegal_nodes']}")
        if r["broken_levels"]:
            first_lvl, sample = r["broken_levels"][0]
            console.print(f"  [red]Disconnected at {len(r['broken_levels'])} character levels[/red] (e.g. L{first_lvl}: {sample[:5]})")

    if not all_ok:
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
