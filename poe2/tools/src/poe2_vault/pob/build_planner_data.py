"""Reference data loading and helper checks for PoE2 Build Planner .build JSON files."""

from __future__ import annotations

import json
import re
from collections import deque
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from poe2_vault.extract.gem_obtainability import build_unobtainable_base_ids
from poe2_vault.paths import PROCESSED_ROOT, RAW_GGG_TREE_ROOT, RAW_REPOE_ROOT

ALLOWED_ROOT_KEYS = frozenset({
    "name",
    "author",
    "description",
    "ascendancy",
    "passives",
    "skills",
    "inventory_slots",
})

VALID_INVENTORY_IDS = frozenset({
    "Weapon1", "Offhand1", "Weapon2", "Offhand2",
    "Helm1", "BodyArmour1", "Gloves1", "Boots1",
    "Amulet1", "Ring1", "Ring2", "Ring3", "Belt1",
    "Flask1",
})

KNOWN_MARKUP_TAGS = frozenset({
    "r", "b", "i", "u", "s", "m", "l",
    "red", "orange", "yellow", "green", "blue", "indigo", "violet",
    "black", "white", "grey", "bronze", "silver", "gold",
})

_MARKUP_OPEN_RE = re.compile(r"<([a-zA-Z0-9_(),\s]+)>\{")
_ASC_NODE_RE = re.compile(r"^Ascendancy([A-Za-z]+\d+[a-z]?)(?:Small|Notable|Start)")


@dataclass(frozen=True)
class BuildPlannerRefData:
    str_to_num: dict[str, str]
    nodes: dict[str, dict[str, Any]]
    adj: dict[str, set[str]]
    class_starts: dict[str, str]
    asc_starts: dict[str, str]
    valid_classes: frozenset[str]
    valid_ascendancies: frozenset[str]
    asc_name_to_id: dict[str, str]
    asc_id_to_class: dict[str, str]
    base_items: dict[str, dict[str, Any]]
    unique_names: frozenset[str]
    unobtainable_gem_ids: frozenset[str] = frozenset()


def infer_node_ascendancy(node: dict[str, Any]) -> str | None:
    """Return ascendancy internal ID (e.g. 'Ranger1') for an ascendancy node, else None."""
    asc = node.get("ascendancyId")
    if isinstance(asc, str) and asc:
        return asc
    nid = str(node.get("id") or "")
    m = _ASC_NODE_RE.match(nid)
    return m.group(1) if m else None


@lru_cache(maxsize=1)
def load_ref_data() -> BuildPlannerRefData:
    """Load official GGG 1.0 tree, RePoE base items/uniques, and class/ascendancy tables."""
    tree_path = RAW_GGG_TREE_ROOT / "data.json"
    if not tree_path.is_file():
        raise FileNotFoundError(f"Missing GGG tree JSON at {tree_path}. Run poe2-sync first.")
    gtree = json.loads(tree_path.read_text(encoding="utf-8"))
    raw_nodes: dict[str, dict[str, Any]] = gtree.get("nodes") or {}

    str_to_num: dict[str, str] = {}
    adj: dict[str, set[str]] = {}
    asc_starts: dict[str, str] = {}
    class_idx_to_start: dict[int, str] = {}

    for k, node in raw_nodes.items():
        sid = node.get("id")
        if isinstance(sid, str) and sid:
            str_to_num[sid] = k
        if not node.get("isMastery") and sid != "root":
            nbrs = adj.setdefault(k, set())
            for nb in (node.get("in") or []) + (node.get("out") or []):
                nb_s = str(nb)
                nb_node = raw_nodes.get(nb_s) or {}
                if nb_node.get("isMastery") or nb_node.get("id") == "root":
                    continue
                nbrs.add(nb_s)
                adj.setdefault(nb_s, set()).add(k)
        for cidx in node.get("classStartIndex") or []:
            class_idx_to_start[int(cidx)] = k
        if node.get("isAscendancyStart"):
            asc = infer_node_ascendancy(node)
            if asc:
                asc_starts[asc] = k

    ca_path = PROCESSED_ROOT / "passives" / "classes_ascendancies.json"
    ca = json.loads(ca_path.read_text(encoding="utf-8")) if ca_path.is_file() else {}
    valid_classes: set[str] = set()
    valid_ascendancies: set[str] = set()
    asc_name_to_id: dict[str, str] = {}
    asc_id_to_class: dict[str, str] = {}
    class_starts: dict[str, str] = {}

    for cls in ca.get("classes") or []:
        cname = cls.get("name", "")
        cid = cls.get("class_id")
        if cname:
            valid_classes.add(cname)
            if cid is not None and int(cid) in class_idx_to_start:
                class_starts[cname] = class_idx_to_start[int(cid)]
        for asc in cls.get("ascendancies") or []:
            iid = asc.get("internal_id", "")
            aname = asc.get("name", "")
            if iid:
                valid_ascendancies.add(iid)
                if cname:
                    asc_id_to_class[iid] = cname
                if aname:
                    asc_name_to_id[aname.lower()] = iid

    bi_path = RAW_REPOE_ROOT / "base_items.json"
    base_items = json.loads(bi_path.read_text(encoding="utf-8")) if bi_path.is_file() else {}

    uq_path = RAW_REPOE_ROOT / "uniques.json"
    uq_raw = json.loads(uq_path.read_text(encoding="utf-8")) if uq_path.is_file() else {}
    unique_names: set[str] = set()
    if isinstance(uq_raw, dict):
        for v in uq_raw.values():
            if isinstance(v, dict) and v.get("name"):
                unique_names.add(str(v["name"]))
    elif isinstance(uq_raw, list):
        for v in uq_raw:
            if isinstance(v, dict) and v.get("name"):
                unique_names.add(str(v["name"]))

    return BuildPlannerRefData(
        str_to_num=str_to_num,
        nodes=raw_nodes,
        adj=adj,
        class_starts=class_starts,
        asc_starts=asc_starts,
        valid_classes=frozenset(valid_classes),
        valid_ascendancies=frozenset(valid_ascendancies),
        asc_name_to_id=asc_name_to_id,
        asc_id_to_class=asc_id_to_class,
        base_items=base_items,
        unique_names=frozenset(unique_names),
        unobtainable_gem_ids=build_unobtainable_base_ids(RAW_REPOE_ROOT, PROCESSED_ROOT),
    )


