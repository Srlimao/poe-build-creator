"""Standalone PoE2 Trade2 search & PoB2 upgrade finder script."""

from __future__ import annotations

import typer
from rich.console import Console

from poe2_vault.trade.commands import register_trade_commands

app = typer.Typer(
    name="trade_search.py",
    help="PoE2 Trade2 search, stat lookup, Currency Exchange rates, and PoB2 weighted upgrade finder.",
)
register_trade_commands(app, Console(), prefix="")

if __name__ == "__main__":
    app()
