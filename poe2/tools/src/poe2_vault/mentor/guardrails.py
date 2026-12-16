"""Budget, zero-DPS fallback, and safety guardrails for Mentor upgrade alerts."""

from __future__ import annotations

from typing import Any

from poe2_vault.mentor.models import GuardrailConfig
from poe2_vault.trade.pob_evaluator import parse_stat_weights

_DPS_KEYWORDS = ("DPS", "AVERAGEDAMAGE")


def resolve_effective_weights(
    base_calc: dict[str, Any] | None,
    configured_specs: list[str],
    auto_fallback: bool,
) -> tuple[list[dict[str, Any]], str | None]:
    """Drop DPS weights automatically when PoB2 evaluates 0 DPS (e.g. unparsed 1.0 skills)."""
    weights = parse_stat_weights(configured_specs)
    if not auto_fallback or not base_calc:
        return weights, None

    offence = base_calc.get("offence") or {}
    full_dps = float(offence.get("FullDPS") or 0.0)
    combined_dps = float(offence.get("CombinedDPS") or 0.0)
    if full_dps > 0.0 or combined_dps > 0.0:
        return weights, None

    has_dps_weight = any(any(k in str(w["stat"]).upper() for k in _DPS_KEYWORDS) for w in weights)
    if not has_dps_weight:
        return weights, None

    non_dps = [w for w in weights if not any(k in str(w["stat"]).upper() for k in _DPS_KEYWORDS)]
    if non_dps:
        return non_dps, "Base PoB2 DPS is 0 (likely an unparsed 1.0 skill/weapon); dropped DPS weights."
    return parse_stat_weights(["TotalEHP=1.0", "Life=0.5"]), "Base PoB2 DPS is 0 (likely an unparsed 1.0 skill/weapon); switched weights to TotalEHP + Life."


def price_within_budget(
    amount: float | None,
    currency: str | None,
    max_price: float | None,
    max_currency: str | None,
    cx_rates: dict[str, float],
) -> bool:
    """Compare listing price against budget using live Divine ratios when currencies differ."""
    if max_price is None or max_price <= 0:
        return True
    if amount is None or not currency:
        return False
    cur = currency.strip().lower()
    target_cur = (max_currency or "exalted").strip().lower()
    if cur == target_cur:
        return float(amount) <= float(max_price) * 1.001

    rate_item = cx_rates.get(cur)
    rate_budget = cx_rates.get(target_cur)
    if rate_item is None or rate_budget is None:
        return False
    return (float(amount) * rate_item) <= (float(max_price) * rate_budget) * 1.001


def evaluate_guardrails(
    base_metrics: dict[str, Any],
    item_metrics: dict[str, Any],
    cfg: GuardrailConfig,
) -> tuple[bool, list[str], list[str]]:
    """Verify whether equipping a candidate item breaks capped resistances or Spirit."""
    warnings: list[str] = []
    rejected: list[str] = []

    if cfg.protect_capped_resists != "off":
        for key, label in (("FireResist", "Fire"), ("ColdResist", "Cold"), ("LightningResist", "Lightning")):
            base_val = float(base_metrics.get(key) or 0.0)
            new_val = float(item_metrics.get(key) or 0.0)
            if base_val >= 75.0 and new_val < 75.0:
                msg = f"Drops {label} Res from {base_val:.0f}% to {new_val:.0f}%"
                if cfg.protect_capped_resists == "reject":
                    rejected.append(msg)
                else:
                    warnings.append(msg)

    if cfg.protect_spirit != "off":
        base_sp = float(base_metrics.get("SpiritUnreserved") or 0.0)
        new_sp = float(item_metrics.get("SpiritUnreserved") or 0.0)
        if base_sp >= 0.0 and new_sp < 0.0:
            msg = f"Breaks Spirit budget ({new_sp:.0f} unreserved)"
            if cfg.protect_spirit == "reject":
                rejected.append(msg)
            else:
                warnings.append(msg)

    return len(rejected) == 0, warnings, rejected


def filter_upgrade_candidates(
    scored_results: list[dict[str, Any]],
    base_metrics: dict[str, Any],
    *,
    min_gain_pct: float,
    max_price: float | None,
    max_currency: str | None,
    cx_rates: dict[str, float],
    guardrails: GuardrailConfig,
) -> list[dict[str, Any]]:
    """Filter scored PoB2 results by min % gain, budget, and safety guardrails."""
    passing: list[dict[str, Any]] = []
    for row in scored_results:
        if not row.get("valid") or row.get("score_pct") is None:
            continue
        if float(row["score_pct"]) < float(min_gain_pct):
            continue
        if not price_within_budget(row.get("price_amount"), row.get("price_currency"), max_price, max_currency, cx_rates):
            continue
        ok, warnings, _ = evaluate_guardrails(base_metrics, row.get("metrics") or {}, guardrails)
        if not ok:
            continue
        passing.append({**row, "warnings": warnings})
    return passing
