"""Background Mentor timer, 2-page Trade2 slot scanner, and SSE broadcaster."""

from __future__ import annotations

import queue
import threading
import time
from typing import Any, Callable

from poe2_vault.mentor.diagnostics import (
    build_character_fingerprint,
    build_slot_statuses,
    compute_character_diff,
    extract_character_snapshot,
    run_character_diagnostics,
)
from poe2_vault.mentor.guardrails import resolve_effective_weights
from poe2_vault.mentor.models import DEFAULT_SCAN_SLOTS, SlotConfig, SlotStatus
from poe2_vault.mentor.slot_scanner import scan_single_slot
from poe2_vault.mentor.store import MentorStore, utc_now_iso
from poe2_vault.pob.headless_runner import import_character_json
from poe2_vault.pob.poe_api_auth import resolve_tokens
from poe2_vault.pob.poe_api_client import PoE2ApiClient
from poe2_vault.trade.client import PoE2TradeClient
from poe2_vault.trade.pob_evaluator import generate_weighted_query, score_listings_for_build


def _default_api_factory(realm: str) -> PoE2ApiClient:
    tokens = resolve_tokens()
    if tokens is None:
        raise RuntimeError("No PoB2 OAuth token found. Run `poe2-pob api-auth` first.")
    return PoE2ApiClient(tokens, realm=realm)


def _default_trade_factory(realm: str) -> PoE2TradeClient:
    return PoE2TradeClient(tokens=resolve_tokens(), realm=realm)


