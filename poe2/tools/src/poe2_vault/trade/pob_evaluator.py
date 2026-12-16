"""Headless PoB2 TradeQueryGenerator & listing upgrade evaluator."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from poe2_vault.pob.engine_snapshot import resolve_engine_root
from poe2_vault.pob.headless_runner import _get_runtime
from poe2_vault.trade.item_parser import TradeListing
from poe2_vault.trade.pob_lua_scripts import LUA_GENERATE_QUERY_FN, LUA_SCORE_LISTINGS_FN

TRADE_STATUS_TO_INDEX = {
    "securable": 1,
    "available": 2,
    "onlineleague": 3,
    "online": 4,
    "any": 5,
}

DEFAULT_STAT_WEIGHTS = [
    {"stat": "FullDPS", "label": "Full DPS", "weightMult": 1.0},
    {"stat": "TotalEHP", "label": "Effective Hit Pool", "weightMult": 0.5},
]


def parse_stat_weights(specs: list[str] | None) -> list[dict[str, Any]]:
    """Parse `--stat` specs like `CombinedDPS=1.0` or `Life=0.3` into PoB2 powerStatList entries."""
    if not specs:
        return [dict(w) for w in DEFAULT_STAT_WEIGHTS]
    weights: list[dict[str, Any]] = []
    for raw in specs:
        text = raw.strip()
        if not text:
            continue
        if "=" in text:
            stat_name, mult_str = text.split("=", 1)
            mult = float(mult_str.strip())
        else:
            stat_name, mult = text, 1.0
        stat_clean = stat_name.strip()
        weights.append({"stat": stat_clean, "label": stat_clean, "weightMult": mult})
    return weights or [dict(w) for w in DEFAULT_STAT_WEIGHTS]


def generate_weighted_query(
    xml_text: str,
    slot_name: str,
    *,
    build_name: str = "Build",
    stat_weights: list[dict[str, Any]] | None = None,
    status: str = "available",
    max_price: float | None = None,
    max_price_currency: str | None = None,
    max_level: int | None = None,
    sockets: int | None = None,
    include_corrupted: bool = True,
    include_mirrored: bool = False,
    include_runes: bool = False,
    required_mods: list[dict[str, Any]] | None = None,
    blocked_mods: list[dict[str, Any]] | None = None,
    jewel_type: str = "Base",
    pob_src: Path | None = None,
    engine: str = "auto",
) -> dict[str, Any]:
    """Use PoB2's TradeQueryGenerator in headless LuaJIT to generate a weighted Trade2 query."""
    status_key = status.strip().lower()
    if status_key not in TRADE_STATUS_TO_INDEX:
        raise ValueError(f"Unsupported trade status '{status}'. Expected one of: {', '.join(TRADE_STATUS_TO_INDEX)}")

    weights = stat_weights or [dict(w) for w in DEFAULT_STAT_WEIGHTS]
    opts_payload = {
        "tradeTypeIndex": TRADE_STATUS_TO_INDEX[status_key],
        "statWeights": weights,
        "maxPrice": max_price,
        "maxPriceType": max_price_currency,
        "maxLevel": max_level,
        "sockets": sockets,
        "includeCorrupted": include_corrupted,
        "includeMirrored": include_mirrored,
        "includeRunes": include_runes,
        "jewelType": jewel_type,
        "requiredMods": required_mods or [],
        "blockedMods": blocked_mods or [],
    }

    resolved_src = pob_src if pob_src is not None else resolve_engine_root(engine)
    src_dir = (resolved_src / "src").resolve()
    prev_cwd = Path.cwd()
    lua = _get_runtime(resolved_src, engine=engine)
    os.chdir(src_dir)
    try:
        fn = lua.eval(LUA_GENERATE_QUERY_FN)
        raw_out = fn(xml_text, build_name, slot_name, json.dumps(opts_payload))
    finally:
        os.chdir(prev_cwd)

    decoded = json.loads(str(raw_out))
    query_table = decoded["query"]
    weight_group = (query_table.get("stats") or [{}])[0]
    return {
        "slot": slot_name,
        "query_payload": {"query": query_table, "sort": {"statgroup.0": "desc"}},
        "top_weights": decoded.get("top_weights") or [],
        "filter_count": len(weight_group.get("filters") or []),
        "min_weight": (weight_group.get("value") or {}).get("min"),
    }