def parse_level_interval(val: Any, ctx: str, errors: list[str]) -> tuple[int, int] | None:
    """Validate and normalize level_interval (`uint` or `[min, max]`) to `(min, max)`."""
    if val is None:
        return (0, 100)
    if isinstance(val, int) and not isinstance(val, bool):
        if 0 <= val <= 100:
            return (val, 100)
        errors.append(f"{ctx}: level_interval {val} out of range 0..100.")
        return None
    if isinstance(val, list) and len(val) == 2 and all(isinstance(x, int) and not isinstance(x, bool) for x in val):
        lo, hi = val
        if 0 <= lo <= hi <= 100:
            return (lo, hi)
        errors.append(f"{ctx}: level_interval [{lo}, {hi}] must satisfy 0 <= min <= max <= 100.")
        return None
    errors.append(f"{ctx}: invalid level_interval {val!r}; expected uint or [min, max].")
    return None


def check_markup(text: Any, ctx: str, errors: list[str], warnings: list[str]) -> None:
    """Verify PoE2 Build Planner markup tags and balanced braces in additional_text."""
    if text is None:
        return
    if not isinstance(text, str):
        errors.append(f"{ctx}: additional_text must be a string.")
        return
    for m in _MARKUP_OPEN_RE.finditer(text):
        tag = m.group(1).strip()
        if tag in KNOWN_MARKUP_TAGS:
            continue
        if re.fullmatch(r"rgb\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*\)", tag):
            continue
        warnings.append(f"{ctx}: unrecognized markup tag <{tag}>.")
    depth = 0
    for ch in text:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                errors.append(f"{ctx}: unmatched closing '}}' in additional_text.")
                return
    if depth != 0:
        errors.append(f"{ctx}: unclosed '{{' in additional_text markup.")
    stripped = _MARKUP_OPEN_RE.sub("", text)
    if "<" in stripped or ">" in stripped:
        errors.append(f"{ctx}: bare '<' or '>' found outside markup tags in additional_text.")


def find_unreachable(
    start_keys: list[str],
    allocated_nums: set[str],
    adj: dict[str, set[str]],
) -> set[str]:
    """Return subset of `allocated_nums` not reachable from `start_keys`."""
    if not allocated_nums:
        return set()
    allowed = allocated_nums | set(start_keys)
    seen = set(start_keys)
    q = deque(start_keys)
    while q:
        u = q.popleft()
        for v in adj.get(u, ()):
            if v in allowed and v not in seen:
                seen.add(v)
                q.append(v)
    return allocated_nums - seen
