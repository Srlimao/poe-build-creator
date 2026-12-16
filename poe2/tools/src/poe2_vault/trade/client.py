"""GGG Path of Exile 2 Trade API client (`api/trade2/*` and live Currency Exchange rates)."""

from __future__ import annotations

import copy
import json
import time
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import httpx

from poe2_vault.paths import OAUTH_TOKEN_CACHE_PATH, TRADE2_CX_CACHE_PATH, TRADE2_STATS_CACHE_PATH
from poe2_vault.pob.poe_api_auth import OAuthTokens, get_pob2_user_agent, refresh_access_token, save_tokens_to_cache
from poe2_vault.trade.cx_rates import fetch_currency_rates
from poe2_vault.trade.item_parser import TradeListing, build_trade_url, decode_trade_url, trade_entry_to_listing
from poe2_vault.trade.rate_limiter import TradeRateLimiter


class PoE2TradeError(RuntimeError):
    """Error raised when a PoE2 Trade API request fails."""

    def __init__(self, message: str, status_code: int | None = None, error_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code


@dataclass
class TradeSearchResult:
    """Result bundle from a PoE2 Trade2 search + fetch operation."""

    query_id: str
    total: int
    complexity: int | None
    league: str
    realm: str
    trade_url: str
    query_payload: dict[str, Any]
    listings: list[TradeListing]


class PoE2TradeClient:
    """Authenticated (optional) client for `https://www.pathofexile.com/api/trade2/*`."""

    def __init__(
        self,
        tokens: OAuthTokens | None = None,
        realm: str = "poe2",
        host_url: str = "https://www.pathofexile.com",
        cache_path: Path = OAUTH_TOKEN_CACHE_PATH,
        stats_cache_path: Path = TRADE2_STATS_CACHE_PATH,
        cx_cache_path: Path = TRADE2_CX_CACHE_PATH,
        rate_limiter: TradeRateLimiter | None = None,
        http_client: httpx.Client | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.tokens = tokens
        self.realm = realm.strip().lower() or "poe2"
        self.host_url = host_url.rstrip("/")
        self._cache_path = cache_path
        self._stats_cache_path = stats_cache_path
        self._cx_cache_path = cx_cache_path
        self.rate_limiter = rate_limiter or TradeRateLimiter(sleep_fn=sleep_fn)
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(timeout=30.0)
        self._sleep = sleep_fn

    def __enter__(self) -> PoE2TradeClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _refresh_if_needed(self, force: bool = False) -> bool:
        if self.tokens is None:
            return False
        if not force and self.tokens.access_token and not self.tokens.is_expired():
            return False
        if not self.tokens.refresh_token:
            return False
        refreshed = refresh_access_token(self.tokens.refresh_token, client=self._client)
        self.tokens = refreshed
        save_tokens_to_cache(refreshed, cache_path=self._cache_path)
        return True

    def _request_json(
        self,
        method: str,
        url: str,
        *,
        policy: str | None = None,
        json_body: dict[str, Any] | None = None,
        use_auth: bool = True,
    ) -> dict[str, Any]:
        if use_auth:
            self._refresh_if_needed()
        user_agent = get_pob2_user_agent()
        refreshed = False
        rate_retries = 0

        while True:
            if policy:
                self.rate_limiter.wait_if_needed(policy)
                self.rate_limiter.record_request(policy)
            headers = {"User-Agent": user_agent, "Accept": "application/json"}
            if use_auth and self.tokens and self.tokens.access_token:
                headers["Authorization"] = f"Bearer {self.tokens.access_token}"
            resp = self._client.request(method, url, json=json_body, headers=headers)
            if policy:
                self.rate_limiter.update_from_headers(resp.headers, policy)

            if resp.status_code == 401 and use_auth and not refreshed and self._refresh_if_needed(force=True):
                refreshed = True
                continue

            if resp.status_code == 429 and rate_retries < 3:
                rate_retries += 1
                retry_hdr = resp.headers.get("Retry-After")
                retry_after = float(retry_hdr) if retry_hdr and retry_hdr.strip().isdigit() else 0.0
                self._sleep(max(min(2**rate_retries, 60), retry_after))
                continue

            payload = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else None
            if resp.status_code >= 400:
                err_obj = payload.get("error") if isinstance(payload, dict) else None
                if isinstance(err_obj, dict):
                    raise PoE2TradeError(
                        f"Trade2 API error {err_obj.get('code')}: {err_obj.get('message')}",
                        status_code=resp.status_code,
                        error_code=err_obj.get("code"),
                    )
                raise PoE2TradeError(f"Trade2 API HTTP {resp.status_code}: {resp.text[:200]}", status_code=resp.status_code)

            if not isinstance(payload, dict):
                raise PoE2TradeError(f"Unexpected non-object JSON response from {url}")
            return payload

    def list_leagues(self) -> list[dict[str, Any]]:
        data = self._request_json("GET", f"{self.host_url}/api/trade2/data/leagues")
        return [x for x in (data.get("result") or []) if isinstance(x, dict) and x.get("realm") == self.realm]

    def get_stats(self, force_refresh: bool = False, ttl_hours: int = 24) -> list[dict[str, Any]]:
        if not force_refresh and self._stats_cache_path.is_file():
            age_s = time.time() - self._stats_cache_path.stat().st_mtime
            if age_s < ttl_hours * 3600:
                cached = json.loads(self._stats_cache_path.read_text(encoding="utf-8"))
                if isinstance(cached, list):
                    return cached
        data = self._request_json("GET", f"{self.host_url}/api/trade2/data/stats", use_auth=False)
        groups = [g for g in (data.get("result") or []) if isinstance(g, dict)]
        self._stats_cache_path.parent.mkdir(parents=True, exist_ok=True)
        self._stats_cache_path.write_text(json.dumps(groups), encoding="utf-8")
        return groups

    def search_stats(self, query: str, category: str | None = None, limit: int = 20, force_refresh: bool = False) -> list[dict[str, Any]]:
        tokens = [t.lower() for t in query.split() if t.strip()]
        cat_filter = category.strip().lower() if category else None
        hits: list[dict[str, Any]] = []
        for group in self.get_stats(force_refresh=force_refresh):
            gid = str(group.get("id") or "")
            if cat_filter and gid.lower() != cat_filter:
                continue
            for entry in group.get("entries") or []:
                text = str(entry.get("text") or "")
                eid = str(entry.get("id") or "")
                hay = f"{text} {eid}".lower()
                if all(tok in hay for tok in tokens):
                    hits.append({"category": gid, "id": eid, "text": text, "type": entry.get("type")})
                    if len(hits) >= limit:
                        return hits
        return hits

    def search(self, league: str, query_payload: dict[str, Any]) -> dict[str, Any]:
        encoded_league = urllib.parse.quote(league, safe="-._~")
        prefix = "/api/trade2/search" if self.realm == "pc" else f"/api/trade2/search/{self.realm}"
        return self._request_json("POST", f"{self.host_url}{prefix}/{encoded_league}", policy="search", json_body=query_payload)

    def fetch(self, item_ids: list[str], query_id: str, max_items: int = 10) -> list[TradeListing]:
        listings: list[TradeListing] = []
        ids = item_ids[:max_items]
        for start in range(0, len(ids), 10):
            chunk = ",".join(ids[start : start + 10])
            url = f"{self.host_url}/api/trade2/fetch/{chunk}?query={urllib.parse.quote(query_id, safe='')}"
            data = self._request_json("GET", url, policy="fetch")
            for entry in data.get("result") or []:
                if isinstance(entry, dict):
                    listings.append(trade_entry_to_listing(entry))
        return listings

    def search_and_fetch(
        self,
        league: str,
        query_payload: dict[str, Any],
        *,
        max_items: int = 10,
        adjust_weights: bool = False,
        max_recursions: int = 5,
    ) -> TradeSearchResult:
        payload = copy.deepcopy(query_payload)
        stats = payload.get("query", {}).get("stats") or []
        can_adjust = adjust_weights and isinstance(stats, list) and stats and stats[0].get("type") == "weight"

        prev_id, prev_ids, prev_listings = "", [], []
        for _ in range(max_recursions if can_adjust else 1):
            resp = self.search(league, payload)
            qid = str(resp.get("id") or "")
            total = int(resp.get("total") or 0)
            result_ids = [str(x) for x in (resp.get("result") or [])]

            if not can_adjust or (max_items <= total < 10000):
                listings = self.fetch(result_ids, qid, max_items=max_items) if result_ids else []
                return TradeSearchResult(qid, total, resp.get("complexity"), league, self.realm, build_trade_url(league, qid, self.realm), payload, listings)

            min_val = float((stats[0].get("value") or {}).get("min") or 0.0)
            if total < max_items:
                if min_val <= 0.0:
                    listings = self.fetch(result_ids, qid, max_items=max_items) if result_ids else []
                    if prev_listings and len(listings) < max_items:
                        seen = {x.item_id for x in listings}
                        listings.extend(x for x in prev_listings if x.item_id not in seen)
                        listings = listings[:max_items]
                    return TradeSearchResult(qid, total, resp.get("complexity"), league, self.realm, build_trade_url(league, qid, self.realm), payload, listings)
                stats[0].setdefault("value", {})["min"] = round(min_val / 2.0, 2)
                continue

            # total >= 10000: fetch top batch and bisect min weight upward
            prev_id, prev_ids = qid, result_ids
            prev_listings = self.fetch(result_ids[:10], qid, max_items=10)
            if not prev_listings or prev_listings[0].weight <= min_val:
                return TradeSearchResult(qid, total, resp.get("complexity"), league, self.realm, build_trade_url(league, qid, self.realm), payload, prev_listings[:max_items])
            stats[0].setdefault("value", {})["min"] = round((prev_listings[0].weight + min_val) / 2.0, 2)

        # Max recursions reached: fetch final query and backfill from previous if clipped
        resp = self.search(league, payload)
        qid = str(resp.get("id") or prev_id)
        result_ids = [str(x) for x in (resp.get("result") or prev_ids)]
        listings = self.fetch(result_ids, qid, max_items=max_items) if result_ids else list(prev_listings[:max_items])
        return TradeSearchResult(qid, int(resp.get("total") or 0), resp.get("complexity"), league, self.realm, build_trade_url(league, qid, self.realm), payload, listings[:max_items])

    def search_by_url(self, url: str, *, max_items: int = 10) -> TradeSearchResult:
        realm, league, payload = decode_trade_url(url)
        prev_realm = self.realm
        self.realm = realm
        try:
            return self.search_and_fetch(league, payload, max_items=max_items, adjust_weights=False)
        finally:
            self.realm = prev_realm

    def get_currency_rates(self, league: str, *, force_refresh: bool = False) -> dict[str, float]:
        return fetch_currency_rates(
            league=league,
            realm=self.realm,
            host_url=self.host_url,
            cx_cache_path=self._cx_cache_path,
            request_json=self._request_json,
            force_refresh=force_refresh,
        )
