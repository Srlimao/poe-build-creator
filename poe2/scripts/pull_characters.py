"""Standalone convenience script to pull PoE2 characters via PoB2's OAuth2 API."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.table import Table

from poe2_vault.paths import BUILDS_POE2_ROOT, OAUTH_TOKEN_CACHE_PATH
from poe2_vault.pob.api_commands import format_token_status, pull_and_save_character
from poe2_vault.pob.poe_api_auth import authorize_interactive, clear_token_cache, resolve_tokens
from poe2_vault.pob.poe_api_client import PoE2ApiClient, PoE2ApiError


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Pull Path of Exile 2 characters via PoB2's OAuth2 API and convert with headless PoB2."
    )
    parser.add_argument("name", nargs="?", help="Character name to pull (omit when using --all, --list, --status, or --logout).")
    parser.add_argument("--login", action="store_true", help="Run PoB2 PKCE OAuth2 browser login before proceeding.")
    parser.add_argument("--no-browser", action="store_true", help="Print OAuth URL without opening the browser.")
    parser.add_argument("--timeout", type=int, default=120, help="OAuth callback wait timeout in seconds (default: 120).")
    parser.add_argument("--status", action="store_true", help="Show local PoB2 OAuth token status and exit.")
    parser.add_argument("--logout", action="store_true", help="Delete cached local OAuth tokens and exit.")
    parser.add_argument("--list", dest="list_chars", action="store_true", help="List characters on the account.")
    parser.add_argument("--all", dest="all_chars", action="store_true", help="Pull all characters (optionally filtered by --league).")
    parser.add_argument("--league", default=None, help="Filter characters by league name.")
    parser.add_argument("-o", "--out-dir", type=Path, default=BUILDS_POE2_ROOT / "_imported", help="Output base directory.")
    parser.add_argument("--json-only", action="store_true", help="Save character.json only without headless PoB2 XML conversion.")
    parser.add_argument("--calc", action="store_true", help="Run headless PoB2 calculation and save calc.json.")
    parser.add_argument("--engine", default="auto", help="Headless PoB2 engine source: auto|live|snapshot|<snapshot_id>.")
    parser.add_argument("--realm", default="poe2", help="Realm code (default: poe2).")
    parser.add_argument("--delay", type=float, default=0.75, help="Delay in seconds between character requests in --all mode.")
    parser.add_argument("--sync-pob-settings", action="store_true", help="Sync refreshed tokens back to PoB2 Settings.xml.")
    parser.add_argument("--json", dest="as_json", action="store_true", help="Emit JSON output.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    console = Console()

    if args.logout:
        removed = clear_token_cache()
        if args.as_json:
            print(json.dumps({"cleared": removed, "cache_path": str(OAUTH_TOKEN_CACHE_PATH)}))
        else:
            msg = f"Cleared {OAUTH_TOKEN_CACHE_PATH}" if removed else "No cached token file to remove."
            console.print(f"[green]{msg}[/green]")
        return 0

    if args.status and not args.login:
        info = format_token_status(resolve_tokens())
        if args.as_json:
            print(json.dumps(info, indent=2))
        elif not info["authenticated"]:
            console.print("[yellow]Not authenticated.[/yellow] Run with `--login` (or `poe2-pob api-auth`) to sign in.")
        else:
            console.print(
                f"[green]Authenticated[/green] via [bold]{info['source']}[/bold] "
                f"(expired={info['expired']}, expires={info['expires_at'] or 'unknown'}, refresh={info['has_refresh']})"
            )
        return 0

    if args.login:
        tokens = authorize_interactive(
            timeout=args.timeout,
            open_browser=not args.no_browser,
            on_url=lambda url: console.print(f"[cyan]Open this URL to authorize PoB2:[/cyan]\n{url}"),
        )
        if not (args.list_chars or args.all_chars or args.name):
            info = format_token_status(tokens)
            print(json.dumps(info, indent=2) if args.as_json else f"Authenticated and cached tokens at {OAUTH_TOKEN_CACHE_PATH}")
            return 0
    else:
        tokens = resolve_tokens()
        if tokens is None:
            console.print("[red]No PoB2 OAuth token found. Run with `--login` or `poe2-pob api-auth` first.[/red]")
            return 1

    if not (args.list_chars or args.all_chars or args.name):
        console.print("[yellow]Specify a character name, --all, --list, --login, or --status.[/yellow]")
        return 2

    try:
        with PoE2ApiClient(tokens, realm=args.realm, sync_pob_settings=args.sync_pob_settings) as client:
            if args.list_chars:
                chars = client.list_characters(league=args.league)
                if args.as_json:
                    print(json.dumps(chars, indent=2))
                else:
                    tbl = Table(title=f"PoE2 Account Characters ({len(chars)})")
                    tbl.add_column("Name")
                    tbl.add_column("Class")
                    tbl.add_column("Level", justify="right")
                    tbl.add_column("League")
                    for c in chars:
                        tbl.add_row(str(c.get("name") or "?"), str(c.get("class") or "?"), str(c.get("level") or "?"), str(c.get("league") or "?"))
                    console.print(tbl)
                return 0

            names = (
                [str(c["name"]) for c in client.list_characters(league=args.league) if c.get("name")]
                if args.all_chars
                else [args.name]
            )
            results: list[dict[str, Any]] = []
            for idx, char_name in enumerate(names):
                if idx > 0 and args.delay > 0:
                    time.sleep(args.delay)
                results.append(
                    pull_and_save_character(
                        client, char_name, args.out_dir, json_only=args.json_only, calc=args.calc, engine=args.engine
                    )
                )
    except PoE2ApiError as exc:
        console.print(f"[red]{exc}[/red]")
        return 1

    if args.as_json:
        print(json.dumps(results, indent=2))
    else:
        for item in results:
            tag = f"[yellow]XML skipped: {item['import_error']}[/yellow]" if item["import_error"] else "[green]OK[/green]"
            console.print(f"{tag} {item['name']} (Lv {item['level']} {item['class']} - {item['league']}) -> {item['dir']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
