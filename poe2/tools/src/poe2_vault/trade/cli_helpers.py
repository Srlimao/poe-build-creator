"""CLI formatting and query-building helpers for PoE2 Trade2 commands."""

from __future__ import annotations

from typing import Any

import typer
from rich.console import Console
from rich.table import Table

from poe2_vault.trade.item_parser import TradeListing


def parse_mod_spec(spec: str) -> dict[str, Any]:
    """Parse `<stat_id>[:min[:max]]` filter expressions."""
    parts = spec.split(":")
    trade_id = parts[0].strip()
    if not trade_id:
        raise typer.BadParameter(f"Invalid mod filter spec '{spec}'. Expected `<stat_id>[:min[:max]]`.")
    val_min = float(parts[1]) if len(parts) > 1 and parts[1].strip() else None
    val_max = float(parts[2]) if len(parts) > 2 and parts[2].strip() else None
    return {"tradeId": trade_id, "value": val_min, "max": val_max}


def build_direct_query(
    *,
    name: str | None,
    base_type: str | None,
    category: str | None,
    stats: list[str],
    status: str,
    max_price: float | None,
    currency: str | None,
) -> dict[str, Any]:
    """Build a direct Trade2 search payload from CLI flags."""
    and_filters: list[dict[str, Any]] = []
    for spec in stats:
        parsed = parse_mod_spec(spec)
        val: dict[str, float] = {}
        if parsed["value"] is not None:
            val["min"] = parsed["value"]
        if parsed["max"] is not None:
            val["max"] = parsed["max"]
        entry: dict[str, Any] = {"id": parsed["tradeId"]}
        if val:
            entry["value"] = val
        and_filters.append(entry)

    query: dict[str, Any] = {"status": {"option": status}, "stats": [{"type": "and", "filters": and_filters}]}
    if name:
        query["name"] = name
    if base_type:
        query["type"] = base_type
    filters: dict[str, Any] = {}
    if category:
        filters["type_filters"] = {"filters": {"category": {"option": category}}}
    if max_price is not None and max_price > 0:
        price_flt: dict[str, Any] = {"max": max_price}
        if currency:
            price_flt["option"] = currency
        filters["trade_filters"] = {"filters": {"price": price_flt}}
    if filters:
        query["filters"] = filters
    return {"query": query, "sort": {"price": "asc"}}


def fmt_price(amount: float | None, currency: str | None, divines: float | None = None) -> str:
    if amount is None or not currency:
        return "-"
    amt = int(amount) if float(amount).is_integer() else round(amount, 2)
    base = f"{amt} {currency}"
    return f"{base} ({divines:.2f}d)" if divines is not None and currency != "divine" else base


def print_scored_table(console: Console, scored: dict[str, Any], trade_url: str, total: int) -> None:
    tbl = Table(title=f"PoE2 Trade Upgrades — {scored['slot']} (matched {total})")
    for col in ("#", "Item", "Price", "Score %", "DPS %", "EHP %", "Score/Div", "Seller"):
        tbl.add_column(col, justify="right" if col in {"#", "Score %", "DPS %", "EHP %", "Score/Div"} else "left")
    for idx, row in enumerate(scored["results"], start=1):
        label = f"{row['name']} {row['type_line']}".strip()
        tbl.add_row(
            str(idx),
            label[:48],
            fmt_price(row["price_amount"], row["price_currency"], row["price_divines"]),
            f"{row['score_pct']:+.1f}%" if row["score_pct"] is not None else "n/a",
            f"{row['delta_dps_pct']:+.1f}%" if row["delta_dps_pct"] is not None else "n/a",
            f"{row['delta_ehp_pct']:+.1f}%" if row["delta_ehp_pct"] is not None else "n/a",
            f"{row['score_per_divine']:.1f}" if row["score_per_divine"] is not None else "-",
            row["seller"],
        )
    console.print(tbl)
    console.print(f"[cyan]Trade URL:[/cyan] {trade_url}")


def print_raw_table(console: Console, listings: list[TradeListing], trade_url: str, total: int) -> None:
    tbl = Table(title=f"PoE2 Trade Results ({len(listings)} shown / {total} matched)")
    for col in ("#", "Rarity", "Item", "Price", "Seller"):
        tbl.add_column(col, justify="right" if col == "#" else "left")
    for idx, item in enumerate(listings, start=1):
        label = f"{item.name} {item.type_line}".strip()
        tbl.add_row(str(idx), item.rarity, label[:52], fmt_price(item.price_amount, item.price_currency), item.seller)
    console.print(tbl)
    console.print(f"[cyan]Trade URL:[/cyan] {trade_url}")
