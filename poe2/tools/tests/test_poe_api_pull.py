"""Tests for PoB2 OAuth2 auth, PoE2 character API client, and headless character JSON import."""

from __future__ import annotations

import base64
import hashlib
import json
import time
import urllib.parse
from pathlib import Path
from typing import Any

import httpx

from poe2_vault.pob.api_commands import pull_and_save_character
from poe2_vault.pob.headless_runner import import_character_json
from poe2_vault.pob.inspector import inspect_pob_xml
from poe2_vault.pob.poe_api_auth import (
    OAuthTokens,
    build_authorize_url,
    clear_token_cache,
    generate_pkce_pair,
    load_tokens_from_pob2_settings,
    resolve_tokens,
    save_tokens_to_cache,
)
from poe2_vault.pob.poe_api_client import PoE2ApiClient
from poe2_vault.pob.share_code_codec import decode_share_code


def _sample_character_payload() -> dict[str, Any]:
    return {
        "character": {
            "id": "char-1",
            "name": "SmokeTitan",
            "class": "Titan",
            "league": "Standard",
            "level": 80,
            "equipment": [
                {
                    "id": "item-wep-1",
                    "inventoryId": "Weapon",
                    "frameType": 2,
                    "name": "Titan Breaker",
                    "typeLine": "Massive Greathammer",
                    "ilvl": 82,
                    "properties": [{"name": "Quality", "values": [["+20%", 1]]}],
                    "explicitMods": [
                        "160% increased Physical Damage",
                        "Adds 35 to 65 Physical Damage",
                    ],
                },
                {
                    "id": "item-body-1",
                    "inventoryId": "BodyArmour",
                    "frameType": 2,
                    "name": "Stone Bastion",
                    "typeLine": "Conqueror Plate",
                    "ilvl": 82,
                    "properties": [{"name": "Quality", "values": [["+20%", 1]]}],
                    "explicitMods": [
                        "+185 to maximum Life",
                        "100% increased Armour",
                        "+42% to Fire Resistance",
                    ],
                },
            ],
            "skills": [
                {
                    "typeLine": "Rolling Slam",
                    "support": False,
                    "properties": [
                        {"name": "Level", "values": [["20", 0]]},
                        {"name": "Quality", "values": [["+20%", 1]]},
                    ],
                    "socketedItems": [
                        {
                            "typeLine": "Heavy Swing",
                            "support": True,
                            "properties": [{"name": "Level", "values": [["1", 0]]}],
                        }
                    ],
                }
            ],
            "jewels": [],
            "passives": {
                "hashes": [47175, 38646, 23570, 41031, 54232, 44659],
                "specialisations": {},
                "skill_overrides": {},
                "jewel_data": {},
                "quest_stats": ["+30 to [Spirit|Spirit]"],
                "mastery_effects": {},
            },
        }
    }


def test_pkce_pair_and_authorize_url() -> None:
    verifier, challenge = generate_pkce_pair()
    expected = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")
    assert challenge == expected

    url = build_authorize_url("0123456789abcdef", challenge, 49082)
    parsed = urllib.parse.urlparse(url)
    qs = urllib.parse.parse_qs(parsed.query)
    assert parsed.scheme == "https"
    assert parsed.netloc == "www.pathofexile.com"
    assert parsed.path == "/oauth/authorize"
    assert qs["client_id"] == ["pob"]
    assert qs["response_type"] == ["code"]
    assert qs["code_challenge_method"] == ["S256"]
    assert qs["code_challenge"] == [challenge]
    assert qs["state"] == ["0123456789abcdef"]
    assert qs["redirect_uri"] == ["http://localhost:49082"]
    assert "account:characters" in qs["scope"][0]


