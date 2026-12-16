"""Tests for PoE2 Trade2 rate limiter, item parser, API client, and headless PoB2 query/scorer."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import httpx

from poe2_vault.paths import BUILDS_POE2_ROOT
from poe2_vault.pob.poe_api_auth import OAuthTokens
from poe2_vault.trade.client import PoE2TradeClient
from poe2_vault.trade.item_parser import TradeListing, decode_trade_url, encode_trade_url, trade_entry_to_listing
from poe2_vault.trade.pob_evaluator import generate_weighted_query, score_listings_for_build
from poe2_vault.trade.rate_limiter import TradeRateLimiter


def test_rate_limiter_parses_headers_and_respects_margin() -> None:
    now = {"t": 1000.0}
    sleeps: list[float] = []

    def clock() -> float:
        return now["t"]

    def fake_sleep(sec: float) -> None:
        sleeps.append(sec)
        now["t"] += sec

    limiter = TradeRateLimiter(limit_margin=1, clock=clock, sleep_fn=fake_sleep)
    limiter.update_from_headers(
        {
            "X-Rate-Limit-Policy": "trade-search-request-limit",
            "X-Rate-Limit-Rules": "Ip,Account",
            "X-Rate-Limit-Ip": "3:10:60",
            "X-Rate-Limit-Ip-State": "2:10:0",
            "X-Rate-Limit-Account": "6:10:60",
            "X-Rate-Limit-Account-State": "2:10:0",
        },
        "search",
    )
    # With limit=3 and margin=1, effective_limit=2; hits=2 triggers wait
    waited = limiter.wait_if_needed("search")
    assert waited > 0
    assert sleeps == [waited]

    limiter.update_from_headers({"Retry-After": "4"}, "search")
    assert limiter.next_request_time("search") >= now["t"] + 3.9


def test_trade_item_parser_and_url_roundtrip() -> None:
    entry = {
        "id": "listing-1",
        "listing": {
            "indexed": "2026-12-16T00:00:00Z",
            "price": {"type": "~price", "amount": 25, "currency": "exalted"},
            "account": {"name": "ExileTrader"},
            "whisper": "@ExileTrader Hi, I would like to buy your item",
        },
        "item": {
            "rarity": "Rare",
            "name": "Soul Keep",
            "typeLine": "Conqueror Plate",
            "ilvl": 82,
            "properties": [
                {"name": "Armour", "values": [["1200", 1]]},
                {"name": "Quality", "values": [["+20%", 1]]},
                {"name": "[Spirit|Spirit]", "values": [["30", 0]]},
                {"name": "Charm Slots", "values": [["2", 0]]},
            ],
            "requirements": [{"name": "Level", "values": [["75", 0]]}],
            "sockets": [{}, {}],
            "enchantMods": [{"description": "Allocates [Fast Acting Toxins]"}],
            "runeMods": [{"description": "+12% to [Fire Resistance|Fire] Resistance"}],
            "implicitMods": [{"description": "35% increased Stun Threshold"}],
            "explicitMods": [
                {"description": "+180 to maximum [Life|Life]", "flags": {"fractured": True}},
                {"description": "+42% to Fire Resistance", "flags": {"desecrated": True}},
            ],
            "corrupted": True,
            "sanctified": True,
            "pseudoMods": [{"description": "Sum: 142.5"}],
        },
    }
    parsed = trade_entry_to_listing(entry)
    assert parsed.weight == 142.5
    assert parsed.price_amount == 25.0
    assert parsed.price_currency == "exalted"
    assert "Spirit: 30" in parsed.item_string
    assert "Charm Slots: 2" in parsed.item_string
    assert "Quality: 20" in parsed.item_string
    assert "Sockets: S S" in parsed.item_string
    assert "Implicits: 3" in parsed.item_string
    assert "{enchant}Allocates Fast Acting Toxins" in parsed.item_string
    assert "{enchant}{rune}+12% to Fire Resistance" in parsed.item_string
    assert "{fractured}+180 to maximum Life" in parsed.item_string
    assert "{desecrated}+42% to Fire Resistance" in parsed.item_string
    assert "Corrupted" in parsed.item_string
    assert "Sanctified" in parsed.item_string

    query_payload = {
        "query": {
            "status": {"option": "available"},
            "stats": [{"type": "weight", "value": {"min": 12.5}, "filters": [{"id": "explicit.stat_1", "value": {"weight": 1.5}}]}],
        },
        "sort": {"statgroup.0": "desc"},
    }
    url = encode_trade_url(query_payload, "Dawn of the Hunt", realm="poe2")
    realm, league, decoded = decode_trade_url(url)
    assert realm == "poe2"
    assert league == "Dawn of the Hunt"
    assert decoded["sort"] == {"statgroup.0": "desc"}
    assert decoded["query"]["stats"][0]["value"]["min"] == 12.5


def test_trade_client_search_fetch_bisection_and_cx(tmp_path: Path) -> None:
    search_calls: list[float] = []
    fetch_calls = {"count": 0}
    sleeps: list[float] = []

    def _make_entry(eid: str, weight: float, amount: float, cur: str) -> dict[str, Any]:
        return {
            "id": eid,
            "listing": {"price": {"type": "~price", "amount": amount, "currency": cur}, "account": {"name": "Seller1"}, "whisper": "@Seller1"},
            "item": {
                "rarity": "Rare",
                "name": f"Ring {eid}",
                "typeLine": "Iron Ring",
                "ilvl": 80,
                "explicitMods": [{"description": "+60 to maximum Life"}],
                "pseudoMods": [{"description": f"Sum: {weight}"}],
            },
        }

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("User-Agent", "").startswith("Path of Building/")
        if request.url.path == "/api/trade2/search/poe2/Standard":
            assert request.headers.get("Authorization") == "Bearer trade-tok"
            body = json.loads(request.content.decode("utf-8"))
            min_w = float(body["query"]["stats"][0]["value"]["min"])
            search_calls.append(min_w)
            if len(search_calls) == 1:
                return httpx.Response(200, json={"id": "q-clipped", "total": 10000, "result": ["id1", "id2"]})
            return httpx.Response(200, json={"id": "q-narrow", "total": 25, "result": ["id3", "id4"]})

        if request.url.path.startswith("/api/trade2/fetch/"):
            fetch_calls["count"] += 1
            if fetch_calls["count"] == 1:
                return httpx.Response(200, json={"result": [_make_entry("id1", 100.0, 2, "divine"), _make_entry("id2", 90.0, 50, "exalted")]})
            if fetch_calls["count"] == 2:
                return httpx.Response(429, headers={"Retry-After": "1"}, text="rate limited")
            return httpx.Response(200, json={"result": [_make_entry("id3", 80.0, 1, "divine"), _make_entry("id4", 75.0, 50, "exalted")]})

        if request.url.path == "/api/trade2/data/static":
            return httpx.Response(
                200,
                json={"result": [{"entries": [{"id": "divine", "text": "Divine Orb"}, {"id": "exalted", "text": "Exalted Orb"}]}]},
            )
        if request.url.host == "web.poecdn.com":
            return httpx.Response(
                200,
                json={
                    "markets": [
                        {
                            "league": "Standard",
                            "market_pair": ["Metadata/Items/Currency/CurrencyAddModToRare", "Metadata/Items/Currency/CurrencyModValues"],
                            "lowest_ratio": {"Metadata/Items/Currency/CurrencyAddModToRare": 100, "Metadata/Items/Currency/CurrencyModValues": 1},
                            "highest_stock": {"Metadata/Items/Currency/CurrencyAddModToRare": 500},
                        }
                    ]
                },
            )
        return httpx.Response(404)

    tokens = OAuthTokens(access_token="trade-tok", refresh_token="ref-tok", token_expiry=int(time.time()) + 3600)
    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    limiter = TradeRateLimiter(limit_margin=1, sleep_fn=sleeps.append)

    with PoE2TradeClient(
        tokens=tokens,
        cache_path=tmp_path / "oauth.json",
        stats_cache_path=tmp_path / "stats.json",
        cx_cache_path=tmp_path / "cx.json",
        rate_limiter=limiter,
        http_client=http_client,
        sleep_fn=sleeps.append,
    ) as client:
        query_payload = {
            "query": {"status": {"option": "available"}, "stats": [{"type": "weight", "value": {"min": 20.0}, "filters": []}]},
            "sort": {"statgroup.0": "desc"},
        }
        res = client.search_and_fetch("Standard", query_payload, max_items=10, adjust_weights=True)
        assert res.query_id == "q-narrow"
        assert res.total == 25
        assert len(search_calls) == 2
        assert search_calls[1] == 60.0  # (100.0 + 20.0) / 2
        assert len(res.listings) == 2

        rates = client.get_currency_rates("Standard")
        assert rates["divine"] == 1.0
        assert rates["exalted"] == 0.01

    http_client.close()
    assert 2.0 in sleeps or 1.0 in sleeps


def test_headless_weighted_query_and_listing_scoring() -> None:
    xml_text = (BUILDS_POE2_ROOT / "_smoke-test" / "pob.xml").read_text(encoding="utf-8")
    gen = generate_weighted_query(xml_text, "Ring 1", build_name="SmokeTest", max_price=10, max_price_currency="divine")
    assert gen["filter_count"] > 0
    assert len(gen["top_weights"]) > 0
    url = encode_trade_url(gen["query_payload"], "Standard")
    assert url.startswith("https://www.pathofexile.com/trade2/search/poe2/Standard/")

    weak_ring = TradeListing(
        item_id="weak",
        name="",
        type_line="Iron Ring",
        rarity="NORMAL",
        price_amount=1.0,
        price_currency="exalted",
        price_type="~price",
        seller="Bob",
        whisper="@Bob",
        indexed="",
        weight=1.0,
        item_string="Rarity: NORMAL\nIron Ring\nItem Level: 80\nImplicits: 1\nAdds 1 to 4 Physical Damage to Attacks",
        raw={},
    )
    strong_ring = TradeListing(
        item_id="strong",
        name="Blood Loop",
        type_line="Iron Ring",
        rarity="RARE",
        price_amount=2.0,
        price_currency="divine",
        price_type="~price",
        seller="Alice",
        whisper="@Alice",
        indexed="",
        weight=100.0,
        item_string=(
            "Rarity: RARE\nBlood Loop\nIron Ring\nItem Level: 82\nImplicits: 1\n"
            "Adds 1 to 4 Physical Damage to Attacks\n"
            "+160 to maximum Life\n"
            "Adds 15 to 30 Physical Damage to Attacks\n"
            "+45% to Fire Resistance\n"
            "+40% to Cold Resistance\n"
            "+35 to Strength"
        ),
        raw={},
    )
    scored = score_listings_for_build(
        xml_text,
        "Ring 1",
        [weak_ring, strong_ring],
        build_name="SmokeTest",
        currency_rates={"divine": 1.0, "exalted": 0.01},
        sort_by="score",
    )
    results = scored["results"]
    assert len(results) == 2
    assert results[0]["item_id"] == "strong"
    assert results[0]["score_pct"] > results[1]["score_pct"]
    assert results[0]["delta_life"] > 0
    assert results[0]["price_divines"] == 2.0
    assert results[0]["score_per_divine"] is not None
