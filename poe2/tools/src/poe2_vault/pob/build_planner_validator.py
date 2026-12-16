"""Validator / tester for PoE2 Official In-Game Build Planner (.build) JSON files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from poe2_vault.pob.build_planner_data import (
    ALLOWED_ROOT_KEYS,
    BuildPlannerRefData,
    check_markup,
    find_unreachable,
    infer_node_ascendancy,
    load_ref_data,
    parse_level_interval,
)
from poe2_vault.pob.build_planner_sections import validate_inventory, validate_skills


def _resolve_starts(ascendancy: str | None, allocated_nums: set[str], ref: BuildPlannerRefData) -> tuple[list[str], list[str]]:
    """Determine valid main-tree and ascendancy start keys for connectivity checks."""
    main_starts: list[str] = []
    asc_starts: list[str] = []
    if ascendancy:
        cls_name = ref.asc_id_to_class.get(ascendancy) or (ascendancy if ascendancy in ref.valid_classes else None)
        if cls_name and cls_name in ref.class_starts:
            main_starts.append(ref.class_starts[cls_name])
        if ascendancy in ref.asc_starts:
            asc_starts.append(ref.asc_starts[ascendancy])
    if not main_starts:
        main_starts = list(ref.class_starts.values())
    if not asc_starts:
        for num in allocated_nums:
            asc = infer_node_ascendancy(ref.nodes.get(num, {}))
            if asc and asc in ref.asc_starts and ref.asc_starts[asc] not in asc_starts:
                asc_starts.append(ref.asc_starts[asc])
    return main_starts, asc_starts


def _check_connected_set(
    allocated_nums: set[str],
    ascendancy: str | None,
    ref: BuildPlannerRefData,
) -> list[str]:
    """Return unreachable passive string IDs for a set of allocated numeric keys."""
    main_starts, asc_starts = _resolve_starts(ascendancy, allocated_nums, ref)
    starts = list(dict.fromkeys(main_starts + asc_starts))
    unreachable = find_unreachable(starts, allocated_nums, ref.adj)
    return sorted(str(ref.nodes[k].get("id") or k) for k in unreachable)


def _validate_passives(
    raw_passives: Any,
    ascendancy: str | None,
    ref: BuildPlannerRefData,
    errors: list[str],
    warnings: list[str],
) -> tuple[int, list[tuple[int, int]]]:
    """Validate passives entries, level-by-level connectivity, and per-interval snapshots."""
    if raw_passives is None:
        return 0, []
    if not isinstance(raw_passives, list):
        errors.append("'passives' must be an array.")
        return 0, []

    parsed: list[tuple[str, str, tuple[int, int], int | None]] = []
    seen_keys: set[tuple[str, tuple[int, int], int | None]] = set()
    for idx, item in enumerate(raw_passives):
        ctx = f"passives[{idx}]"
        if isinstance(item, str):
            pid, iv, ws, txt = item, (0, 100), None, None
        elif isinstance(item, dict):
            pid = item.get("id")
            iv = parse_level_interval(item.get("level_interval"), ctx, errors)
            ws = item.get("weapon_set")
            txt = item.get("additional_text")
            check_markup(txt, ctx, errors, warnings)
            if ws is not None and (isinstance(ws, bool) or not isinstance(ws, int) or ws not in (0, 1, 2)):
                errors.append(f"{ctx}: weapon_set must be 0, 1, or 2 (got {ws!r}).")
        else:
            errors.append(f"{ctx}: expected string or object.")
            continue

        if not isinstance(pid, str) or not pid.strip():
            errors.append(f"{ctx}: missing non-empty string 'id'.")
            continue
        if pid.isdigit():
            errors.append(f"{ctx}: '{pid}' looks like a numeric PoB node hash; use PassiveSkills string ID instead.")
            continue
        num_key = ref.str_to_num.get(pid)
        if not num_key:
            errors.append(f"{ctx}: unknown PassiveSkills id '{pid}'.")
            continue

        node = ref.nodes[num_key]
        if node.get("classStartIndex") or node.get("isAscendancyStart"):
            errors.append(f"{ctx}: start node '{pid}' must be excluded from 'passives'.")
            continue
        if node.get("isMastery") or node.get("isProxy") or node.get("isOnlyImage"):
            errors.append(f"{ctx}: non-allocatable node '{pid}' (Mastery/Proxy) must be excluded from 'passives'.")
            continue
        node_asc = infer_node_ascendancy(node)
        if node_asc and ascendancy in ref.valid_ascendancies and node_asc != ascendancy:
            errors.append(f"{ctx}: passive '{pid}' belongs to '{node_asc}', not build ascendancy '{ascendancy}'.")

        if iv is None:
            continue
        dup_key = (pid, iv, ws)
        if dup_key in seen_keys:
            warnings.append(f"{ctx}: duplicate passive '{pid}' in level_interval {list(iv)}.")
        seen_keys.add(dup_key)
        parsed.append((pid, num_key, iv, ws))

    if not parsed:
        return 0, []

    distinct_intervals = sorted({iv for _, _, iv, _ in parsed})

    # 1. Check per-character-level connectivity across 1..100 (in-game runtime check).
    bad_levels: list[tuple[int, list[str]]] = []
    for lvl in range(1, 101):
        active_nums = {num for _, num, (lo, hi), _ in parsed if lo <= lvl <= hi}
        if not active_nums:
            continue
        unreach = _check_connected_set(active_nums, ascendancy, ref)
        if unreach:
            bad_levels.append((lvl, unreach))
    if bad_levels:
        first_lvl, sample = bad_levels[0]
        last_lvl = bad_levels[-1][0]
        errors.append(
            f"passives disconnected at character levels {first_lvl}..{last_lvl} "
            f"({len(bad_levels)} levels affected; e.g. level {first_lvl} unreachable: {sample[:6]}). "
            "Use cumulative level_interval snapshots so earlier nodes remain active at higher levels."
        )

    # 2. Check per-interval connectivity (using cumulative active nodes at interval start `lo`).
    for iv in distinct_intervals:
        iv_nums = {num for _, num, node_iv, _ in parsed if node_iv == iv}
        if not _check_connected_set(iv_nums, ascendancy, ref):
            continue
        active_at_lo = {num for _, num, (lo, hi), _ in parsed if lo <= iv[0] <= hi}
        unreach = _check_connected_set(active_at_lo, ascendancy, ref)
        if unreach:
            warnings.append(
                f"passives interval {list(iv)} is not standalone-connected ({len(unreach)} unreachable: {unreach[:5]}). "
                "Ensure prior progressive passives remain active at this level."
            )

    return len(parsed), distinct_intervals


def validate_build_data(data: Any, *, raw_text: str | None = None, path_label: str = "<memory>") -> dict[str, Any]:
    """Validate a parsed PoE2 Build Planner JSON object and return a structured report."""
    errors: list[str] = []
    warnings: list[str] = []
    if raw_text is not None and raw_text.lstrip("\ufeff").lstrip().startswith("<"):
        errors.append("File starts with '<' (XML, likely PoB2 XML). PoE2 .build files must be Version 1 JSON.")
        return {"valid": False, "path": path_label, "summary": {}, "errors": errors, "warnings": warnings}
    if not isinstance(data, dict):
        errors.append("Root JSON value must be an object.")
        return {"valid": False, "path": path_label, "summary": {}, "errors": errors, "warnings": warnings}

    unknown_keys = sorted(set(data.keys()) - ALLOWED_ROOT_KEYS)
    if unknown_keys:
        warnings.append(f"Unknown top-level keys ignored by Build Planner: {unknown_keys}.")

    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append("Missing required non-empty string field 'name'.")

    ref = load_ref_data()
    asc = data.get("ascendancy")
    asc_str: str | None = None
    if asc is not None:
        if not isinstance(asc, str) or not asc.strip():
            errors.append("'ascendancy' must be a non-empty string when present.")
        elif asc in ref.valid_ascendancies or asc in ref.valid_classes:
            asc_str = asc
        else:
            hint = ref.asc_name_to_id.get(asc.lower())
            msg = f"Invalid ascendancy '{asc}'."
            if hint:
                msg += f" Use internal ID '{hint}' instead of '{asc}'."
            errors.append(msg)

    p_count, intervals = _validate_passives(data.get("passives"), asc_str, ref, errors, warnings)
    s_count = validate_skills(data.get("skills"), ref, errors, warnings)
    i_count = validate_inventory(data.get("inventory_slots"), ref, errors, warnings)

    return {
        "valid": len(errors) == 0,
        "path": path_label,
        "summary": {
            "name": name if isinstance(name, str) else None,
            "ascendancy": asc,
            "passive_entries": p_count,
            "passive_intervals": [list(iv) for iv in intervals],
            "skills": s_count,
            "inventory_slots": i_count,
        },
        "errors": errors,
        "warnings": warnings,
    }


def validate_build_file(path: Path) -> dict[str, Any]:
    """Load and validate a PoE2 In-Game Build Planner `.build` file from disk."""
    p = Path(path)
    if not p.is_file():
        return {
            "valid": False,
            "path": str(p),
            "summary": {},
            "errors": [f"File not found: {p}"],
            "warnings": [],
        }
    raw_text = p.read_text(encoding="utf-8")
    if raw_text.lstrip("\ufeff").lstrip().startswith("<"):
        return validate_build_data(None, raw_text=raw_text, path_label=str(p))
    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        return {
            "valid": False,
            "path": str(p),
            "summary": {},
            "errors": [f"Invalid JSON: {exc}"],
            "warnings": [],
        }
    return validate_build_data(data, raw_text=raw_text, path_label=str(p))
