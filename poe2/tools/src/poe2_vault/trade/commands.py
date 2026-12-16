"""CLI commands for PoE2 Trade2 search, upgrade generation, and PoB2 scoring."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.table import Table

from poe2_vault.pob.poe_api_auth import resolve_tokens
from poe2_vault.pob.source_loader import load_pob_source
from poe2_vault.trade.cli_helpers import build_direct_query, parse_mod_spec, print_raw_table, print_scored_table
from poe2_vault.trade.client import PoE2TradeClient, PoE2TradeError
from poe2_vault.trade.item_parser import encode_trade_url
from poe2_vault.trade.pob_evaluator import generate_weighted_query, parse_stat_weights, score_listings_for_build


def _build_client(no_auth: bool = False, realm: str = "poe2") -> PoE2TradeClient:
    tokens = None if no_auth else resolve_tokens()
    return PoE2TradeClient(tokens=tokens, realm=realm)


def register_trade_commands(app: typer.Typer, console: Console, *, prefix: str = "trade-") -> None:
    """Register PoE2 Trade2 subcommands on a Typer app."""

    @app.command(f"{prefix}leagues")
    def cmd_leagues(
        realm: str = typer.Option("poe2", "--realm", help="Realm code (default: poe2)."),
        no_auth: bool = typer.Option(False, "--no-auth", help="Skip OAuth Bearer header."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """List active PoE2 Trade leagues."""
        try:
            with _build_client(no_auth=no_auth, realm=realm) as client:
                leagues = client.list_leagues()
        except PoE2TradeError as exc:
            console.print(f"[red]{exc}[/red]")
            raise typer.Exit(code=1) from exc
        if as_json:
            typer.echo(json.dumps(leagues, indent=2))
            return
        tbl = Table(title=f"PoE2 Trade Leagues ({len(leagues)})")
        tbl.add_column("ID")
        tbl.add_column("Text")
        tbl.add_column("Realm")
        for lg in leagues:
            tbl.add_row(str(lg.get("id") or ""), str(lg.get("text") or ""), str(lg.get("realm") or ""))
        console.print(tbl)

    @app.command(f"{prefix}stats")
    def cmd_stats(
        query: str = typer.Argument(..., help="Search words (e.g. 'maximum life', 'spirit')."),
        category: str | None = typer.Option(None, "--category", help="Filter category: explicit|implicit|enchant|rune|pseudo."),
        limit: int = typer.Option(20, "--limit", help="Maximum matches to return."),
        refresh: bool = typer.Option(False, "--refresh", help="Force refresh cached Trade2 stat schema."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """Search Trade2 stat IDs for building `--require` / `--stat` filters."""
        try:
            with _build_client(no_auth=True) as client:
                hits = client.search_stats(query, category=category, limit=limit, force_refresh=refresh)
        except PoE2TradeError as exc:
            console.print(f"[red]{exc}[/red]")
            raise typer.Exit(code=1) from exc
        if as_json:
            typer.echo(json.dumps(hits, indent=2))
            return
        tbl = Table(title=f"Trade2 Stats Matching '{query}' ({len(hits)})")
        tbl.add_column("Category")
        tbl.add_column("ID")
        tbl.add_column("Text")
        for h in hits:
            tbl.add_row(h["category"], h["id"], h["text"])
        console.print(tbl)

    @app.command(f"{prefix}rates")
    def cmd_rates(
        league: str = typer.Option("Standard", "--league", help="League name."),
        refresh: bool = typer.Option(False, "--refresh", help="Bypass 1-hour Currency Exchange cache."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """Show live PoE2 Currency Exchange rates normalized to Divine Orbs."""
        try:
            with _build_client(no_auth=True) as client:
                rates = client.get_currency_rates(league, force_refresh=refresh)
        except PoE2TradeError as exc:
            console.print(f"[red]{exc}[/red]")
            raise typer.Exit(code=1) from exc
        if as_json:
            typer.echo(json.dumps(rates, indent=2))
            return
        tbl = Table(title=f"Currency Exchange Rates in Divine ({league})")
        tbl.add_column("Currency")
        tbl.add_column("Divine Value", justify="right")
        for cur, val in sorted(rates.items(), key=lambda kv: kv[1], reverse=True):
            tbl.add_row(cur, f"{val:.6f}")
        console.print(tbl)

    @app.command(f"{prefix}upgrade")
    def cmd_upgrade(
        source: str = typer.Argument(..., help="PoB2 .xml path, folder, build name, or share code."),
        slot: str = typer.Option(..., "--slot", help="Equipment slot (e.g. 'Weapon 1', 'Body Armour', 'Ring 1')."),
        league: str = typer.Option("Standard", "--league", help="Target Trade2 league."),
        stat: list[str] | None = typer.Option(None, "--stat", help="Weight spec like 'FullDPS=1.0' or 'TotalEHP=0.5'."),
        max_price: float | None = typer.Option(None, "--max-price", help="Maximum price filter."),
        currency: str | None = typer.Option(None, "--currency", help="Price currency id (divine|chaos|exalted)."),
        status: str = typer.Option("available", "--status", help="securable|available|onlineleague|online|any."),
        max_level: int | None = typer.Option(None, "--max-level", help="Maximum required level."),
        sockets: int | None = typer.Option(None, "--sockets", help="Minimum rune sockets."),
        corrupted: bool = typer.Option(True, "--corrupted/--no-corrupted", help="Include corrupted mods."),
        mirrored: bool = typer.Option(False, "--mirrored/--no-mirrored", help="Include mirrored items."),
        runes: bool = typer.Option(False, "--runes/--no-runes", help="Include rune mods in weights."),
        require: list[str] | None = typer.Option(None, "--require", help="Required stat `<tradeId>[:min]`."),
        block: list[str] | None = typer.Option(None, "--block", help="Blocked stat `<tradeId>[:min]`."),
        limit: int = typer.Option(10, "--limit", help="Max listings to fetch and score."),
        sort: str = typer.Option("score", "--sort", help="Rank by: score|value|dps|ehp|price."),
        adjust_weights: bool = typer.Option(True, "--adjust-weights/--no-adjust-weights", help="Bisect 10k-clipped searches."),
        query_only: bool = typer.Option(False, "--query-only", help="Generate query + trade URL without hitting Trade2 API."),
        no_auth: bool = typer.Option(False, "--no-auth", help="Skip OAuth Bearer header."),
        save: Path | None = typer.Option(None, "--save", help="Optional output JSON path."),
        engine: str = typer.Option("auto", "--engine", help="Headless PoB2 engine: auto|live|snapshot|<id>."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """Generate a PoB2 weighted upgrade query for `slot`, search Trade2, and rank upgrades."""
        xml_text, build_name = load_pob_source(source)
        weights = parse_stat_weights(stat)
        req_mods = [{"tradeId": p["tradeId"], "value": p["value"]} for p in (parse_mod_spec(s) for s in (require or []))]
        blk_mods = [{"tradeId": p["tradeId"], "value": p["value"]} for p in (parse_mod_spec(s) for s in (block or []))]

        gen = generate_weighted_query(
            xml_text, slot, build_name=build_name, stat_weights=weights, status=status, max_price=max_price,
            max_price_currency=currency, max_level=max_level, sockets=sockets, include_corrupted=corrupted,
            include_mirrored=mirrored, include_runes=runes, required_mods=req_mods, blocked_mods=blk_mods, engine=engine,
        )
        preview_url = encode_trade_url(gen["query_payload"], league)
        if query_only:
            out = {**gen, "league": league, "trade_url": preview_url}
            if save:
                save.write_text(json.dumps(out, indent=2), encoding="utf-8")
            typer.echo(json.dumps(out, indent=2) if as_json else f"Filters: {gen['filter_count']} | MinWeight: {gen['min_weight']}\nTrade URL: {preview_url}")
            return

        try:
            with _build_client(no_auth=no_auth) as client:
                search_res = client.search_and_fetch(league, gen["query_payload"], max_items=limit, adjust_weights=adjust_weights)
                rates = client.get_currency_rates(league)
        except PoE2TradeError as exc:
            console.print(f"[red]{exc}[/red]")
            raise typer.Exit(code=1) from exc

        scored = score_listings_for_build(xml_text, slot, search_res.listings, build_name=build_name, stat_weights=weights, currency_rates=rates, sort_by=sort, engine=engine)
        out = {"league": league, "query_id": search_res.query_id, "total": search_res.total, "trade_url": search_res.trade_url, **scored}
        if save:
            save.write_text(json.dumps(out, indent=2), encoding="utf-8")
        if as_json:
            typer.echo(json.dumps(out, indent=2))
            return
        print_scored_table(console, scored, search_res.trade_url, search_res.total)

    @app.command(f"{prefix}search")
    def cmd_search(
        league: str = typer.Option("Standard", "--league", help="Target Trade2 league."),
        name: str | None = typer.Option(None, "--name", help="Unique item name."),
        base_type: str | None = typer.Option(None, "--type", help="Item base type."),
        category: str | None = typer.Option(None, "--category", help="Trade2 category option (e.g. 'armour.chest')."),
        stat: list[str] | None = typer.Option(None, "--stat", help="Stat filter `<stat_id>[:min[:max]]`."),
        url: str | None = typer.Option(None, "--url", help="Trade2 search URL with b64+gzip query."),
        query_file: Path | None = typer.Option(None, "--query-file", help="Raw Trade2 JSON query file."),
        max_price: float | None = typer.Option(None, "--max-price", help="Maximum price."),
        currency: str | None = typer.Option(None, "--currency", help="Price currency id."),
        status: str = typer.Option("available", "--status", help="securable|available|onlineleague|online|any."),
        limit: int = typer.Option(10, "--limit", help="Maximum results to fetch."),
        build: str | None = typer.Option(None, "--build", help="Optional PoB2 build source to score listings."),
        slot: str | None = typer.Option(None, "--slot", help="Target PoB2 slot when `--build` is provided."),
        sort: str = typer.Option("score", "--sort", help="Score sort mode: score|value|dps|ehp|price."),
        no_auth: bool = typer.Option(False, "--no-auth", help="Skip OAuth Bearer header."),
        engine: str = typer.Option("auto", "--engine", help="Headless PoB2 engine: auto|live|snapshot|<id>."),
        as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
    ) -> None:
        """Search PoE2 Trade2 by filters, URL, or JSON query and optionally score via headless PoB2."""
        if build and not slot:
            raise typer.BadParameter("Provide `--slot` when scoring results with `--build`.")
        try:
            with _build_client(no_auth=no_auth) as client:
                if url:
                    res = client.search_by_url(url, max_items=limit)
                else:
                    payload = json.loads(query_file.read_text(encoding="utf-8")) if query_file else build_direct_query(
                        name=name, base_type=base_type, category=category, stats=stat or [], status=status, max_price=max_price, currency=currency
                    )
                    res = client.search_and_fetch(league, payload, max_items=limit)
                rates = client.get_currency_rates(res.league) if build else {}
        except PoE2TradeError as exc:
            console.print(f"[red]{exc}[/red]")
            raise typer.Exit(code=1) from exc

        if build and slot:
            xml_text, build_name = load_pob_source(build)
            scored = score_listings_for_build(xml_text, slot, res.listings, build_name=build_name, currency_rates=rates, sort_by=sort, engine=engine)
            out = {"league": res.league, "query_id": res.query_id, "total": res.total, "trade_url": res.trade_url, **scored}
            if as_json:
                typer.echo(json.dumps(out, indent=2))
            else:
                print_scored_table(console, scored, res.trade_url, res.total)
            return

        if as_json:
            typer.echo(json.dumps({"league": res.league, "query_id": res.query_id, "total": res.total, "trade_url": res.trade_url, "listings": [x.__dict__ for x in res.listings]}, indent=2, default=str))
            return
        print_raw_table(console, res.listings, res.trade_url, res.total)
