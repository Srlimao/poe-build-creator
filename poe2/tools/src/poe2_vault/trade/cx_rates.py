"""Live PoE2 Currency Exchange rate fetching and Divine normalization."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Callable

from poe2_vault.paths import POB_SRC_ROOT

_CURRENCY_LUA_RE = re.compile(r'\["([^"]+)"\]\s*=\s*"([^"]+)"')
_GENERAL_CURRENCIES = {
    "Metadata/Items/Currency/CurrencyModValues",
    "Metadata/Items/Currency/CurrencyRerollRare",
}


def _load_currency_id_map() -> dict[str, str]:
    lua_path = POB_SRC_ROOT / "src" / "Data" / "CurrencyNames.lua"
    if not lua_path.is_file():
        return {}
    mapping: dict[str, str] = {}
    for meta_id, name in _CURRENCY_LUA_RE.findall(lua_path.read_text(encoding="utf-8", errors="replace")):
        mapping[name] = meta_id
    return mapping


def compute_cx_rates(static_data: dict[str, Any], cx_data: dict[str, Any]) -> dict[str, dict[str, float]]:
    """Compute `{league: {currency_short_id: divine_ratio}}` matching PoB2 TradeQuery.lua."""
    currency_id_map = _load_currency_id_map()
    currency_names: dict[str, str] = {}
    for entry in (static_data.get("result") or [{}])[0].get("entries") or []:
        cid = entry.get("id")
        text = entry.get("text")
        if cid and cid != "sep" and text in currency_id_map:
            currency_names[currency_id_map[text]] = str(cid)

    out: dict[str, dict[str, tuple[str, float, float]]] = {}
    for market in cx_data.get("markets") or []:
        league = str(market.get("league") or "")
        pair = market.get("market_pair") or []
        lowest = market.get("lowest_ratio") or {}
        stocks = market.get("highest_stock") or {}
        if not league or len(pair) != 2:
            continue
        from_id, to_id = str(pair[0]), str(pair[1])
        if from_id in _GENERAL_CURRENCIES and to_id != "Metadata/Items/Currency/CurrencyModValues":
            from_id, to_id = to_id, from_id
        from_short, to_short = currency_names.get(from_id), currency_names.get(to_id)
        if not from_short or to_id not in _GENERAL_CURRENCIES or not lowest.get(from_id):
            continue
        price = float(lowest[to_id]) / float(lowest[from_id])
        stock = float(stocks.get(from_id) or 0.0)
        league_map = out.setdefault(league, {})
        if from_short not in league_map or league_map[from_short][2] < stock:
            league_map[from_short] = (to_short, price, stock)  # type: ignore[arg-type]

    normalized: dict[str, dict[str, float]] = {}
    for league, entries in out.items():
        div_rates: dict[str, float] = {}
        for cur, (target_cur, price, _) in entries.items():
            if target_cur == "divine":
                div_rates[cur] = price
            elif target_cur in entries and entries[target_cur][0] == "divine":
                div_rates[cur] = entries[target_cur][1] * price
        if div_rates:
            div_rates["divine"] = 1.0
            normalized[league] = div_rates
    return normalized


def fetch_currency_rates(
    *,
    league: str,
    realm: str,
    host_url: str,
    cx_cache_path: Path,
    request_json: Callable[..., dict[str, Any]],
    force_refresh: bool = False,
) -> dict[str, float]:
    """Load cached or live PoE2 Currency Exchange ratios normalized to Divine Orbs."""
    if not force_refresh and cx_cache_path.is_file():
        if time.time() - cx_cache_path.stat().st_mtime < 3600:
            cached = json.loads(cx_cache_path.read_text(encoding="utf-8"))
            if isinstance(cached, dict) and league in cached:
                return {str(k): float(v) for k, v in cached[league].items()}

    static_data = request_json("GET", f"{host_url}/api/trade2/data/static", use_auth=False)
    hour_ts = ((int(time.time()) // 3600) - 1) * 3600
    cx_prefix = "https://web.poecdn.com/api/currency-exchange"
    cx_url = f"{cx_prefix}/{hour_ts}" if realm == "pc" else f"{cx_prefix}/{realm}/{hour_ts}"
    cx_data = request_json("GET", cx_url, use_auth=False)
    rates_by_league = compute_cx_rates(static_data, cx_data)
    cx_cache_path.parent.mkdir(parents=True, exist_ok=True)
    cx_cache_path.write_text(json.dumps(rates_by_league, indent=2), encoding="utf-8")
    return rates_by_league.get(league, {})
