"""PoB2 OAuth API subcommands (`api-auth`, `api-chars`, `api-pull`) and shared pull helper."""

from __future__ import annotations

import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.table import Table

from poe2_vault.paths import BUILDS_POE2_ROOT, OAUTH_TOKEN_CACHE_PATH
from poe2_vault.pob.headless_runner import import_character_json
from poe2_vault.pob.poe_api_auth import (
    OAuthTokens,
    authorize_interactive,
    clear_token_cache,
    resolve_tokens,
)
from poe2_vault.pob.poe_api_client import PoE2ApiClient, PoE2ApiError

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify_character_name(name: str) -> str:
    """Convert a character name into a filesystem-safe folder slug."""
    slug = _SLUG_RE.sub("-", name.strip().lower()).strip("-")
    return slug or "character"


def format_token_status(tokens: OAuthTokens | None) -> dict[str, Any]:
    """Return non-secret metadata describing resolved OAuth tokens."""
    if tokens is None:
        return {"authenticated": False, "source": None, "expired": None, "expires_at": None, "has_refresh": False}
    expires_at = (
        datetime.fromtimestamp(tokens.token_expiry, tz=timezone.utc).isoformat()
        if tokens.token_expiry > 0
        else None
    )
    return {
        "authenticated": bool(tokens.access_token or tokens.refresh_token),
        "source": tokens.source,
        "expired": tokens.is_expired(),
        "expires_at": expires_at,
        "has_refresh": bool(tokens.refresh_token),
    }


def obtain_tokens(
    *,
    login: bool = False,
    no_browser: bool = False,
    timeout: int = 120,
    console: Console | None = None,
) -> OAuthTokens:
    """Resolve existing OAuth tokens or launch PoB2 interactive OAuth login."""
    if not login:
        existing = resolve_tokens()
        if existing is not None:
            return existing
        raise typer.BadParameter(
            "No PoB2 OAuth token found. Run `poe2-pob api-auth` (or pass `--login`) to sign in."
        )

    def _on_url(url: str) -> None:
        if console is not None:
            console.print(f"[cyan]Open this URL to authorize PoB2:[/cyan]\n{url}")

    return authorize_interactive(timeout=timeout, open_browser=not no_browser, on_url=_on_url)


def pull_and_save_character(
    client: PoE2ApiClient,
    char_name: str,
    out_dir: Path,
    *,
    json_only: bool = False,
    calc: bool = False,
    engine: str = "auto",
) -> dict[str, Any]:
    """Fetch one character via PoE2 API, save `character.json`, and convert via headless PoB2."""
    payload = client.get_character(char_name)
    char = payload.get("character", {})
    actual_name = str(char.get("name") or char_name)
    target_dir = out_dir / slugify_character_name(actual_name)
    target_dir.mkdir(parents=True, exist_ok=True)

    files: list[str] = []
    json_path = target_dir / "character.json"
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    files.append(str(json_path))

    calc_result: dict[str, Any] | None = None
    import_error: str | None = None
    if not json_only:
        try:
            imported = import_character_json(payload, name=actual_name, engine=engine, calculate=calc)
            xml_path = target_dir / "pob.xml"
            code_path = target_dir / "share-code.txt"
            xml_path.write_text(imported["xml"], encoding="utf-8")
            code_path.write_text(imported["share_code"], encoding="utf-8")
            files.extend([str(xml_path), str(code_path)])
            if calc and imported.get("calc") is not None:
                calc_result = imported["calc"]
                calc_path = target_dir / "calc.json"
                calc_path.write_text(json.dumps(calc_result, indent=2), encoding="utf-8")
                files.append(str(calc_path))
        except Exception as exc:
            import_error = str(exc)

    return {
        "name": actual_name,
        "class": str(char.get("class") or ""),
        "level": int(char.get("level") or 0),
        "league": str(char.get("league") or ""),
        "dir": str(target_dir),
        "files": files,
        "calc": calc_result,
        "import_error": import_error,
    }


