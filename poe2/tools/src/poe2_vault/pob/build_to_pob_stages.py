"""Stage detection, blended-overlap helpers, tree-skill sources, and ConfigSet generation."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from typing import Any

from poe2_vault.pob.build_planner_data import infer_node_ascendancy, load_ref_data, parse_level_interval
from poe2_vault.pob.build_to_pob_lookup import SLOT_MAP, get_slot_entries, strip_markup

_EMPTY_SLOT_RE = re.compile(
    r"\b(?:must\s+be\s+empty|leave\s+(?:this\s+slot\s+)?empty|keep\s+empty|"
    r"unarmed\s*\(?empty\)?|empty\s*\(?unarmed\)?|no\s+weapon)\b|^\s*empty\b",
    re.I,
)
_ROMAN_TIER_RE = re.compile(r"\s+(?:I|II|III|IV|V)$")

_UTILITY_SKILLS = frozenset({
    "blasphemy", "withering presence", "convalescence", "war banner", "sigil of power",
    "intimidate", "despair", "enfeeble", "temporal chains", "elemental weakness",
    "flammability", "conductivity", "hypothermia", "vulnerability", "alchemist's boon",
    "herald of ash", "herald of ice", "herald of thunder", "herald of blood",
    "herald of plague", "wind dancer", "combat frenzy", "ghost dance", "grim feast", "blink",
})


def detect_progression_stages(build_data: dict[str, Any]) -> list[tuple[int, int, int, str]]:
    """Detect contiguous progression stages (idx, lo, hi, title) from .build intervals.

    Prefers main-tree passive bracket starts when >= 2 exist so ascendancy trial levels
    (which often open mid-stage) do not fragment the loadout list.
    """
    ref = load_ref_data()
    errors: list[str] = []
    main_starts: set[int] = set()
    all_passive_starts: set[int] = set()
    for p in build_data.get("passives") or []:
        pid = p if isinstance(p, str) else str(p.get("id") or "")
        iv = parse_level_interval(p.get("level_interval") if isinstance(p, dict) else None, "p", errors)
        if iv is None:
            continue
        start = max(1, iv[0])
        all_passive_starts.add(start)
        num = ref.str_to_num.get(pid) if pid else None
        node_obj = (ref.nodes.get(num) or {}) if num else {}
        if not infer_node_ascendancy(node_obj):
            main_starts.add(start)

    if len(main_starts) >= 2:
        starts = sorted(main_starts)
    elif len(all_passive_starts) >= 2:
        starts = sorted(all_passive_starts)
    else:
        starts = sorted(all_passive_starts)
        by_slot: dict[str, set[tuple[int, int]]] = {}
        slot_starts: set[int] = set()
        for sl in get_slot_entries(build_data):
            if not isinstance(sl, dict):
                continue
            iv = parse_level_interval(sl.get("level_interval"), "slot", errors)
            pob_slot = SLOT_MAP.get(str(sl.get("inventory_id") or ""))
            if iv is None or not pob_slot or pob_slot.startswith(("Flask", "Charm")):
                continue
            by_slot.setdefault(pob_slot, set()).add((max(1, iv[0]), iv[1]))
            slot_starts.add(max(1, iv[0]))
        if any(len(ivs) >= 2 for ivs in by_slot.values()) and len(slot_starts) >= 2:
            starts = sorted(slot_starts)
        else:
            bounded_skill_starts = {
                max(1, iv[0])
                for sk in (build_data.get("skills") or [])
                if (iv := parse_level_interval(None if isinstance(sk, str) else sk.get("level_interval"), "s", errors))
                is not None and iv[1] < 100
            }
            if len(bounded_skill_starts) >= 2:
                starts = sorted(bounded_skill_starts)
            elif not starts:
                starts = [1]

    stages: list[tuple[int, int, int, str]] = []
    for idx, lo in enumerate(starts, start=1):
        hi = starts[idx] - 1 if idx < len(starts) else 100
        stages.append((idx, lo, hi, f"Stage {idx} (Lv {lo}-{hi})"))
    return stages


def is_empty_slot_entry(slot_entry: dict[str, Any]) -> bool:
    """Return True when a .build slot entry explicitly asks to stay empty/unarmed."""
    if str(slot_entry.get("unique_name") or "").strip():
        return False
    plain = strip_markup(str(slot_entry.get("additional_text") or "")).strip()
    if not plain:
        return False
    header_lines: list[str] = []
    for ln in plain.splitlines():
        s = ln.strip()
        if not s:
            continue
        if "stat priority" in s.lower() or s.startswith("---"):
            break
        header_lines.append(s)
        if len(header_lines) >= 2:
            break
    header = " ".join(header_lines)
    return bool(header and _EMPTY_SLOT_RE.search(header))


def support_family_key(name_spec: str) -> str:
    """Normalize tiered support names (e.g. 'Rapid Attacks II') to a shared family key."""
    return _ROMAN_TIER_RE.sub("", name_spec.strip()).lower()


@lru_cache(maxsize=1)
def _tree_granted_skill_index() -> dict[str, tuple[str, ...]]:
    ref = load_ref_data()
    by_skill: dict[str, list[str]] = {}

    def _record(num: str, gs: Any) -> None:
        if not isinstance(gs, dict):
            return
        name = str(gs.get("baseType") or gs.get("typeLine") or "").strip().lower()
        if name:
            bucket = by_skill.setdefault(name, [])
            if num not in bucket:
                bucket.append(num)

    for num, node in ref.nodes.items():
        if not isinstance(node, dict):
            continue
        _record(num, node.get("grantedSkill"))
        for ve in node.get("variantEffects") or []:
            if isinstance(ve, dict):
                _record(num, ve.get("grantedSkill"))

    return {k: tuple(v) for k, v in by_skill.items()}


def resolve_tree_skill_source(skill_name: str, allocated_nodes: set[str] | None) -> str | None:
    """Return 'Tree:<nodeId>' when `skill_name` is granted by one of `allocated_nodes`."""
    if not skill_name or not allocated_nodes:
        return None
    candidates = _tree_granted_skill_index().get(skill_name.strip().lower())
    if not candidates:
        return None
    for num in candidates:
        if num in allocated_nodes:
            return f"Tree:{num}"
    return None


def append_config_sets(root: ET.Element, titles: list[str]) -> None:
    """Emit one <ConfigSet> per loadout title so PoB2 SyncLoadouts() links all 4 tabs."""
    cfg_titles = titles or ["Default"]
    cfg_el = ET.SubElement(root, "Config", attrib={"activeConfigSet": str(len(cfg_titles))})
    for idx, title in enumerate(cfg_titles, start=1):
        ET.SubElement(cfg_el, "ConfigSet", attrib={"id": str(idx), "title": title})


def select_main_socket_group(skills_el: ET.Element) -> str:
    """Pick the best 1-based mainSocketGroup index on the active SkillSet."""
    active_id = skills_el.attrib.get("activeSkillSet", "1")
    ss_el = next((s for s in skills_el.findall("SkillSet") if s.attrib.get("id") == active_id), None)
    if ss_el is None:
        return "1"
    best_score = (-1, -1, 0)
    best_idx = "1"
    for idx, grp in enumerate(ss_el.findall("Skill"), start=1):
        gems = grp.findall("Gem")
        if not gems:
            continue
        first_name = (gems[0].attrib.get("nameSpec") or "").strip().lower()
        is_utility = first_name in _UTILITY_SKILLS or "mark" in first_name.split()
        score = (0 if is_utility else 1, len(gems), -idx)
        if score > best_score:
            best_score = score
            best_idx = str(idx)
    return best_idx
