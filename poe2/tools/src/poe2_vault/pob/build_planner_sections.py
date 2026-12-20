"""Section validators for skills, supports, and inventory slots in PoE2 .build files."""

from __future__ import annotations

from typing import Any

from poe2_vault.pob.build_planner_data import (
    VALID_INVENTORY_IDS,
    BuildPlannerRefData,
    check_markup,
    parse_level_interval,
)


def validate_skills(
    raw_skills: Any,
    ref: BuildPlannerRefData,
    errors: list[str],
    warnings: list[str],
) -> int:
    """Validate skills and support_skills BaseItemTypes IDs, Meta exclusions, and intervals."""
    if raw_skills is None:
        return 0
    if not isinstance(raw_skills, list):
        errors.append("'skills' must be an array.")
        return 0

    seen_skills: set[tuple[str, tuple[int, int] | None]] = set()
    for idx, entry in enumerate(raw_skills):
        ctx = f"skills[{idx}]"
        if isinstance(entry, str):
            sid, iv, sups = entry, (0, 100), []
        elif isinstance(entry, dict):
            sid = entry.get("id")
            iv = parse_level_interval(entry.get("level_interval"), ctx, errors)
            check_markup(entry.get("additional_text"), ctx, errors, warnings)
            sups = entry.get("support_skills") or []
            if not isinstance(sups, list):
                errors.append(f"{ctx}.support_skills must be an array.")
                sups = []
        else:
            errors.append(f"{ctx}: expected string or object.")
            continue

        if not isinstance(sid, str) or sid not in ref.base_items:
            errors.append(f"{ctx}: unknown BaseItemTypes skill id {sid!r}.")
        else:
            leaf = sid.rsplit("/", 1)[-1]
            if "Meta" in leaf:
                errors.append(f"{ctx}: Meta gem '{sid}' is not supported by PoE2 Build Planner.")
            elif "SupportGem" in leaf:
                errors.append(f"{ctx}: support gem '{sid}' cannot be used as an active skill.")
            elif sid in ref.unobtainable_gem_ids:
                errors.append(f"{ctx}: gem '{sid}' is removed or unobtainable in PoE2 1.0.")
        if (sid, iv) in seen_skills and isinstance(sid, str):
            warnings.append(f"{ctx}: duplicate skill '{sid}' for the same level_interval.")
        if isinstance(sid, str):
            seen_skills.add((sid, iv))

        seen_sups: set[tuple[str, tuple[int, int] | None]] = set()
        for j, sup_item in enumerate(sups):
            sctx = f"{ctx}.support_skills[{j}]"
            if isinstance(sup_item, str):
                sup_id, sup_iv = sup_item, (0, 100)
            elif isinstance(sup_item, dict):
                sup_id = sup_item.get("id")
                sup_iv = parse_level_interval(sup_item.get("level_interval"), sctx, errors)
                check_markup(sup_item.get("additional_text"), sctx, errors, warnings)
            else:
                errors.append(f"{sctx}: expected string or object.")
                continue

            if not isinstance(sup_id, str) or sup_id not in ref.base_items:
                errors.append(f"{sctx}: unknown BaseItemTypes support id {sup_id!r}.")
            elif "SupportGem" not in sup_id.rsplit("/", 1)[-1]:
                errors.append(f"{sctx}: '{sup_id}' is not a support gem.")
            elif sup_id in ref.unobtainable_gem_ids:
                errors.append(f"{sctx}: gem '{sup_id}' is removed or unobtainable in PoE2 1.0.")
            if isinstance(sup_id, str) and (sup_id, sup_iv) in seen_sups:
                warnings.append(f"{sctx}: duplicate support '{sup_id}' for the same level_interval.")
            if isinstance(sup_id, str):
                seen_sups.add((sup_id, sup_iv))

    return len(raw_skills)


def validate_inventory(
    raw_slots: Any,
    ref: BuildPlannerRefData,
    errors: list[str],
    warnings: list[str],
) -> int:
    """Validate inventory_slots entries, inventory IDs, unique names, and markup."""
    if raw_slots is None:
        return 0
    if not isinstance(raw_slots, list):
        errors.append("'inventory_slots' must be an array.")
        return 0

    for idx, slot in enumerate(raw_slots):
        ctx = f"inventory_slots[{idx}]"
        if not isinstance(slot, dict):
            errors.append(f"{ctx}: expected object.")
            continue
        inv_id = slot.get("inventory_id")
        if not isinstance(inv_id, str) or inv_id not in VALID_INVENTORY_IDS:
            errors.append(f"{ctx}: invalid inventory_id {inv_id!r}.")
        parse_level_interval(slot.get("level_interval"), ctx, errors)
        check_markup(slot.get("additional_text"), ctx, errors, warnings)
        uq = slot.get("unique_name")
        if uq is not None:
            if not isinstance(uq, str) or not uq.strip():
                errors.append(f"{ctx}: unique_name must be a non-empty string.")
            elif ref.unique_names and uq not in ref.unique_names:
                errors.append(f"{ctx}: unknown unique_name '{uq}'.")
        if not uq and not slot.get("additional_text"):
            warnings.append(f"{ctx}: neither unique_name nor additional_text is set.")

    return len(raw_slots)
