"""Standalone launcher for the local (or LAN) PoE2 Gear Mentor dashboard."""

from __future__ import annotations

import typer

from poe2_vault.mentor.server import run_mentor_server

app = typer.Typer(name="mentor.py", help="Launch the local PoE2 Gear Mentor web dashboard.")


@app.command()
def main(
    host: str = typer.Option("127.0.0.1", "--host", help="Bind address (use 0.0.0.0 or --lan for LAN access)."),
    lan: bool = typer.Option(False, "--lan", help="Expose Mentor dashboard on your local network (0.0.0.0)."),
    port: int = typer.Option(8765, "--port", help="HTTP port (default: 8765)."),
    no_browser: bool = typer.Option(False, "--no-browser", help="Do not open browser automatically."),
    character: str | None = typer.Option(None, "--character", help="Initial character name to monitor."),
    league: str | None = typer.Option(None, "--league", help="Initial Trade2 league."),
    autostart: bool = typer.Option(False, "--autostart", help="Start the repeating scan timer immediately."),
) -> None:
    bind_host = "0.0.0.0" if lan else host
    run_mentor_server(
        host=bind_host,
        port=port,
        open_browser=not no_browser,
        character=character,
        league=league,
        autostart=autostart,
    )


if __name__ == "__main__":
    app()
