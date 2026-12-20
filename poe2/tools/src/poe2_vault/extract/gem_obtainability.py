"""Classify PoE2 1.0 gem obtainability using RePoE metadata and 1.0.0 patch notes."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from poe2_vault.paths import PROCESSED_ROOT, RAW_REPOE_ROOT

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_ROMAN_LIST_RE = re.compile(
    r"^(?P<base>.+?)\s+(?P<nums>(?:[IVX]+(?:\s*,\s*|\s+and\s+))*[IVX]+)$"
)
_ROMAN_TOKEN_RE = re.compile(r"\b[IVX]+\b")


def norm_gem_name(name: str) -> str:
    """Return canonical lowercase alphanumeric gem name."""
    return _NON_ALNUM_RE.sub(" ", name.lower()).strip()


def _expand_removed_entity_name(raw_name: str) -> list[str]:
    """Expand roman-numeral lists like 'Bleed I, II, III, and IV' into individual names."""
    cleaned = raw_name.strip()
    if not cleaned:
        return []
    m = _ROMAN_LIST_RE.match(cleaned)
    if m:
        base = m.group("base").strip()
        numerals = _ROMAN_TOKEN_RE.findall(m.group("nums"))
        if numerals and len(numerals) >= 2:
            out = [norm_gem_name(f"{base} {num}") for num in numerals]
            if "I" in numerals:
                out.append(norm_gem_name(base))
            return [x for x in out if x]
    normed = norm_gem_name(cleaned)
    return [normed] if normed else []


def load_removed_1_0_gem_names(processed_root: Path = PROCESSED_ROOT) -> frozenset[str]:
    """Load normalized names of skills/supports removed or made unobtainable in 1.0.0."""
    entries_path = processed_root / "patch_notes" / "1.0.0_entries.json"
    if not entries_path.is_file():
        return frozenset()
    entries = json.loads(entries_path.read_text(encoding="utf-8"))
    removed: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        if entry.get("category") not in ("support", "skill"):
            continue
        full_text = str(entry.get("full_text") or "").lower()
        is_removed = (
            entry.get("change_type") == "removed"
            or "no longer be obtained" in full_text
            or "deleted upon logging in" in full_text
        )
        if not is_removed:
            continue
        raw_name = str(entry.get("entity_name") or "")
        for exp in _expand_removed_entity_name(raw_name):
            removed.add(exp)
        for link in entry.get("entity_links") or []:
            if isinstance(link, dict) and link.get("kind") == "gem" and link.get("name"):
                normed = norm_gem_name(str(link["name"]))
                if normed:
                    removed.add(normed)
            elif isinstance(link, (list, tuple)) and len(link) == 2 and link[0] == "gem" and link[1]:
                normed = norm_gem_name(str(link[1]))
                if normed:
                    removed.add(normed)
    return frozenset(removed)


def _entry_priority(entry: dict[str, Any]) -> tuple[int, int, int]:
    """Rank RePoE skill_gems entries sharing a granted_effect (prefer craftable, then lineage)."""
    crafting_level = int(entry.get("crafting_level") or 0)
    is_craftable = 1 if (crafting_level > 0 and bool(entry.get("crafting_types"))) else 0
    is_lineage = 1 if entry.get("is_lineage") else 0
    return (is_craftable, is_lineage, crafting_level)


def load_repoe_gem_lookup(
    raw_repoe: Path = RAW_REPOE_ROOT,
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Return (by_base_id, by_granted_effect) lookup maps from RePoE skill_gems.json."""
    sg_path = raw_repoe / "skill_gems.json"
    if not sg_path.is_file():
        return {}, {}
    raw = json.loads(sg_path.read_text(encoding="utf-8"))
    by_base_id: dict[str, dict[str, Any]] = {}
    by_ge: dict[str, dict[str, Any]] = {}
    for key, entry in raw.items():
        if not isinstance(entry, dict):
            continue
        by_base_id[str(key)] = entry
        base_item = entry.get("base_item")
        if isinstance(base_item, dict) and base_item.get("id"):
            by_base_id[str(base_item["id"])] = entry
        prio = _entry_priority(entry)
        for ge in entry.get("grants_skills") or []:
            ge_key = str(ge)
            existing = by_ge.get(ge_key)
            if existing is None or prio > _entry_priority(existing):
                by_ge[ge_key] = entry
    return by_base_id, by_ge


