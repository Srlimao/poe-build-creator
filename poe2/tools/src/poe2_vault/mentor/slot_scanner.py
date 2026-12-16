"""Per-slot Trade2 query, headless PoB2 scoring, and alert emission helper."""

from __future__ import annotations

import hashlib
import json
import threading
from typing import Any, Callable

from poe2_vault.mentor.guardrails import filter_upgrade_candidates
from poe2_vault.mentor.models import MentorConfig, SlotConfig, SlotStatus, UpgradeAlert
from poe2_vault.mentor.store import MentorStore, utc_now_iso
from poe2_vault.trade.item_parser import encode_trade_url


def query_cache_key(
    fingerprint: str,
    slot: str,
    weights: list[dict[str, Any]],
    max_price: float | None,
    currency: str | None,
    cfg: MentorConfig,
) -> str:
    raw = json.dumps(
        {
            "fp": fingerprint,
            "slot": slot,
            "w": weights,
            "mp": max_price,
            "cur": currency,
            "st": cfg.status,
            "corr": cfg.include_corrupted,
            "mir": cfg.include_mirrored,
        },
        sort_keys=True,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def scan_single_slot(
    *,
    slot_name: str,
    cfg: MentorConfig,
    fingerprint: str,
    snapshot_level: int,
    xml_text: str,
    weights: list[dict[str, Any]],
    cx_rates: dict[str, float],
    cur_status: SlotStatus,
    only_slot: str | None,
    store: MentorStore,
    trade_client: Any,
    lua_lock: threading.Lock,
    query_gen_fn: Callable[..., dict[str, Any]],
    score_fn: Callable[..., dict[str, Any]],
    set_step: Callable[[str], None],
    emit: Callable[[str, dict[str, Any]], None],
) -> tuple[bool, int]:
    """Scan one equipment slot and return `(was_scanned, new_alert_count)`."""
    slot_cfg = cfg.slots.get(slot_name, SlotConfig())
    if cur_status.is_unique and not slot_cfg.allow_replace_unique and only_slot is None:
        cur_status.skipped_reason = "Unique slot locked"
        store.update_slot_status(cur_status)
        emit("slot_updated", cur_status.model_dump())
        return False, 0

    max_price = slot_cfg.max_price if slot_cfg.max_price is not None else cfg.global_max_price
    currency = slot_cfg.currency or cfg.global_currency
    cache_key = query_cache_key(fingerprint, slot_name, weights, max_price, currency, cfg)
    cached_q = store.get_cached_query(cache_key)
    if cached_q is None:
        set_step(f"Generating PoB2 weights for {slot_name}...")
        with lua_lock:
            gen = query_gen_fn(
                xml_text,
                slot_name,
                build_name=cfg.character_name,
                stat_weights=weights,
                status=cfg.status,
                max_price=max_price,
                max_price_currency=currency,
                max_level=snapshot_level,
                include_corrupted=cfg.include_corrupted,
                include_mirrored=cfg.include_mirrored,
            )
        cached_q = gen["query_payload"]
        store.set_cached_query(cache_key, cached_q)

    max_items = cfg.pages_per_slot * 10
    set_step(f"Searching Trade2 ({slot_name}, {max_items} items)...")
    search_res = trade_client.search_and_fetch(cfg.league, cached_q, max_items=max_items, adjust_weights=True)
    trade_url = search_res.trade_url or encode_trade_url(cached_q, cfg.league, realm=cfg.realm)
    if not search_res.listings:
        cur_status.skipped_reason = None
        cur_status.last_scanned_at = utc_now_iso()
        cur_status.matched_total = search_res.total
        cur_status.best_score_pct = None
        cur_status.trade_url = trade_url
        store.update_slot_status(cur_status)
        emit("slot_updated", cur_status.model_dump())
        return True, 0

    set_step(f"Scoring {len(search_res.listings)} listings for {slot_name}...")
    with lua_lock:
        scored = score_fn(
            xml_text,
            slot_name,
            search_res.listings,
            build_name=cfg.character_name,
            stat_weights=weights,
            currency_rates=cx_rates,
            sort_by=cfg.sort_by,
        )
    passing = filter_upgrade_candidates(
        scored["results"],
        scored["base"],
        min_gain_pct=cfg.min_gain_pct,
        max_price=max_price,
        max_currency=currency,
        cx_rates=cx_rates,
        guardrails=cfg.guardrails,
    )
    best_pct = max((float(r["score_pct"]) for r in scored["results"] if r.get("valid") and r.get("score_pct") is not None), default=None)
    cur_status.skipped_reason = None
    cur_status.last_scanned_at = utc_now_iso()
    cur_status.matched_total = search_res.total
    cur_status.best_score_pct = best_pct
    cur_status.trade_url = trade_url
    store.update_slot_status(cur_status)
    emit("slot_updated", cur_status.model_dump())

    now_iso = utc_now_iso()
    alerts = [
        UpgradeAlert(
            item_id=str(r["item_id"]),
            slot=slot_name,
            name=str(r.get("name") or ""),
            type_line=str(r.get("type_line") or ""),
            rarity=str(r.get("rarity") or "RARE"),
            price_amount=r.get("price_amount"),
            price_currency=r.get("price_currency"),
            price_divines=r.get("price_divines"),
            score_pct=float(r["score_pct"]),
            score_per_divine=r.get("score_per_divine"),
            delta_dps_pct=float(r.get("delta_dps_pct") or 0.0),
            delta_ehp_pct=float(r.get("delta_ehp_pct") or 0.0),
            delta_life=float(r.get("delta_life") or 0.0),
            seller=str(r.get("seller") or ""),
            whisper=str(r.get("whisper") or ""),
            trade_url=trade_url,
            item_string=str(r.get("item_string") or ""),
            warnings=list(r.get("warnings") or []),
            found_at=now_iso,
        )
        for r in passing
    ]
    new_alerts = store.record_alerts(alerts)
    for alert in new_alerts:
        emit("upgrade_alert", alert.model_dump())
    return True, len(new_alerts)