def test_token_cache_and_pob2_settings_resolution(tmp_path: Path, monkeypatch: Any) -> None:
    monkeypatch.delenv("POE2_API_TOKEN", raising=False)
    settings_xml = tmp_path / "Settings.xml"
    settings_xml.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<PathOfBuilding2><Accounts lastToken="settings-tok" lastRefreshToken="settings-ref" tokenExpiry="1999999999"/></PathOfBuilding2>',
        encoding="utf-8",
    )
    cache_path = tmp_path / "cache.json"

    from_settings = load_tokens_from_pob2_settings(settings_xml)
    assert from_settings is not None
    assert from_settings.access_token == "settings-tok"
    assert from_settings.refresh_token == "settings-ref"

    resolved = resolve_tokens(cache_path=cache_path, settings_path=settings_xml)
    assert resolved is not None and resolved.access_token == "settings-tok"

    save_tokens_to_cache(OAuthTokens(access_token="cache-tok", refresh_token="cache-ref", token_expiry=1999999999), cache_path)
    resolved_cache = resolve_tokens(cache_path=cache_path, settings_path=settings_xml)
    assert resolved_cache is not None and resolved_cache.access_token == "cache-tok"

    monkeypatch.setenv("POE2_API_TOKEN", "env-tok")
    resolved_env = resolve_tokens(cache_path=cache_path, settings_path=settings_xml)
    assert resolved_env is not None and resolved_env.access_token == "env-tok"

    resolved_cli = resolve_tokens(explicit_token="cli-tok", cache_path=cache_path, settings_path=settings_xml)
    assert resolved_cli is not None and resolved_cli.access_token == "cli-tok"

    assert clear_token_cache(cache_path) is True
    assert clear_token_cache(cache_path) is False


def test_api_client_list_and_get_with_refresh_and_429(tmp_path: Path) -> None:
    calls: list[tuple[str, str]] = []
    sleeps: list[float] = []
    char_attempts = {"count": 0}
    sample = _sample_character_payload()

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url)))
        assert request.headers.get("User-Agent", "").startswith("Path of Building/")

        if request.url.path == "/oauth/token":
            return httpx.Response(
                200,
                json={"access_token": "fresh-tok", "refresh_token": "fresh-ref", "expires_in": 3600},
            )
        if request.url.path == "/character/poe2":
            assert request.headers.get("Authorization") == "Bearer fresh-tok"
            return httpx.Response(
                200,
                json={
                    "characters": [
                        {"name": "Alpha", "class": "Deadeye", "level": 75, "league": "Standard"},
                        {"name": "My Hero", "class": "Titan", "level": 80, "league": "Dawn of the Hunt"},
                    ]
                },
            )
        if request.url.raw_path == b"/character/poe2/My%20Hero":
            char_attempts["count"] += 1
            if char_attempts["count"] == 1:
                return httpx.Response(429, headers={"Retry-After": "2"}, text="rate limited")
            return httpx.Response(200, json=sample)
        return httpx.Response(404, text="not found")

    cache_path = tmp_path / "oauth_cache.json"
    expired_tokens = OAuthTokens(access_token="stale-tok", refresh_token="old-ref", token_expiry=int(time.time()) - 10)
    http_client = httpx.Client(transport=httpx.MockTransport(handler))

    with PoE2ApiClient(
        expired_tokens,
        cache_path=cache_path,
        http_client=http_client,
        sleep_fn=sleeps.append,
    ) as client:
        filtered = client.list_characters(league="dawn of the hunt")
        assert len(filtered) == 1
        assert filtered[0]["name"] == "My Hero"

        detail = client.get_character("My Hero")
        assert detail["character"]["name"] == "SmokeTitan"

    http_client.close()
    assert sleeps == [2.0]
    assert cache_path.is_file()
    saved = json.loads(cache_path.read_text(encoding="utf-8"))
    assert saved["access_token"] == "fresh-tok"


def test_headless_import_character_json_end_to_end() -> None:
    res = import_character_json(_sample_character_payload(), calculate=True)
    xml_text = res["xml"]
    assert "<PathOfBuilding2>" in xml_text
    assert decode_share_code(res["share_code"]) == xml_text

    info = inspect_pob_xml(xml_text, name=res["name"])
    assert int(info["build"]["level"]) == 80
    assert info["build"]["className"] == "Warrior"
    assert info["build"]["ascendClassName"] == "Titan"
    assert info["tree"]["node_count"] >= 6
    assert len(info["skills"]) >= 1
    assert len(info["items"]) >= 2

    calc = res["calc"]
    assert calc is not None
    assert calc["defence"]["Life"] > 0
    assert calc["defence"]["Armour"] > 0
    assert calc["offence"]["CombinedDPS"] > 0


def test_pull_and_save_character_writes_artifacts(tmp_path: Path) -> None:
    class _FakeClient:
        def get_character(self, name: str) -> dict[str, Any]:
            return _sample_character_payload()

    summary = pull_and_save_character(_FakeClient(), "SmokeTitan", tmp_path, calc=True)  # type: ignore[arg-type]
    assert summary["import_error"] is None
    out_dir = Path(summary["dir"])
    assert (out_dir / "character.json").is_file()
    assert (out_dir / "pob.xml").is_file()
    assert (out_dir / "share-code.txt").is_file()
    assert (out_dir / "calc.json").is_file()