def classify_gem_obtainability(
    name: str,
    is_support: bool,
    sg_entry: dict[str, Any] | None,
    removed_names: frozenset[str],
) -> dict[str, Any]:
    """Classify a gem's PoE2 1.0 obtainability status."""
    base_item = (sg_entry.get("base_item") if isinstance(sg_entry, dict) else None) or {}
    release_state = str(base_item.get("release_state") or "released")
    is_lineage = bool(sg_entry.get("is_lineage", False)) if isinstance(sg_entry, dict) else False
    crafting_level = int((sg_entry.get("crafting_level") or 0)) if isinstance(sg_entry, dict) else 0
    has_crafting_types = bool(sg_entry.get("crafting_types")) if isinstance(sg_entry, dict) else False

    name_low = name.strip().lower()
    if name_low == "coming soon" or name_low.startswith("[dnt") or release_state == "unreleased":
        return {"obtainable": False, "is_lineage": is_lineage, "crafting_level": crafting_level, "obtainable_status": "placeholder"}
    if norm_gem_name(name) in removed_names:
        return {"obtainable": False, "is_lineage": is_lineage, "crafting_level": crafting_level, "obtainable_status": "removed_in_1_0"}
    if is_support:
        color = str(sg_entry.get("color") or "").lower() if isinstance(sg_entry, dict) else ""
        if is_lineage:
            status, obt = "lineage_drop", True
        elif crafting_level > 0 and has_crafting_types:
            status, obt = "craftable", True
        elif color == "w" and sg_entry is not None:
            status, obt = "special_drop", True
        elif sg_entry is not None:
            status, obt = "uncraftable_legacy", False
        else:
            status, obt = "unknown", True
        return {"obtainable": obt, "is_lineage": is_lineage, "crafting_level": crafting_level, "obtainable_status": status}
    status = "craftable" if crafting_level > 0 else "granted_skill"
    return {"obtainable": True, "is_lineage": is_lineage, "crafting_level": crafting_level, "obtainable_status": status}


def enrich_gem_record(
    rec: dict[str, Any],
    by_base_id: dict[str, dict[str, Any]],
    by_ge: dict[str, dict[str, Any]],
    removed_names: frozenset[str],
) -> dict[str, Any]:
    """Attach PoE2 1.0 obtainability fields onto a processed gem record in-place."""
    sg_entry = by_base_id.get(str(rec.get("id") or "")) or by_ge.get(str(rec.get("granted_effect_id") or ""))
    rec.update(classify_gem_obtainability(str(rec.get("name") or ""), bool(rec.get("is_support")), sg_entry, removed_names))
    return rec


def build_unobtainable_base_ids(
    raw_repoe: Path = RAW_REPOE_ROOT,
    processed_root: Path = PROCESSED_ROOT,
) -> frozenset[str]:
    """Return BaseItemTypes IDs for all gems marked unobtainable in PoE2 1.0."""
    sg_path = raw_repoe / "skill_gems.json"
    if not sg_path.is_file():
        return frozenset()
    raw = json.loads(sg_path.read_text(encoding="utf-8"))
    removed_names = load_removed_1_0_gem_names(processed_root)
    unobtainable: set[str] = set()
    for key, entry in raw.items():
        if not isinstance(entry, dict):
            continue
        base_item = entry.get("base_item") if isinstance(entry.get("base_item"), dict) else {}
        name = str(base_item.get("display_name") or "")
        is_support = str(entry.get("gem_type") or "").lower() == "support"
        cls = classify_gem_obtainability(name, is_support, entry, removed_names)
        if not cls["obtainable"]:
            unobtainable.add(str(key))
            if base_item.get("id"):
                unobtainable.add(str(base_item["id"]))
    return frozenset(unobtainable)
