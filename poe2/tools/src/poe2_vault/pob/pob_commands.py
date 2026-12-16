"""CLI subcommands for poe2-pob (list, inspect, decode, encode, build-xml, calc)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from poe2_vault.pob.api_commands import register_api_commands
from poe2_vault.pob.build_planner_commands import register_build_planner_commands
from poe2_vault.trade.commands import register_trade_commands
from poe2_vault.pob.engine_snapshot import list_engine_snapshots, resolve_engine_root, save_engine_snapshot
from poe2_vault.pob.headless_runner import calculate_build
from poe2_vault.pob.inspector import inspect_pob_xml
from poe2_vault.pob.share_code_codec import encode_share_code
from poe2_vault.pob.source_loader import list_available_builds, load_pob_source
from poe2_vault.pob.xml_builder import build_pob_xml

console = Console()


def _copy_to_clipboard(text: str) -> None:
    """Copy text to the Windows clipboard via clip.exe."""
    clip = shutil.which("clip.exe") or shutil.which("clip")
    if not clip:
        raise RuntimeError("Windows clipboard utility 'clip.exe' not found on PATH.")
    proc = subprocess.run([clip], input=text, text=True, encoding="utf-8", check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"clip.exe failed with exit code {proc.returncode}.")


def _read_from_clipboard() -> str:
    """Read raw text from the Windows clipboard via PowerShell."""
    ps = shutil.which("powershell.exe") or shutil.which("pwsh")
    if not ps:
        raise RuntimeError("PowerShell executable not found on PATH to read clipboard.")
    proc = subprocess.run(
        [ps, "-NoProfile", "-Command", "Get-Clipboard -Raw"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Get-Clipboard failed: {proc.stderr.strip()}")
    payload = proc.stdout.strip()
    if not payload:
        raise typer.BadParameter("Clipboard is empty.")
    return payload


def register_pob_commands(app: typer.Typer) -> None:
    """Attach list, inspect, decode, encode, build-xml, and calc subcommands to poe2-pob."""

    @app.command("list")
    def cmd_list(
        query: str = typer.Option("", "--filter", help="Optional case-insensitive name filter."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """List builds in `builds/poe2/` and your local Path of Building (PoE2) `Builds/` folder."""
        builds = list_available_builds()
        if query:
            q = query.lower()
            builds = [b for b in builds if q in b["name"].lower() or q in b["path"].lower()]
        if as_json:
            typer.echo(json.dumps(builds, indent=2))
            return
        tbl = Table(title=f"Available PoB2 Builds ({len(builds)})")
        tbl.add_column("Source")
        tbl.add_column("Name")
        tbl.add_column("Modified")
        tbl.add_column("Path")
        for b in builds:
            tbl.add_row(b["source"], b["name"], b["modified"], b["path"])
        console.print(tbl)

    @app.command("inspect")
    def cmd_inspect(
        source: str = typer.Argument(..., help="PoB2 .xml path, pob.txt, folder, build name, pobb.in URL, or share code."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """Inspect skills, equipped gear, passives, and config of any PoB2 build."""
        xml_text, name = load_pob_source(source)
        info = inspect_pob_xml(xml_text, name=name)
        if as_json:
            typer.echo(json.dumps(info, indent=2))
            return
        b = info["build"]
        console.print(f"[bold]{name}[/bold] — Lv {b.get('level', '?')} {b.get('ascendClassName', '')} ({b.get('className', '')}), Tree {info['tree']['tree_version']} ({info['tree']['node_count']} nodes)")
        for sg in info["skills"]:
            gems = ", ".join(f"{g['name']}({g['level']}/{g['quality']})" for g in sg["gems"] if g["enabled"])
            console.print(f"  [{sg['index']}] {sg['slot'] or '-'}: {gems}")
        for slot, item in info["items"].items():
            console.print(f"  {slot}: {' | '.join(item['header'])}")

    @app.command("decode")
    def cmd_decode(
        input_src: str = typer.Argument(..., help="PoB2 share code, file path, build name, or pobb.in URL."),
        output: Path | None = typer.Option(None, "-o", "--output", help="Optional output XML path."),
    ) -> None:
        """Decode any PoB2 source into XML."""
        xml_text, _ = load_pob_source(input_src)
        if output:
            output.write_text(xml_text, encoding="utf-8")
            console.print(f"[green]Wrote decoded XML to {output}[/green]")
        else:
            typer.echo(xml_text)

    @app.command("encode")
    def cmd_encode(
        source: str = typer.Argument(..., help="PoB2 XML file path or build name."),
        output: Path | None = typer.Option(None, "-o", "--output", help="Optional output share-code file."),
        copy: bool = typer.Option(
            False,
            "-c",
            "--copy",
            help="Copy share code to clipboard (ready to paste into Solved Exile / PoB2).",
        ),
    ) -> None:
        """Encode a PoB2 XML file or build into a PoB2 share code."""
        xml_text, _ = load_pob_source(source)
        code = encode_share_code(xml_text)
        if output:
            output.write_text(code, encoding="utf-8")
            console.print(f"[green]Wrote share code to {output}[/green]")
        if copy:
            _copy_to_clipboard(code)
            console.print("[green]Copied share code to clipboard.[/green]")
        if not output and not copy:
            typer.echo(code)

    @app.command("save-code")
    def cmd_save_code(
        source: str | None = typer.Argument(
            None,
            help="Share code, file path, or pobb.in URL (omit when using --clipboard).",
        ),
        target_dir: Path = typer.Option(
            ...,
            "-d",
            "--dir",
            help="Target build directory where pob.xml and share-code.txt will be written.",
        ),
        from_clipboard: bool = typer.Option(
            False,
            "--clipboard",
            help="Read the share code from the Windows clipboard.",
        ),
    ) -> None:
        """Decode a PoB2 / Solved Exile build code and save pob.xml + share-code.txt."""
        if from_clipboard:
            raw_source = _read_from_clipboard()
        elif source:
            raw_source = source
        else:
            raise typer.BadParameter("Provide a source argument or pass --clipboard.")

        xml_text, _ = load_pob_source(raw_source)
        code = encode_share_code(xml_text)
        target_dir.mkdir(parents=True, exist_ok=True)
        xml_path = target_dir / "pob.xml"
        code_path = target_dir / "share-code.txt"
        xml_path.write_text(xml_text, encoding="utf-8")
        code_path.write_text(code, encoding="utf-8")

        info = inspect_pob_xml(xml_text, name=target_dir.name)
        b = info["build"]
        console.print(
            f"[green]Saved[/green] {xml_path} and {code_path} "
            f"(Lv {b.get('level', '?')} {b.get('ascendClassName', '')} / {b.get('className', '')}, "
            f"{info['tree']['node_count']} nodes, {len(info['skills'])} skill groups, {len(info['items'])} items)"
        )

    @app.command("build-xml")
    def cmd_build_xml(
        config_file: Path = typer.Argument(..., help="Path to declarative build config.json."),
        output: Path = typer.Option(..., "-o", "--output", help="Output PoB2 XML path."),
    ) -> None:
        """Compile a build config.json into PoB2 XML."""
        cfg = json.loads(config_file.read_text(encoding="utf-8"))
        xml_text = build_pob_xml(cfg)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(xml_text, encoding="utf-8")
        console.print(f"[green]Generated PoB2 XML at {output}[/green]")

    @app.command("calc")
    def cmd_calc(
        source: str = typer.Argument(..., help="PoB2 .xml path, pob.txt, folder, build name, pobb.in URL, or share code."),
        engine: str = typer.Option("auto", "--engine", help="Engine source: auto|live|snapshot|<snapshot_id>."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """Calculate real Offence and Defence stats via headless Path of Building 2."""
        xml_text, name = load_pob_source(source)
        res = calculate_build(xml_text, name=name, pob_src=resolve_engine_root(engine))
        res["engine_mode"] = engine
        if as_json:
            typer.echo(json.dumps(res, indent=2))
            return

        tbl = Table(title=f"PoB2 Calculation: {res['build_name']} (Lv {res['level']} {res['ascendancy']} / {res['class']})")
        tbl.add_column("Category")
        tbl.add_column("Metric")
        tbl.add_column("Value")
        for sec in ("offence", "defence", "attributes"):
            for k, v in res[sec].items():
                tbl.add_row(sec.title(), k, str(v))
        console.print(tbl)

    @app.command("engine-snapshot")
    def cmd_engine_snapshot(
        no_verify: bool = typer.Option(False, "--no-verify", help="Skip smoke-test verification after saving."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """Save a slim preserved PoB2 headless calculation engine snapshot."""
        entry = save_engine_snapshot(verify=not no_verify)
        if as_json:
            typer.echo(json.dumps(entry, indent=2))
            return
        console.print(
            f"[green]Saved snapshot[/green] {entry['id']} ({entry['size_mb']} MB, verified={entry['verified']}) -> {entry['path']}"
        )

    @app.command("engine-list")
    def cmd_engine_list(
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """List saved PoB2 headless calculation engine snapshots."""
        snaps = list_engine_snapshots()
        if as_json:
            typer.echo(json.dumps(snaps, indent=2))
            return
        tbl = Table(title=f"Preserved PoB2 Engine Snapshots ({len(snaps)})")
        tbl.add_column("ID")
        tbl.add_column("Version")
        tbl.add_column("Tree")
        tbl.add_column("Size (MB)")
        tbl.add_column("Verified")
        tbl.add_column("Saved At")
        for s in snaps:
            tbl.add_row(str(s["id"]), str(s.get("pob_version", "?")), str(s.get("tree_version", "?")), str(s.get("size_mb", "?")), str(s.get("verified", False)), str(s.get("saved_at", ""))[:19])
        console.print(tbl)

    @app.command("mentor")
    def cmd_mentor(
        host: str = typer.Option("127.0.0.1", "--host", help="Bind address (use 0.0.0.0 or --lan for LAN access)."),
        lan: bool = typer.Option(False, "--lan", help="Expose Mentor dashboard on your local network (0.0.0.0)."),
        port: int = typer.Option(8765, "--port", help="HTTP port (default: 8765)."),
        no_browser: bool = typer.Option(False, "--no-browser", help="Do not open browser automatically."),
        character: str | None = typer.Option(None, "--character", help="Initial character name to monitor."),
        league: str | None = typer.Option(None, "--league", help="Initial Trade2 league."),
        autostart: bool = typer.Option(False, "--autostart", help="Start the repeating scan timer immediately."),
    ) -> None:
        """Start the local (or LAN) PoE2 Gear Mentor dashboard."""
        from poe2_vault.mentor.server import run_mentor_server

        bind_host = "0.0.0.0" if lan else host
        run_mentor_server(
            host=bind_host,
            port=port,
            open_browser=not no_browser,
            character=character,
            league=league,
            autostart=autostart,
        )

    register_build_planner_commands(app, console, _copy_to_clipboard)
    register_api_commands(app, console)
    register_trade_commands(app, console)