def register_api_commands(app: typer.Typer, console: Console) -> None:
    """Attach `api-auth`, `api-chars`, and `api-pull` subcommands to `poe2-pob`."""

    @app.command("api-auth")
    def cmd_api_auth(
        status: bool = typer.Option(False, "--status", help="Show token source and expiry without logging in."),
        logout: bool = typer.Option(False, "--logout", help="Delete cached local PoB2 OAuth tokens."),
        no_browser: bool = typer.Option(False, "--no-browser", help="Print auth URL instead of opening browser."),
        timeout: int = typer.Option(120, "--timeout", help="Seconds to wait for OAuth callback."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """Authenticate with Path of Exile using PoB2's PKCE OAuth2 flow."""
        if logout:
            removed = clear_token_cache()
            if as_json:
                typer.echo(json.dumps({"cleared": removed, "cache_path": str(OAUTH_TOKEN_CACHE_PATH)}))
            else:
                msg = f"Cleared {OAUTH_TOKEN_CACHE_PATH}" if removed else "No cached token file to remove."
                console.print(f"[green]{msg}[/green]")
            return

        if status:
            info = format_token_status(resolve_tokens())
            if as_json:
                typer.echo(json.dumps(info, indent=2))
            elif not info["authenticated"]:
                console.print("[yellow]Not authenticated.[/yellow] Run `poe2-pob api-auth` to sign in.")
            else:
                state = "expired (refreshable)" if info["expired"] and info["has_refresh"] else (
                    "expired" if info["expired"] else "valid"
                )
                console.print(
                    f"[green]Authenticated[/green] via [bold]{info['source']}[/bold] "
                    f"({state}, expires={info['expires_at'] or 'unknown'}, refresh={info['has_refresh']})"
                )
            return

        tokens = obtain_tokens(login=True, no_browser=no_browser, timeout=timeout, console=console)
        info = format_token_status(tokens)
        if as_json:
            typer.echo(json.dumps(info, indent=2))
        else:
            console.print(f"[green]Authenticated and saved tokens to {OAUTH_TOKEN_CACHE_PATH}[/green]")

    @app.command("api-chars")
    def cmd_api_chars(
        league: str | None = typer.Option(None, "--league", help="Optional league name filter."),
        realm: str = typer.Option("poe2", "--realm", help="Realm code (default: poe2)."),
        login: bool = typer.Option(False, "--login", help="Run interactive PoB2 OAuth login first."),
        sync_pob_settings: bool = typer.Option(False, "--sync-pob-settings", help="Sync refreshed tokens to Settings.xml."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """List characters on your Path of Exile 2 account via PoB2 OAuth API."""
        tokens = obtain_tokens(login=login, console=console)
        try:
            with PoE2ApiClient(tokens, realm=realm, sync_pob_settings=sync_pob_settings) as client:
                chars = client.list_characters(league=league)
        except PoE2ApiError as exc:
            console.print(f"[red]{exc}[/red]")
            raise typer.Exit(code=1) from exc

        if as_json:
            typer.echo(json.dumps(chars, indent=2))
            return

        tbl = Table(title=f"PoE2 Account Characters ({len(chars)})")
        tbl.add_column("Name")
        tbl.add_column("Class")
        tbl.add_column("Level", justify="right")
        tbl.add_column("League")
        tbl.add_column("Realm")
        for c in chars:
            tbl.add_row(
                str(c.get("name") or "?"),
                str(c.get("class") or "?"),
                str(c.get("level") or "?"),
                str(c.get("league") or "?"),
                str(c.get("realm") or realm),
            )
        console.print(tbl)

    @app.command("api-pull")
    def cmd_api_pull(
        name: str | None = typer.Argument(None, help="Character name to pull (or use --all)."),
        all_chars: bool = typer.Option(False, "--all", help="Pull all characters on the account."),
        league: str | None = typer.Option(None, "--league", help="Filter characters by league when using --all."),
        out_dir: Path = typer.Option(BUILDS_POE2_ROOT / "_imported", "-o", "--out-dir", help="Output base directory."),
        json_only: bool = typer.Option(False, "--json-only", help="Save character.json only without PoB2 XML conversion."),
        calc: bool = typer.Option(False, "--calc", help="Run headless PoB2 calculation and save calc.json."),
        engine: str = typer.Option("auto", "--engine", help="Engine source: auto|live|snapshot|<snapshot_id>."),
        realm: str = typer.Option("poe2", "--realm", help="Realm code (default: poe2)."),
        delay: float = typer.Option(0.75, "--delay", help="Seconds to wait between character requests in --all mode."),
        login: bool = typer.Option(False, "--login", help="Run interactive PoB2 OAuth login first."),
        sync_pob_settings: bool = typer.Option(False, "--sync-pob-settings", help="Sync refreshed tokens to Settings.xml."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """Pull character(s) via PoB2 API -> character.json, pob.xml, and share-code.txt."""
        if not all_chars and not name:
            raise typer.BadParameter("Provide a character name or pass --all.")

        tokens = obtain_tokens(login=login, console=console)
        results: list[dict[str, Any]] = []
        try:
            with PoE2ApiClient(tokens, realm=realm, sync_pob_settings=sync_pob_settings) as client:
                if all_chars:
                    names = [str(c["name"]) for c in client.list_characters(league=league) if c.get("name")]
                else:
                    names = [name]  # type: ignore[list-item]

                for idx, char_name in enumerate(names):
                    if idx > 0 and delay > 0:
                        time.sleep(delay)
                    results.append(
                        pull_and_save_character(
                            client, char_name, out_dir, json_only=json_only, calc=calc, engine=engine
                        )
                    )
        except PoE2ApiError as exc:
            console.print(f"[red]{exc}[/red]")
            raise typer.Exit(code=1) from exc

        if as_json:
            typer.echo(json.dumps(results, indent=2))
            return

        for item in results:
            status_note = f"[yellow]XML skipped: {item['import_error']}[/yellow]" if item["import_error"] else "[green]OK[/green]"
            console.print(
                f"{status_note} {item['name']} (Lv {item['level']} {item['class']} - {item['league']}) -> {item['dir']}"
            )
            if item["calc"]:
                off = item["calc"].get("offence", {})
                defn = item["calc"].get("defence", {})
                console.print(
                    f"   CombinedDPS={off.get('CombinedDPS', 0)} | Life={defn.get('Life', 0)} | "
                    f"ES={defn.get('EnergyShield', 0)} | Spirit={defn.get('Spirit', 0)}"
                )