def _pct_delta(new_val: float, base_val: float) -> float:
    if base_val == 0:
        return 0.0
    return round(((new_val - base_val) / abs(base_val)) * 100.0, 2)


def score_listings_for_build(
    xml_text: str,
    slot_name: str,
    listings: list[TradeListing],
    *,
    build_name: str = "Build",
    stat_weights: list[dict[str, Any]] | None = None,
    currency_rates: dict[str, float] | None = None,
    sort_by: str = "score",
    pob_src: Path | None = None,
    engine: str = "auto",
) -> dict[str, Any]:
    """Evaluate Trade2 listings inside headless PoB2 for a slot and rank upgrades."""
    weights = stat_weights or [dict(w) for w in DEFAULT_STAT_WEIGHTS]
    resolved_src = pob_src if pob_src is not None else resolve_engine_root(engine)
    src_dir = (resolved_src / "src").resolve()
    prev_cwd = Path.cwd()
    lua = _get_runtime(resolved_src, engine=engine)
    os.chdir(src_dir)
    try:
        fn = lua.eval(LUA_SCORE_LISTINGS_FN)
        raw_out = fn(xml_text, build_name, slot_name, json.dumps([x.item_string for x in listings]), json.dumps(weights))
    finally:
        os.chdir(prev_cwd)

    decoded = json.loads(str(raw_out))
    base = decoded["base"]
    rates = currency_rates or {}
    results: list[dict[str, Any]] = []
    for listing, eval_entry in zip(listings, decoded["scores"]):
        price_div: float | None = None
        if listing.price_amount is not None and listing.price_currency:
            rate = rates.get(listing.price_currency)
            if rate is not None:
                price_div = round(listing.price_amount * rate, 4)

        score_pct = round(float(eval_entry.get("score_pct") or 0.0), 2) if eval_entry.get("valid") else None
        score_per_div = round(score_pct / price_div, 2) if (score_pct is not None and price_div and price_div > 0) else None
        metrics = eval_entry.get("metrics") or {}
        results.append({
            "item_id": listing.item_id,
            "name": listing.name,
            "type_line": listing.type_line,
            "rarity": listing.rarity,
            "price_amount": listing.price_amount,
            "price_currency": listing.price_currency,
            "price_divines": price_div,
            "seller": listing.seller,
            "whisper": listing.whisper,
            "valid": bool(eval_entry.get("valid")),
            "score_pct": score_pct,
            "score_per_divine": score_per_div,
            "delta_dps_pct": _pct_delta(float(metrics.get("CombinedDPS", 0.0)), float(base.get("CombinedDPS", 0.0))) if eval_entry.get("valid") else None,
            "delta_ehp_pct": _pct_delta(float(metrics.get("TotalEHP", 0.0)), float(base.get("TotalEHP", 0.0))) if eval_entry.get("valid") else None,
            "delta_life": round(float(metrics.get("Life", 0.0)) - float(base.get("Life", 0.0)), 1) if eval_entry.get("valid") else None,
            "item_string": listing.item_string,
            "indexed": listing.indexed,
            "price_type": listing.price_type,
            "metrics": metrics,
        })

    sort_key = sort_by.strip().lower()
    if sort_key == "value":
        results.sort(key=lambda r: (r["score_per_divine"] is not None, r["score_per_divine"] or -1e9), reverse=True)
    elif sort_key == "dps":
        results.sort(key=lambda r: (r["delta_dps_pct"] is not None, r["delta_dps_pct"] or -1e9), reverse=True)
    elif sort_key == "ehp":
        results.sort(key=lambda r: (r["delta_ehp_pct"] is not None, r["delta_ehp_pct"] or -1e9), reverse=True)
    elif sort_key == "price":
        results.sort(key=lambda r: (r["price_divines"] is None, r["price_divines"] or 1e9))
    else:
        results.sort(key=lambda r: (r["score_pct"] is not None, r["score_pct"] or -1e9), reverse=True)

    return {"slot": slot_name, "base": base, "results": results}