class MentorScanner:
    """Runs timed or manual character-pull -> Trade2-search -> PoB2-score cycles."""

    def __init__(
        self,
        store: MentorStore,
        *,
        api_client_factory: Callable[[str], Any] = _default_api_factory,
        trade_client_factory: Callable[[str], Any] = _default_trade_factory,
        import_fn: Callable[..., dict[str, Any]] = import_character_json,
        query_gen_fn: Callable[..., dict[str, Any]] = generate_weighted_query,
        score_fn: Callable[..., dict[str, Any]] = score_listings_for_build,
    ) -> None:
        self.store = store
        self._api_factory = api_client_factory
        self._trade_factory = trade_client_factory
        self._import_fn = import_fn
        self._query_gen_fn = query_gen_fn
        self._score_fn = score_fn

        self._lua_lock = threading.Lock()
        self._scan_lock = threading.Lock()
        self._sub_lock = threading.Lock()
        self._subscribers: list[queue.Queue[dict[str, Any]]] = []

        self._stop_event = threading.Event()
        self._wake_event = threading.Event()
        self._timer_running = False
        self._scanning = False
        self._current_step = "Idle"
        self._next_scan_at: float | None = None
        self._pending_slot: str | None = None
        self._manual_trigger = False
        self._thread = threading.Thread(target=self._loop, daemon=True, name="mentor-scanner")
        self._thread.start()

    def subscribe(self) -> queue.Queue[dict[str, Any]]:
        q: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=100)
        with self._sub_lock:
            self._subscribers.append(q)
        return q

    def unsubscribe(self, q: queue.Queue[dict[str, Any]]) -> None:
        with self._sub_lock:
            self._subscribers = [s for s in self._subscribers if s is not q]

    def _emit(self, event_type: str, data: dict[str, Any]) -> None:
        msg = {"event": event_type, "data": data}
        with self._sub_lock:
            subs = list(self._subscribers)
        for q in subs:
            try:
                q.put_nowait(msg)
            except queue.Full:
                pass

    def _log(self, level: str, message: str) -> None:
        entry = self.store.add_log(level, message)
        self._emit("log", entry.model_dump())

    def get_runtime_status(self) -> dict[str, Any]:
        return {
            "timer_running": self._timer_running,
            "scanning": self._scanning,
            "current_step": self._current_step,
            "next_scan_at": self._next_scan_at,
        }

    def start_timer(self, scan_immediately: bool = True) -> dict[str, Any]:
        self._timer_running = True
        self._next_scan_at = time.time() if scan_immediately else (time.time() + self.store.get_config().interval_minutes * 60)
        self._wake_event.set()
        status = self.get_runtime_status()
        self._emit("status", status)
        return status

    def pause_timer(self) -> dict[str, Any]:
        self._timer_running = False
        self._next_scan_at = None
        self._wake_event.set()
        status = self.get_runtime_status()
        self._emit("status", status)
        return status

    def trigger_scan(self, slot_name: str | None = None) -> bool:
        if self._scanning:
            return False
        self._pending_slot = slot_name
        self._manual_trigger = True
        self._wake_event.set()
        return True

    def shutdown(self) -> None:
        self._stop_event.set()
        self._wake_event.set()
        self._thread.join(timeout=2.0)

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            should_run = False
            only_slot: str | None = None
            if self._manual_trigger:
                should_run = True
                only_slot = self._pending_slot
                self._manual_trigger = False
                self._pending_slot = None
            elif self._timer_running and self._next_scan_at is not None and time.time() >= self._next_scan_at:
                should_run = True

            if should_run:
                try:
                    self.run_cycle(only_slot=only_slot)
                except Exception as exc:
                    self._log("error", f"Mentor scan failed: {exc}")
                    self._emit("error", {"message": str(exc)})
                if self._timer_running and only_slot is None:
                    self._next_scan_at = time.time() + self.store.get_config().interval_minutes * 60
                self._emit("status", self.get_runtime_status())

            wait_s = 1.0
            if self._timer_running and self._next_scan_at is not None:
                wait_s = max(0.2, min(1.0, self._next_scan_at - time.time()))
            self._wake_event.wait(timeout=wait_s)
            self._wake_event.clear()

    def _set_step(self, step: str) -> None:
        self._current_step = step
        self._emit("status", self.get_runtime_status())

    def run_cycle(self, only_slot: str | None = None) -> dict[str, Any]:
        """Execute one full (or single-slot) Mentor pull + 2-page Trade2 scan cycle."""
        with self._scan_lock:
            cfg = self.store.get_config()
            if not cfg.character_name:
                raise RuntimeError("No character selected. Pick a character in the top bar first.")

            self._scanning = True
            self._set_step(f"Pulling {cfg.character_name}...")
            self._log("info", f"Pulling character '{cfg.character_name}' ({cfg.league})")
            new_alerts_total = 0
            scanned_slots = 0

            try:
                with self._api_factory(cfg.realm) as api_client:
                    char_payload = api_client.get_character(cfg.character_name)

                self._set_step("Running PoB2 headless calculation...")
                with self._lua_lock:
                    imported = self._import_fn(char_payload, name=cfg.character_name, calculate=True)
                xml_text = imported["xml"]
                calc = imported.get("calc")
                weights, fallback_reason = resolve_effective_weights(
                    calc, cfg.stat_weights, cfg.guardrails.auto_fallback_zero_dps
                )
                if fallback_reason:
                    self._log("warn", fallback_reason)

                fingerprint = build_character_fingerprint(char_payload)
                snapshot = extract_character_snapshot(char_payload)
                diff_entry = compute_character_diff(self.store.get_last_snapshot(), snapshot, utc_now_iso())
                diagnostics = run_character_diagnostics(char_payload, xml_text, calc, fallback_reason=fallback_reason)
                slot_updates = build_slot_statuses(snapshot, self.store._state.slot_status)  # noqa: SLF001

                summary = {
                    "name": snapshot["name"],
                    "level": snapshot["level"],
                    "class": (calc or {}).get("class") or snapshot["class"],
                    "ascendancy": (calc or {}).get("ascendancy") or "",
                    "active_skill": (calc or {}).get("active_skill") or "",
                    "league": snapshot["league"],
                    "offence": (calc or {}).get("offence") or {},
                    "defence": (calc or {}).get("defence") or {},
                    "updated_at": utc_now_iso(),
                }
                self.store.set_character_data(
                    summary=summary, diagnostics=diagnostics, slot_updates=slot_updates, snapshot=snapshot, diff_entry=diff_entry
                )
                self._emit("character_updated", self.store.get_state_dict())

                target_slots = [only_slot] if only_slot else [s for s in DEFAULT_SCAN_SLOTS if cfg.slots.get(s, SlotConfig()).enabled]
                with self._trade_factory(cfg.realm) as trade_client:
                    cx_rates = trade_client.get_currency_rates(cfg.league)
                    for slot_name in target_slots:
                        if self._stop_event.is_set() or (not self._timer_running and only_slot is None and self._manual_trigger):
                            break
                        cur_status = slot_updates.get(slot_name) or SlotStatus(slot=slot_name)
                        was_scanned, added = scan_single_slot(
                            slot_name=slot_name,
                            cfg=cfg,
                            fingerprint=fingerprint,
                            snapshot_level=snapshot["level"],
                            xml_text=xml_text,
                            weights=weights,
                            cx_rates=cx_rates,
                            cur_status=cur_status,
                            only_slot=only_slot,
                            store=self.store,
                            trade_client=trade_client,
                            lua_lock=self._lua_lock,
                            query_gen_fn=self._query_gen_fn,
                            score_fn=self._score_fn,
                            set_step=self._set_step,
                            emit=self._emit,
                        )
                        if was_scanned:
                            scanned_slots += 1
                        new_alerts_total += added

                self._log("success", f"Scan complete: {scanned_slots} slot(s), {new_alerts_total} new upgrade alert(s).")
                res = {"scanned_slots": scanned_slots, "new_alerts": new_alerts_total}
                self._emit("cycle_complete", res)
                return res
            finally:
                self._scanning = False
                self._set_step("Idle")
