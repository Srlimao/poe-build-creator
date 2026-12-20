"""CLI subcommands for PoE2 In-Game Build Planner (.build) validation and PoB2 XML export."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import typer
from rich.console import Console

from poe2_vault.pob.build_planner_validator import validate_build_file
from poe2_vault.pob.build_to_pob import convert_build_file_to_pob_xml
from poe2_vault.pob.build_to_pob_bundle import convert_build_bundle_to_pob_xml
from poe2_vault.pob.share_code_codec import encode_share_code
from poe2_vault.pob.xml_builder import DEFAULT_TREE_VERSION


def register_build_planner_commands(
    app: typer.Typer,
    console: Console,
    copy_fn: Callable[[str], None],
) -> None:
    """Attach validate-build and build-to-pob subcommands to poe2-pob."""

    @app.command("validate-build")
    def cmd_validate_build(
        build_file: Path = typer.Argument(..., help="Path to a PoE2 In-Game Build Planner .build JSON file."),
        strict: bool = typer.Option(False, "--strict", help="Fail with exit code 1 on warnings as well as errors."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """Validate a PoE2 Build Planner .build JSON file (schema, tree connectivity, gem IDs, slots)."""
        report = validate_build_file(build_file)
        ok = report["valid"] and (not strict or not report["warnings"])
        if as_json:
            typer.echo(json.dumps(report, indent=2))
        else:
            status = "[green]VALID[/green]" if ok else "[red]INVALID[/red]"
            s = report.get("summary") or {}
            console.print(
                f"{status} {report['path']} — {s.get('name') or '?'} "
                f"(asc={s.get('ascendancy')}, passives={s.get('passive_entries', 0)}, "
                f"skills={s.get('skills', 0)}, slots={s.get('inventory_slots', 0)})"
            )
            for err in report["errors"]:
                console.print(f"  [red]ERROR:[/red] {err}")
            for warn in report["warnings"]:
                console.print(f"  [yellow]WARN:[/yellow] {warn}")
        if not ok:
            raise typer.Exit(code=1)

    @app.command("build-to-pob")
    def cmd_build_to_pob(
        build_file: Path = typer.Argument(..., help="Path to a .build file, a .zip bundle, or a folder of .build variants."),
        output: Path | None = typer.Option(
            None, "-o", "--output", help="Output PoB2 XML path (defaults to pob.xml / <stem>.pob.xml)."
        ),
        share_code: Path | None = typer.Option(
            None, "--share-code", help="Optional output path for PoB2/Solved Exile share-code.txt."
        ),
        copy: bool = typer.Option(False, "-c", "--copy", help="Copy PoB2 share code to Windows clipboard."),
        tree_version: str = typer.Option(DEFAULT_TREE_VERSION, "--tree-version", help="PoB2 treeVersion attribute."),
        synth_gear: bool = typer.Option(
            True, "--synth-gear/--no-synth-gear", help="Auto-synthesize legal stage-scaled rare items from inventory_slots notes."
        ),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON summary."),
    ) -> None:
        """Convert a .build file, .zip bundle, or directory into multi-stage PoB2 XML."""
        is_bundle = build_file.is_dir() or build_file.suffix.lower() == ".zip"
        if output is not None:
            out_path = output
        elif build_file.is_dir():
            out_path = build_file / "pob.xml"
        elif build_file.suffix.lower() == ".zip":
            out_path = build_file.with_suffix(".pob.xml")
        else:
            out_path = build_file.with_name("pob.xml")

        if is_bundle:
            xml_text, summary = convert_build_bundle_to_pob_xml(build_file, tree_version=tree_version, synth_gear=synth_gear)
        else:
            xml_text, summary = convert_build_file_to_pob_xml(build_file, tree_version=tree_version, synth_gear=synth_gear)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(xml_text, encoding="utf-8")

        code_text: str | None = None
        if share_code is not None or copy:
            code_text = encode_share_code(xml_text)
        if share_code is not None and code_text is not None:
            share_code.parent.mkdir(parents=True, exist_ok=True)
            share_code.write_text(code_text, encoding="utf-8")
        if copy and code_text is not None:
            copy_fn(code_text)

        summary["output"] = str(out_path)
        if share_code is not None:
            summary["share_code"] = str(share_code)
        if as_json:
            typer.echo(json.dumps(summary, indent=2))
            return

        console.print(
            f"[green]Converted[/green] {build_file.name} -> {out_path} "
            f"({len(summary['stages'])} stages, Lv {summary['level']} {summary['ascendancy']} / {summary['class']})"
        )
        if share_code is not None:
            console.print(f"[green]Wrote share code to[/green] {share_code}")
        if copy:
            console.print("[green]Copied share code to clipboard.[/green]")
