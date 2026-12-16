"""Tests for PoE2 Gear Mentor diagnostics, guardrails, store, scanner, and FastAPI routes."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from poe2_vault.paths import BUILDS_POE2_ROOT
from poe2_vault.mentor.diagnostics import (
    compute_character_diff,
    extract_character_snapshot,
    run_character_diagnostics,
)
from poe2_vault.mentor.guardrails import (
    evaluate_guardrails,
    filter_upgrade_candidates,
    price_within_budget,
    resolve_effective_weights,
)
from poe2_vault.mentor.models import GuardrailConfig, MentorConfig, SlotConfig, UpgradeAlert
from poe2_vault.mentor.scanner import MentorScanner
from poe2_vault.mentor.server import create_mentor_app
from poe2_vault.mentor.store import MentorStore
from poe2_vault.trade.client import TradeSearchResult
from poe2_vault.trade.item_parser import TradeListing


def test_diagnostics_and_unparsed_1_0_detection() -> None:
    char_payload = {
        "character": {
            "name": "SwordTest",
            "level": 52,
            "class": "Duelist2",
            "league": "Conquerors of Wraeclast",
            "equipment": [
                {"id": "w1", "inventoryId": "Weapon", "frameType": 2, "name": "Fate Edge", "typeLine": "Arming Longsword", "sockets": [{}], "socketedItems": []},
                {"id": "r1", "inventoryId": "Ring", "frameType": 2, "name": "Iron Band", "typeLine": "Topaz Ring", "sockets": [], "socketedItems": []},
            ],
            "skills": [{"typeLine": "Cyclone", "support": False, "socketedItems": []}],
            "passives": {"hashes": [47175]},
        }
    }
    pob_xml = (BUILDS_POE2_ROOT / "_smoke-test" / "pob.xml").read_text(encoding="utf-8")
    calc = {
        "offence": {"FullDPS": 0.0, "CombinedDPS": 0.0},
        "defence": {
            "FireResist": 45.0,
            "ColdResist": 75.0,
            "LightningResist": 30.0,
            "ChaosResist": -10.0,
            "SpiritUnreserved": -15.0,
            "Life": 900.0,
            "EnergyShield": 0.0,
        },
    }
    diags = run_character_diagnostics(char_payload, pob_xml, calc, fallback_reason="Auto-switched to EHP")
    ids = {d.id for d in diags}
    assert {"res_fire", "res_lightning", "res_chaos", "spirit_deficit", "low_pool", "empty_sockets", "unparsed_1_0", "zero_dps_fallback"} <= ids

    prev_snap = extract_character_snapshot(char_payload)
    char_payload["character"]["level"] = 53
    char_payload["character"]["equipment"][1]["id"] = "r2"
    char_payload["character"]["equipment"][1]["name"] = "Storm Band"
    cur_snap = extract_character_snapshot(char_payload)
    diff = compute_character_diff(prev_snap, cur_snap, "2026-12-16T00:00:00Z")
    assert diff is not None
    assert "Level 52 -> 53" in diff.changes
    assert any("Ring 1:" in c for c in diff.changes)


def test_guardrails_and_zero_dps_fallback() -> None:
    weights, reason = resolve_effective_weights({"offence": {"FullDPS": 0.0, "CombinedDPS": 0.0}}, ["FullDPS=1.0", "TotalEHP=0.5"], True)
    assert reason is not None
    assert [w["stat"] for w in weights] == ["TotalEHP"]

    weights2, reason2 = resolve_effective_weights({"offence": {"FullDPS": 0.0, "CombinedDPS": 0.0}}, ["FullDPS=1.0"], True)
    assert reason2 is not None
    assert [w["stat"] for w in weights2] == ["TotalEHP", "Life"]

    cx = {"divine": 1.0, "exalted": 0.004, "chaos": 0.04}
    assert price_within_budget(100, "exalted", 1, "divine", cx) is True
    assert price_within_budget(2, "divine", 100, "exalted", cx) is False

    base_metrics = {"FireResist": 75.0, "ColdResist": 75.0, "LightningResist": 75.0, "SpiritUnreserved": 10.0}
    drops_res = {"FireResist": 62.0, "ColdResist": 75.0, "LightningResist": 75.0, "SpiritUnreserved": 10.0}
    ok_rej, warns_rej, rej_reasons = evaluate_guardrails(base_metrics, drops_res, GuardrailConfig(protect_capped_resists="reject"))
    assert ok_rej is False
    assert warns_rej == []
    assert "Drops Fire Res" in rej_reasons[0]

    ok_warn, warns_only, _ = evaluate_guardrails(base_metrics, drops_res, GuardrailConfig(protect_capped_resists="warn"))
    assert ok_warn is True
    assert len(warns_only) == 1

    candidates = [
        {"item_id": "bad_res", "valid": True, "score_pct": 20.0, "price_amount": 5, "price_currency": "exalted", "metrics": drops_res},
        {"item_id": "over_budget", "valid": True, "score_pct": 25.0, "price_amount": 5, "price_currency": "divine", "metrics": base_metrics},
        {"item_id": "good", "valid": True, "score_pct": 12.0, "price_amount": 20, "price_currency": "exalted", "metrics": base_metrics},
    ]
    kept = filter_upgrade_candidates(
        candidates,
        base_metrics,
        min_gain_pct=5.0,
        max_price=50.0,
        max_currency="exalted",
        cx_rates=cx,
        guardrails=GuardrailConfig(),
    )
    assert [k["item_id"] for k in kept] == ["good"]


def test_store_persistence_dedup_and_query_cache(tmp_path: Path) -> None:
    state_path = tmp_path / "mentor.json"
    store = MentorStore(state_path=state_path)
    store.update_config({"character_name": "WillSwords", "league": "Conquerors of Wraeclast", "global_max_price": 25.0})

    alert = UpgradeAlert(
        item_id="itm-1",
        slot="Ring 1",
        name="Blood Loop",
        type_line="Iron Ring",
        rarity="RARE",
        price_amount=10,
        price_currency="exalted",
        score_pct=14.2,
        found_at="2026-12-16T00:00:00Z",
    )
    assert len(store.record_alerts([alert])) == 1
    assert len(store.record_alerts([alert])) == 0  # deduped

    store.set_cached_query("k1", {"query": {"test": 1}})
    store.dismiss_alert("itm-1")

    reloaded = MentorStore(state_path=state_path)
    assert reloaded.get_config().character_name == "WillSwords"
    assert reloaded.get_state_dict()["alerts"] == []
    assert len(reloaded.record_alerts([alert])) == 0  # still dismissed
    assert reloaded.get_cached_query("k1") == {"query": {"test": 1}}


def test_scanner_cycle_end_to_end_with_headless_pob2(tmp_path: Path) -> None:
    xml_text = (BUILDS_POE2_ROOT / "_smoke-test" / "pob.xml").read_text(encoding="utf-8")
    char_payload = {
        "character": {
            "name": "SmokeTitan",
            "class": "Titan",
            "league": "Standard",
            "level": 90,
            "equipment": [
                {"id": "eq-body", "inventoryId": "BodyArmour", "frameType": 3, "name": "Kaom's Heart", "typeLine": "Conqueror Plate"},
                {"id": "eq-ring1", "inventoryId": "Ring", "frameType": 2, "name": "Basic Ring", "typeLine": "Iron Ring"},
            ],
            "skills": [],
            "jewels": [],
            "passives": {"hashes": [47175, 38646, 23570]},
        }
    }

    strong_ring = TradeListing(
        item_id="upgrade-ring-1",
        name="Blood Loop",
        type_line="Iron Ring",
        rarity="RARE",
        price_amount=10.0,
        price_currency="exalted",
        price_type="~price",
        seller="Alice",
        whisper="@Alice Hi",
        indexed="",
        weight=100.0,
        item_string=(
            "Rarity: RARE\nBlood Loop\nIron Ring\nItem Level: 82\nImplicits: 1\n"
            "Adds 1 to 4 Physical Damage to Attacks\n"
            "+160 to maximum Life\nAdds 15 to 30 Physical Damage to Attacks\n"
            "+45% to Fire Resistance\n+45% to Lightning Resistance\n+35 to Strength"
        ),
        raw={},
    )

    search_calls: list[int] = []
    gen_calls: list[str] = []

    class _FakeApiClient:
        def __enter__(self) -> _FakeApiClient:
            return self

        def __exit__(self, *_: object) -> None:
            return None

        def get_character(self, name: str) -> dict[str, Any]:
            return char_payload

    class _FakeTradeClient:
        def __enter__(self) -> _FakeTradeClient:
            return self

        def __exit__(self, *_: object) -> None:
            return None

        def get_currency_rates(self, league: str) -> dict[str, float]:
            return {"divine": 1.0, "exalted": 0.004}

        def search_and_fetch(self, league: str, query_payload: dict[str, Any], *, max_items: int = 10, adjust_weights: bool = True) -> TradeSearchResult:
            search_calls.append(max_items)
            return TradeSearchResult(
                query_id="q1",
                total=50,
                complexity=20,
                league=league,
                realm="poe2",
                trade_url="https://www.pathofexile.com/trade2/search/poe2/Standard/q1",
                query_payload=query_payload,
                listings=[strong_ring],
            )

    def _fake_import(payload: dict[str, Any], name: str = "", calculate: bool = True) -> dict[str, Any]:
        return {
            "name": name,
            "xml": xml_text,
            "share_code": "code",
            "calc": {
                "class": "Warrior",
                "ascendancy": "Titan",
                "active_skill": "Rolling Slam",
                "offence": {"FullDPS": 1200.0, "CombinedDPS": 1200.0},
                "defence": {"Life": 2000.0, "TotalEHP": 4000.0, "FireResist": 75.0, "ColdResist": 75.0, "LightningResist": 75.0, "ChaosResist": 0.0, "SpiritUnreserved": 50.0},
            },
        }

    def _counting_query_gen(*args: Any, **kwargs: Any) -> dict[str, Any]:
        gen_calls.append(args[1])
        return {"slot": args[1], "query_payload": {"query": {"stats": [{"type": "weight", "value": {"min": 10}, "filters": []}]}, "sort": {"statgroup.0": "desc"}}, "top_weights": [], "filter_count": 1, "min_weight": 10}

    store = MentorStore(state_path=tmp_path / "mentor.json")
    store.update_config({
        "character_name": "SmokeTitan",
        "league": "Standard",
        "pages_per_slot": 2,
        "min_gain_pct": 1.0,
        "slots": {
            "Body Armour": SlotConfig(enabled=True, allow_replace_unique=False).model_dump(),
            "Ring 1": SlotConfig(enabled=True).model_dump(),
            **{s: SlotConfig(enabled=False).model_dump() for s in ("Weapon 1", "Weapon 2", "Helmet", "Gloves", "Boots", "Amulet", "Ring 2", "Belt")},
        },
    })
    scanner = MentorScanner(
        store,
        api_client_factory=lambda _: _FakeApiClient(),
        trade_client_factory=lambda _: _FakeTradeClient(),
        import_fn=_fake_import,
        query_gen_fn=_counting_query_gen,
    )
    sub_q = scanner.subscribe()
    try:
        res1 = scanner.run_cycle()
        assert res1["scanned_slots"] == 1  # Body Armour skipped (unique), Ring 1 scanned
        assert res1["new_alerts"] == 1
        assert search_calls == [20]  # 2 pages * 10 items
        assert gen_calls == ["Ring 1"]

        events1 = []
        while not sub_q.empty():
            events1.append(sub_q.get_nowait()["event"])
        assert "upgrade_alert" in events1

        # Second cycle reuses cached query and deduplicates already-seen alert
        res2 = scanner.run_cycle()
        assert res2["new_alerts"] == 0
        assert gen_calls == ["Ring 1"]  # query cache hit!
        assert store.get_state_dict()["slot_status"]["Body Armour"]["skipped_reason"] == "Unique slot locked"
    finally:
        scanner.unsubscribe(sub_q)
        scanner.shutdown()


def test_fastapi_routes_and_lan_urls(tmp_path: Path, monkeypatch: Any) -> None:
    monkeypatch.setattr("poe2_vault.mentor.server.detect_lan_ips", lambda: ["192.168.1.42"])
    store = MentorStore(state_path=tmp_path / "mentor.json")
    store.record_alerts([
        UpgradeAlert(item_id="a1", slot="Ring 1", name="Test Ring", type_line="Iron Ring", rarity="RARE", score_pct=9.5, found_at="2026-12-16T00:00:00Z")
    ])
    scanner = MentorScanner(store)
    app = create_mentor_app(store=store, scanner=scanner, host="0.0.0.0", port=8765)
    try:
        with TestClient(app) as client:
            assert client.get("/").status_code == 200
            assert client.get("/static/app.js").status_code == 200
            assert client.get("/static/render.js").status_code == 200

            st = client.get("/api/state").json()
            assert st["network"]["lan_urls"] == ["http://192.168.1.42:8765"]
            assert len(st["alerts"]) == 1

            cfg_resp = client.put("/api/config", json={"interval_minutes": 5, "global_max_price": 120}).json()
            assert cfg_resp["config"]["interval_minutes"] == 5
            assert cfg_resp["config"]["global_max_price"] == 120.0

            assert client.post("/api/timer/start?scan_now=false").json()["timer_running"] is True
            assert client.post("/api/timer/pause").json()["timer_running"] is False

            assert client.post("/api/alerts/a1/dismiss").json()["dismissed"] is True
            assert client.get("/api/state").json()["alerts"] == []
    finally:
        scanner.shutdown()
