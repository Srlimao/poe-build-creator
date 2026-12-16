"""Pydantic models for the PoE2 Gear Mentor configuration, diagnostics, and alerts."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

DEFAULT_SCAN_SLOTS: tuple[str, ...] = (
    "Weapon 1",
    "Weapon 2",
    "Helmet",
    "Body Armour",
    "Gloves",
    "Boots",
    "Amulet",
    "Ring 1",
    "Ring 2",
    "Belt",
)


def _default_slots() -> dict[str, SlotConfig]:
    return {slot: SlotConfig() for slot in DEFAULT_SCAN_SLOTS}


class SlotConfig(BaseModel):
    """Per-slot scan toggle and optional budget override."""

    enabled: bool = True
    allow_replace_unique: bool = False
    max_price: float | None = None
    currency: str | None = None


class GuardrailConfig(BaseModel):
    """Safety guardrails applied before surfacing an upgrade alert."""

    protect_capped_resists: Literal["reject", "warn", "off"] = "reject"
    protect_spirit: Literal["reject", "warn", "off"] = "reject"
    auto_fallback_zero_dps: bool = True


class MentorConfig(BaseModel):
    """Persistent user configuration for the PoE2 Gear Mentor."""

    character_name: str = ""
    league: str = "Standard"
    realm: str = "poe2"
    interval_minutes: int = Field(default=10, ge=1, le=240)
    pages_per_slot: int = Field(default=2, ge=1, le=5)
    status: Literal["securable", "available", "onlineleague", "online", "any"] = "available"
    global_max_price: float = Field(default=50.0, ge=0.0)
    global_currency: str = "exalted"
    min_gain_pct: float = Field(default=5.0, ge=0.0)
    stat_weights: list[str] = Field(default_factory=lambda: ["FullDPS=1.0", "TotalEHP=0.5"])
    sort_by: Literal["score", "value", "dps", "ehp", "price"] = "score"
    include_corrupted: bool = True
    include_mirrored: bool = False
    sound_enabled: bool = True
    desktop_notify: bool = True
    slots: dict[str, SlotConfig] = Field(default_factory=_default_slots)
    guardrails: GuardrailConfig = Field(default_factory=GuardrailConfig)


class DiagnosticItem(BaseModel):
    """Actionable Mentor warning/check about the active character."""

    id: str
    severity: Literal["error", "warn", "info"]
    category: str
    title: str
    detail: str


class UpgradeAlert(BaseModel):
    """Deduplicated upgrade ping surfaced in the Mentor feed."""

    item_id: str
    slot: str
    name: str
    type_line: str
    rarity: str
    price_amount: float | None = None
    price_currency: str | None = None
    price_divines: float | None = None
    score_pct: float
    score_per_divine: float | None = None
    delta_dps_pct: float = 0.0
    delta_ehp_pct: float = 0.0
    delta_life: float = 0.0
    seller: str = ""
    whisper: str = ""
    trade_url: str = ""
    item_string: str = ""
    warnings: list[str] = Field(default_factory=list)
    found_at: str
    dismissed: bool = False


class SlotStatus(BaseModel):
    """Live per-slot scan state and equipped item summary."""

    slot: str
    equipped_name: str = ""
    equipped_rarity: str = ""
    is_unique: bool = False
    skipped_reason: str | None = None
    last_scanned_at: str | None = None
    matched_total: int = 0
    best_score_pct: float | None = None
    trade_url: str | None = None


class CharacterDiffEntry(BaseModel):
    """Observed level or equipment change between character pulls."""

    timestamp: str
    summary: str
    changes: list[str] = Field(default_factory=list)


class ScanLogEntry(BaseModel):
    """Timestamped scan activity log line."""

    timestamp: str
    level: Literal["info", "warn", "error", "success"] = "info"
    message: str


class MentorState(BaseModel):
    """Serializable persisted state for `MentorStore`."""

    config: MentorConfig = Field(default_factory=MentorConfig)
    alerts: list[UpgradeAlert] = Field(default_factory=list)
    seen_item_ids: list[str] = Field(default_factory=list)
    dismissed_item_ids: list[str] = Field(default_factory=list)
    query_cache: dict[str, dict[str, Any]] = Field(default_factory=dict)
    slot_status: dict[str, SlotStatus] = Field(default_factory=dict)
    diagnostics: list[DiagnosticItem] = Field(default_factory=list)
    character_summary: dict[str, Any] | None = None
    last_snapshot: dict[str, Any] | None = None
    history: list[CharacterDiffEntry] = Field(default_factory=list)
    logs: list[ScanLogEntry] = Field(default_factory=list)
