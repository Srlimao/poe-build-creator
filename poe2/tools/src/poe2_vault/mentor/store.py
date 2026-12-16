"""Thread-safe atomic JSON persistence for the PoE2 Gear Mentor."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from poe2_vault.paths import MENTOR_STATE_PATH
from poe2_vault.mentor.models import (
    DEFAULT_SCAN_SLOTS,
    CharacterDiffEntry,
    DiagnosticItem,
    MentorConfig,
    MentorState,
    ScanLogEntry,
    SlotConfig,
    SlotStatus,
    UpgradeAlert,
)

_MAX_ALERTS = 200
_MAX_SEEN = 2000
_MAX_QUERY_CACHE = 64
_MAX_HISTORY = 30
_MAX_LOGS = 80


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class MentorStore:
    """Atomic JSON state manager for Mentor config, alert dedup, cache, and logs."""

    def __init__(self, state_path: Path = MENTOR_STATE_PATH) -> None:
        self.state_path = state_path
        self._lock = threading.RLock()
        self._state = self._load()
        self._ensure_default_slots()

    def _load(self) -> MentorState:
        if not self.state_path.is_file():
            return MentorState()
        try:
            raw = json.loads(self.state_path.read_text(encoding="utf-8"))
            return MentorState.model_validate(raw)
        except Exception:
            return MentorState()

    def _ensure_default_slots(self) -> None:
        for slot in DEFAULT_SCAN_SLOTS:
            self._state.config.slots.setdefault(slot, SlotConfig())
            self._state.slot_status.setdefault(slot, SlotStatus(slot=slot))

    def _save(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.state_path.with_suffix(".tmp")
        tmp_path.write_text(self._state.model_dump_json(indent=2), encoding="utf-8")
        os.replace(tmp_path, self.state_path)

    def get_config(self) -> MentorConfig:
        with self._lock:
            return self._state.config.model_copy(deep=True)

    def get_state_dict(self) -> dict[str, Any]:
        with self._lock:
            data = self._state.model_dump(exclude={"query_cache", "seen_item_ids", "dismissed_item_ids", "last_snapshot"})
            data["alerts"] = [a for a in data["alerts"] if not a.get("dismissed")]
            return data

    def update_config(self, patch: dict[str, Any]) -> MentorConfig:
        with self._lock:
            merged = self._state.config.model_dump()
            for key, val in patch.items():
                if key == "slots" and isinstance(val, dict):
                    slots = dict(merged.get("slots") or {})
                    for sname, sdata in val.items():
                        cur = dict(slots.get(sname) or {})
                        if isinstance(sdata, dict):
                            cur.update(sdata)
                            slots[sname] = cur
                    merged["slots"] = slots
                elif key == "guardrails" and isinstance(val, dict):
                    g = dict(merged.get("guardrails") or {})
                    g.update(val)
                    merged["guardrails"] = g
                else:
                    merged[key] = val
            self._state.config = MentorConfig.model_validate(merged)
            self._ensure_default_slots()
            self._save()
            return self._state.config.model_copy(deep=True)

    def set_character_data(
        self,
        *,
        summary: dict[str, Any],
        diagnostics: list[DiagnosticItem],
        slot_updates: dict[str, SlotStatus],
        snapshot: dict[str, Any],
        diff_entry: CharacterDiffEntry | None,
    ) -> None:
        with self._lock:
            self._state.character_summary = summary
            self._state.diagnostics = diagnostics
            for slot_name, status in slot_updates.items():
                self._state.slot_status[slot_name] = status
            self._state.last_snapshot = snapshot
            if diff_entry is not None:
                self._state.history = [diff_entry, *self._state.history][:_MAX_HISTORY]
            self._save()

    def get_last_snapshot(self) -> dict[str, Any] | None:
        with self._lock:
            return dict(self._state.last_snapshot) if self._state.last_snapshot else None

    def update_slot_status(self, status: SlotStatus) -> None:
        with self._lock:
            self._state.slot_status[status.slot] = status
            self._save()

    def record_alerts(self, candidates: list[UpgradeAlert]) -> list[UpgradeAlert]:
        """Persist unseen alerts and return only newly discovered alerts for notification."""
        with self._lock:
            seen = set(self._state.seen_item_ids)
            dismissed = set(self._state.dismissed_item_ids)
            new_alerts: list[UpgradeAlert] = []
            for alert in candidates:
                if alert.item_id in seen or alert.item_id in dismissed:
                    continue
                seen.add(alert.item_id)
                self._state.seen_item_ids.append(alert.item_id)
                new_alerts.append(alert)
            if new_alerts:
                self._state.alerts = [*new_alerts, *self._state.alerts][:_MAX_ALERTS]
                self._state.seen_item_ids = self._state.seen_item_ids[-_MAX_SEEN:]
                self._save()
            return new_alerts

    def dismiss_alert(self, item_id: str) -> bool:
        with self._lock:
            found = False
            for alert in self._state.alerts:
                if alert.item_id == item_id:
                    alert.dismissed = True
                    found = True
            if item_id not in self._state.dismissed_item_ids:
                self._state.dismissed_item_ids.append(item_id)
            if found or item_id in self._state.dismissed_item_ids:
                self._save()
            return found

    def clear_alerts(self) -> None:
        with self._lock:
            for alert in self._state.alerts:
                if alert.item_id not in self._state.dismissed_item_ids:
                    self._state.dismissed_item_ids.append(alert.item_id)
            self._state.alerts = []
            self._save()

    def add_log(self, level: str, message: str) -> ScanLogEntry:
        with self._lock:
            entry = ScanLogEntry(timestamp=utc_now_iso(), level=level, message=message)  # type: ignore[arg-type]
            self._state.logs = [entry, *self._state.logs][:_MAX_LOGS]
            self._save()
            return entry

    def get_cached_query(self, key: str) -> dict[str, Any] | None:
        with self._lock:
            cached = self._state.query_cache.get(key)
            return dict(cached) if isinstance(cached, dict) else None

    def set_cached_query(self, key: str, payload: dict[str, Any]) -> None:
        with self._lock:
            cache = self._state.query_cache
            cache[key] = payload
            while len(cache) > _MAX_QUERY_CACHE:
                oldest = next(iter(cache))
                del cache[oldest]
            self._save()
