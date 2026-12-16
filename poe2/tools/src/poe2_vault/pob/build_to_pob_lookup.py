"""Reference lookups, stage detection, and markup helpers for .build -> PoB2 XML conversion."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from typing import Any

from poe2_vault.paths import PROCESSED_ROOT, RAW_REPOE_ROOT
from poe2_vault.pob.build_planner_data import _MARKUP_OPEN_RE, load_ref_data, parse_level_interval
from poe2_vault.pob.xml_builder import _resolve_class_and_asc

SLOT_MAP: dict[str, str] = {
    "Weapon1": "Weapon 1",
    "Offhand1": "Weapon 2",
    "Weapon2": "Weapon 1 Swap",
    "Offhand2": "Weapon 2 Swap",
    "Helm1": "Helmet",
    "BodyArmour1": "Body Armour",
    "Gloves1": "Gloves",
    "Boots1": "Boots",
    "Amulet1": "Amulet",
    "Ring1": "Ring 1",
    "Ring2": "Ring 2",
    "Belt1": "Belt",
    "Flask1": "Flask 1",
}


def strip_markup(text: str) -> str:
    """Strip PoE2 Build Planner <tag>{...} markup while preserving inner text."""
    if not text:
        return ""
    out: list[str] = []
    tag_stack: list[bool] = []
    i = 0
    while i < len(text):
        m = _MARKUP_OPEN_RE.match(text, i)
        if m:
            tag_stack.append(True)
            i = m.end()
            continue
        ch = text[i]
        if ch == "{":
            tag_stack.append(False)
            out.append(ch)
        elif ch == "}" and tag_stack:
            if not tag_stack.pop():
                out.append(ch)
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def detect_progression_stages(build_data: dict[str, Any]) -> list[tuple[int, int, int, str]]:
    """Detect contiguous progression stages (idx, lo, hi, title) from .build intervals."""
    errors: list[str] = []
    passive_starts = {
        max(1, iv[0])
        for p in (build_data.get("passives") or [])
        if (iv := parse_level_interval(p.get("level_interval") if isinstance(p, dict) else None, "p", errors))
        is not None
    }
    starts = sorted(passive_starts)
    if len(starts) < 2:
        slot_starts = {
            max(1, iv[0])
            for sl in (build_data.get("inventory_slots") or [])
            if isinstance(sl, dict)
            and (iv := parse_level_interval(sl.get("level_interval"), "slot", errors)) is not None
        }
        if len(slot_starts) >= 2:
            starts = sorted(slot_starts)
        elif not starts:
            starts = [1]
    stages: list[tuple[int, int, int, str]] = []
    for idx, lo in enumerate(starts, start=1):
        hi = starts[idx] - 1 if idx < len(starts) else 100
        stages.append((idx, lo, hi, f"Stage {idx} (Lv {lo}-{hi})"))
    return stages


@lru_cache(maxsize=1)
def _load_gem_tables() -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    idx_path = PROCESSED_ROOT / "skills" / "gems_index.json"
    gems_list = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.is_file() else []
    pob_by_id = {g["id"]: g for g in gems_list if g.get("id")}
    pob_by_name = {g["name"].lower(): g for g in gems_list if g.get("name")}
    repoe_path = RAW_REPOE_ROOT / "skill_gems.json"
    repoe_gems = json.loads(repoe_path.read_text(encoding="utf-8")) if repoe_path.is_file() else {}
    return pob_by_id, pob_by_name, repoe_gems


@lru_cache(maxsize=1)
def load_unique_raw_texts() -> dict[str, str]:
    """Load unique item raw PoB text keyed by lowercase item name."""
    uniques_dir = PROCESSED_ROOT / "uniques"
    out: dict[str, str] = {}
    if not uniques_dir.is_dir():
        return out
    for f in sorted(uniques_dir.glob("*.json")):
        if f.name == "index.json":
            continue
        entries = json.loads(f.read_text(encoding="utf-8"))
        for u in (entries if isinstance(entries, list) else entries.values()):
            name = str(u.get("name") or "").strip()
            raw = str(u.get("raw_text") or "").strip()
            if name and raw:
                out[name.lower()] = raw
    return out


def resolve_gem_meta(gem_id: str) -> dict[str, str]:
    """Resolve a .build gem BaseItemTypes ID to PoB2 XML <Gem> attributes."""
    pob_by_id, pob_by_name, repoe_gems = _load_gem_tables()
    rg = repoe_gems.get(gem_id) or {}
    display_name = str((rg.get("base_item") or {}).get("display_name") or "").strip()
    grants = rg.get("grants_skills") or []
    repoe_skill = str(grants[0]) if grants else ""
    hit = pob_by_id.get(gem_id) or (pob_by_name.get(display_name.lower()) if display_name else None)
    if hit:
        return {
            "nameSpec": str(hit.get("name") or display_name or gem_id),
            "skillId": str(hit.get("granted_effect_id") or repoe_skill),
            "gemId": str(hit.get("id") or gem_id),
            "variantId": str(hit.get("variant_id") or ""),
        }
    return {
        "nameSpec": display_name or gem_id.rsplit("/", 1)[-1],
        "skillId": repoe_skill,
        "gemId": gem_id,
        "variantId": "",
    }


def resolve_build_identity(build_data: dict[str, Any]) -> tuple[str, str, int, int, str, str]:
    """Resolve className, ascendClassName, PoB IDs, and tree start node numbers."""
    ref = load_ref_data()
    asc_raw = str(build_data.get("ascendancy") or "").strip()
    class_name = "Warrior"
    ascend_name = "None"
    asc_internal = ""

    if asc_raw in ref.asc_id_to_class:
        asc_internal = asc_raw
        class_name = ref.asc_id_to_class[asc_raw]
        ca_path = PROCESSED_ROOT / "passives" / "classes_ascendancies.json"
        if ca_path.is_file():
            ca = json.loads(ca_path.read_text(encoding="utf-8"))
            for cls in ca.get("classes") or []:
                for asc in cls.get("ascendancies") or []:
                    if asc.get("internal_id") == asc_raw:
                        ascend_name = str(asc.get("name") or "None")
    elif asc_raw in ref.valid_classes:
        class_name = asc_raw

    class_id, ascend_id = _resolve_class_and_asc(class_name, ascend_name, PROCESSED_ROOT)
    return (
        class_name,
        ascend_name,
        class_id,
        ascend_id,
        ref.class_starts.get(class_name, ""),
        ref.asc_starts.get(asc_internal, ""),
    )


def format_build_notes(build_data: dict[str, Any], stages: list[tuple[int, int, int, str]]) -> str:
    """Format concise, non-repetitive PoB2 <Notes> grouped by milestones, skills, and gear brackets."""
    ref = load_ref_data()
    errors: list[str] = []
    lines: list[str] = [str(build_data.get("name") or "Build")]
    desc = str(build_data.get("description") or "").strip()
    if desc:
        lines.append(desc)

    lines.append("\n=== Progression Milestones ===")
    for _, lo, hi, title in stages:
        items: list[str] = []
        for sk in build_data.get("skills") or []:
            sid = sk if isinstance(sk, str) else str(sk.get("id") or "")
            iv = parse_level_interval(None if isinstance(sk, str) else sk.get("level_interval"), "s", errors)
            if sid and iv is not None and lo <= max(1, iv[0]) <= hi:
                nm = resolve_gem_meta(sid)["nameSpec"]
                items.append(f"  + Skill: {nm} (Lv {iv[0]}-{iv[1]})")
        for p in build_data.get("passives") or []:
            if not isinstance(p, dict):
                continue
            iv = parse_level_interval(p.get("level_interval"), "p", errors)
            if iv is None or max(1, iv[0]) != lo:
                continue
            plain = strip_markup(str(p.get("additional_text") or "")).strip()
            if not plain or re.search(r"\b(?:strength|dexterity|intelligence)\s*\+5\b", plain, re.I):
                continue
            num = ref.str_to_num.get(str(p.get("id") or ""))
            node_name = str((ref.nodes.get(num) or {}).get("name") or p.get("id") or "")
            items.append(f"  + Passive ({node_name}): {plain}")
        if items:
            lines.append(f"{title}:")
            lines.extend(items)

    lines.append("\n=== Skills Overview ===")
    for sk in build_data.get("skills") or []:
        sid = sk if isinstance(sk, str) else str(sk.get("id") or "")
        iv = parse_level_interval(None if isinstance(sk, str) else sk.get("level_interval"), "s", errors)
        if not sid or iv is None:
            continue
        nm = resolve_gem_meta(sid)["nameSpec"]
        plain = "" if isinstance(sk, str) else strip_markup(str(sk.get("additional_text") or "")).strip()
        lines.append(f"- [Lv {iv[0]}-{iv[1]}] {nm}" + (f": {plain}" if plain else ""))

    brackets: dict[tuple[int, int], list[str]] = {}
    for sl in build_data.get("inventory_slots") or []:
        if not isinstance(sl, dict):
            continue
        iv = parse_level_interval(sl.get("level_interval"), "slot", errors)
        if iv is None:
            continue
        inv_id = str(sl.get("inventory_id") or "")
        slot_label = SLOT_MAP.get(inv_id, inv_id)
        plain = strip_markup(str(sl.get("additional_text") or "")).strip()
        u_name = str(sl.get("unique_name") or "").strip()
        if not plain and not u_name:
            continue
        text = plain or f"Unique: {u_name}"
        brackets.setdefault(iv, []).append(f"[{slot_label}]\n{text}")

    if brackets:
        lines.append("\n=== Gear Priorities ===")
        for (b_lo, b_hi) in sorted(brackets):
            lines.append(f"--- Lv {b_lo}-{b_hi} ---")
            lines.extend(brackets[(b_lo, b_hi)])

    return "\n".join(lines).strip()
