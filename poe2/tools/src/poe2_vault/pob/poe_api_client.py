"""GGG Path of Exile 2 OAuth2 character API client matching PoEAPI.lua."""

from __future__ import annotations

import time
import urllib.parse
from pathlib import Path
from typing import Any, Callable

import httpx

from poe2_vault.paths import OAUTH_TOKEN_CACHE_PATH
from poe2_vault.pob.poe_api_auth import (
    OAuthTokens,
    get_pob2_user_agent,
    refresh_access_token,
    save_tokens_to_cache,
    sync_tokens_to_pob2_settings,
)


class PoE2ApiError(RuntimeError):
    """Error returned by the Path of Exile 2 OAuth character API."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def _parse_retry_after(header_value: str | None) -> float:
    if not header_value:
        return 5.0
    try:
        parsed = float(header_value.strip())
    except ValueError:
        return 5.0
    return max(1.0, min(60.0, parsed))


class PoE2ApiClient:
    """Thin client for `https://api.pathofexile.com/character/poe2` with token refresh & 429 retry."""

    def __init__(
        self,
        tokens: OAuthTokens,
        realm: str = "poe2",
        base_url: str = "https://api.pathofexile.com",
        cache_path: Path = OAUTH_TOKEN_CACHE_PATH,
        sync_pob_settings: bool = False,
        http_client: httpx.Client | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.tokens = tokens
        self.realm = realm.strip().lower() or "poe2"
        self.base_url = base_url.rstrip("/")
        self._cache_path = cache_path
        self._sync_pob_settings = sync_pob_settings
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(timeout=30.0)
        self._sleep = sleep_fn

    def __enter__(self) -> PoE2ApiClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _realm_prefix(self) -> str:
        return "/character" if self.realm == "pc" else f"/character/{self.realm}"

    def _refresh_tokens(self) -> None:
        if not self.tokens.refresh_token:
            raise PoE2ApiError(
                "Auth token expired and no refresh token is available. Run `poe2-pob api-auth` to sign in.",
                status_code=401,
            )
        refreshed = refresh_access_token(self.tokens.refresh_token, client=self._client)
        self.tokens = refreshed
        save_tokens_to_cache(refreshed, cache_path=self._cache_path)
        if self._sync_pob_settings:
            sync_tokens_to_pob2_settings(refreshed)

    def _request_json(self, endpoint: str) -> dict[str, Any]:
        if not self.tokens.access_token or self.tokens.is_expired():
            self._refresh_tokens()

        url = f"{self.base_url}{endpoint}"
        user_agent = get_pob2_user_agent()
        refreshed = False
        rate_retries = 0

        while True:
            headers = {
                "Authorization": f"Bearer {self.tokens.access_token}",
                "User-Agent": user_agent,
                "Accept": "application/json",
            }
            resp = self._client.get(url, headers=headers)

            if resp.status_code == 401 and not refreshed and self.tokens.refresh_token:
                self._refresh_tokens()
                refreshed = True
                continue

            if resp.status_code == 429 and rate_retries < 2:
                wait = _parse_retry_after(resp.headers.get("Retry-After"))
                self._sleep(wait)
                rate_retries += 1
                continue

            if resp.status_code >= 400:
                hint = " Run `poe2-pob api-auth` to re-authenticate." if resp.status_code in (401, 403) else ""
                detail = resp.text.strip()[:200]
                msg = f"PoE2 API request failed ({resp.status_code}) for {endpoint}: {detail}.{hint}".strip()
                raise PoE2ApiError(msg, status_code=resp.status_code)

            data = resp.json()
            if not isinstance(data, dict):
                raise PoE2ApiError(f"Unexpected non-object JSON response from {endpoint}")
            return data

    def list_characters(self, league: str | None = None) -> list[dict[str, Any]]:
        """List characters on the authenticated account (optionally filtered by league)."""
        payload = self._request_json(self._realm_prefix())
        chars = payload.get("characters")
        if not isinstance(chars, list):
            raise PoE2ApiError("Character list response missing 'characters' array.")
        result = [c for c in chars if isinstance(c, dict)]
        if league:
            needle = league.strip().lower()
            result = [c for c in result if str(c.get("league") or "").lower() == needle]
        result.sort(key=lambda c: (str(c.get("league") or ""), -(int(c.get("level") or 0)), str(c.get("name") or "").lower()))
        return result

    def get_character(self, name: str) -> dict[str, Any]:
        """Fetch full character payload (equipment, skills, passives, jewels) for `name`."""
        encoded_name = urllib.parse.quote(name, safe="")
        endpoint = f"{self._realm_prefix()}/{encoded_name}"
        payload = self._request_json(endpoint)
        if isinstance(payload.get("character"), dict):
            return payload
        if "equipment" in payload or "passives" in payload:
            return {"character": payload}
        raise PoE2ApiError(f"Unexpected character payload from {endpoint}: missing 'character' object.")
