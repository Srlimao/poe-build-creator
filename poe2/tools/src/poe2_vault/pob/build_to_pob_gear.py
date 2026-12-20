"""Synthesize legal, stage-scaled rare PoB2 item text from .build inventory_slots notes."""

from __future__ import annotations

import json
import re
import sqlite3
from functools import lru_cache
from typing import Any

from poe2_vault.index.query_mods import _eval_spawn_weight
from poe2_vault.paths import INDEX_DB_PATH, PROCESSED_ROOT, RAW_REPOE_ROOT
from poe2_vault.pob.build_to_pob_gear_rules import (
    ARMOUR_DEFAULTS,
    CASTER_ITEM_CLASSES,
    CASTER_WEAPON_DEFAULTS,
    CLASS_TO_POB_SLOTS,
    ES_ARMOUR_DEFAULTS,
    HEADER_TAG_HINTS,
    MOD_PRIORITY_RULES,
    WEAPON_ARMOUR_SLOTS,
    WEAPON_DEFAULTS,
    extract_concrete_mod_lines,
)
from poe2_vault.pob.build_to_pob_lookup import strip_markup

_RANGE_RE = re.compile(r"\((\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\)")
_SKIP_LINE_RE = re.compile(r"^\s*(?:unique|chase\s*unique|pivot\s*unique|unique\s*alt|runes?:|anoint:|flasks?:|charms?:)", re.I)
_ANOINT_RE = re.compile(r"(?:anoint:\s*|allocates\s+)([^\n]+)", re.I)


def _roll_ranges(text: str) -> str:
    def _rep(m: re.Match[str]) -> str:
        a, b = m.group(1), m.group(2)
        mid = (float(a) + float(b)) / 2.0
        if "." in a or "." in b:
            return f"{mid:.1f}"
        return str(int(round(mid)))

    return _RANGE_RE.sub(_rep, text)


@lru_cache(maxsize=1)
def _load_explicit_and_mod_lookup() -> tuple[list[dict[str, Any]], dict[str, str]]:
    explicit: list[dict[str, Any]] = []
    by_id: dict[str, str] = {}
    if not INDEX_DB_PATH.is_file():
        return explicit, by_id
    conn = sqlite3.connect(INDEX_DB_PATH)
    try:
        for (raw,) in conn.execute(
            "SELECT data_json FROM mods WHERE pool = 'explicit' ORDER BY required_level DESC"
        ).fetchall():
            explicit.append(json.loads(raw))
        for mid, txt in conn.execute("SELECT mod_id, text FROM mods").fetchall():
            if mid and txt:
                by_id[mid] = txt
    finally:
        conn.close()
    return explicit, by_id


def _append_base(
    bases: list[dict[str, Any]],
    seen: set[str],
    name: str,
    item_class: str,
    drop_level: int,
    tags: list[str],
    implicits: list[str],
) -> None:
    slots = CLASS_TO_POB_SLOTS.get(item_class, ())
    if not name or not slots or name.lower() in seen:
        return
    seen.add(name.lower())
    bases.append({
        "name": name,
        "item_class": item_class,
        "drop_level": drop_level,
        "tags": tags,
        "slots": set(slots),
        "implicits": implicits,
    })


@lru_cache(maxsize=1)
def _load_base_index() -> tuple[list[dict[str, Any]], list[tuple[str, re.Pattern[str], dict[str, Any]]]]:
    bases: list[dict[str, Any]] = []
    seen: set[str] = set()
    _, mod_text_by_id = _load_explicit_and_mod_lookup()

    if INDEX_DB_PATH.is_file():
        conn = sqlite3.connect(INDEX_DB_PATH)
        conn.row_factory = sqlite3.Row
        try:
            for row in conn.execute("SELECT name, item_class, drop_level, tags_json, data_json FROM bases").fetchall():
                imp_raw = json.loads(row["data_json"]).get("implicits")
                imps = [imp_raw] if isinstance(imp_raw, str) and imp_raw.strip() else list(imp_raw or [])
                _append_base(bases, seen, str(row["name"] or "").strip(), str(row["item_class"] or ""),
                             int(row["drop_level"] or 1), list(json.loads(row["tags_json"] or "[]")), imps)
        finally:
            conn.close()

    rb_path = RAW_REPOE_ROOT / "base_items.json"
    if rb_path.is_file():
        for v in json.loads(rb_path.read_text(encoding="utf-8")).values():
            if v.get("release_state") != "released":
                continue
            reqs = v.get("requirements") or {}
            dl = max(int(v.get("drop_level") or 0), int(reqs.get("level") or 0), 1)
            imps = [mod_text_by_id[m] for m in (v.get("implicits") or []) if m in mod_text_by_id]
            _append_base(bases, seen, str(v.get("name") or "").strip(), str(v.get("item_class") or ""),
                         dl, list(v.get("tags") or []), imps)

    patterns = [
        (b["name"], re.compile(rf"(?<![A-Za-z0-9]){re.escape(b['name'])}(?![A-Za-z0-9])", re.I), b)
        for b in sorted(bases, key=lambda b: len(b["name"]), reverse=True)
    ]
    return bases, patterns


@lru_cache(maxsize=1)
def _load_notable_names() -> dict[str, str]:
    p = PROCESSED_ROOT / "passives" / "notables.json"
    if not p.is_file():
        return {}
    data = json.loads(p.read_text(encoding="utf-8"))
    items = data if isinstance(data, list) else data.values()
    return {str(n.get("name") or "").lower(): str(n.get("name") or "") for n in items if n.get("name")}


def _pick_base(plain_text: str, pob_slot: str, stage_hi: int) -> dict[str, Any] | None:
    bases, patterns = _load_base_index()
    lines = [ln.strip() for ln in plain_text.splitlines() if ln.strip()]
    header_lines: list[str] = []
    for ln in lines:
        if "stat priority" in ln.lower() or ln.startswith("---"):
            break
        header_lines.append(ln)
        if len(header_lines) >= 2:
            break
    header = " ".join(header_lines)

    matched: list[dict[str, Any]] = []
    for _, rx, b in patterns:
        if pob_slot in b["slots"] and rx.search(header):
            matched.append(b)
    if matched:
        under = [b for b in matched if b["drop_level"] <= stage_hi]
        return max(under, key=lambda b: b["drop_level"]) if under else min(matched, key=lambda b: b["drop_level"])

    compat = [b for b in bases if pob_slot in b["slots"] and b["drop_level"] <= stage_hi]
    if not compat:
        compat = [b for b in bases if pob_slot in b["slots"]]
    if not compat:
        return None
    h_low = header.lower()
    for hint, tag in HEADER_TAG_HINTS:
        if hint in h_low:
            tagged = [b for b in compat if tag in b["tags"]]
            if tagged:
                compat = tagged
                break
    return max(compat, key=lambda b: b["drop_level"])


def _find_best_mod(
    target: str,
    gen_type: str,
    base_obj: dict[str, Any],
    base_tags: set[str],
    ilvl: int,
    used_groups: set[str],
) -> dict[str, Any] | None:
    explicit, _ = _load_explicit_and_mod_lookup()
    is_text = target.startswith("%") and target.endswith("%")
    needle = target.strip("%").lower()
    for m in explicit:
        if int(m.get("level") or 1) > ilvl or m.get("generation_type") != gen_type:
            continue
        grp = str(m.get("mod_group") or "")
        if grp in used_groups:
            continue
        if is_text:
            if needle not in str(m.get("text") or "").lower():
                continue
        elif grp != target:
            continue
        ok, _ = _eval_spawn_weight(m, base_obj, base_tags)
        if ok:
            return m
    return None


def _synthesize_explicit_mods(plain_text: str, base_obj: dict[str, Any], ilvl: int) -> list[str]:
    base_tags = set(base_obj.get("tags") or [])
    lines = [ln.strip() for ln in plain_text.splitlines() if ln.strip()]
    prio_idx = next((i for i, ln in enumerate(lines) if "stat priority" in ln.lower()), None)
    scan_lines = lines[prio_idx + 1 :] if prio_idx is not None else (lines[1:] if len(lines) > 1 else lines)
    concrete = extract_concrete_mod_lines(scan_lines)
    if concrete:
        return concrete

    prefixes: list[dict[str, Any]] = []
    suffixes: list[dict[str, Any]] = []
    used_groups: set[str] = set()

    def _try_add(cands: tuple[tuple[str, str], ...]) -> None:
        for target, gen in cands:
            if (gen == "prefix" and len(prefixes) >= 3) or (gen == "suffix" and len(suffixes) >= 3):
                continue
            mod = _find_best_mod(target, gen, base_obj, base_tags, ilvl, used_groups)
            if mod:
                used_groups.add(str(mod.get("mod_group") or ""))
                (prefixes if gen == "prefix" else suffixes).append(mod)
                if "Resistance" not in target:
                    break

    for ln in scan_lines:
        if ln.startswith("---") or _SKIP_LINE_RE.match(ln):
            continue
        for pattern, cands in MOD_PRIORITY_RULES:
            if re.search(pattern, ln, re.I):
                _try_add(cands)

    if len(prefixes) + len(suffixes) < 2:
        if base_obj.get("item_class") in CASTER_ITEM_CLASSES:
            defaults = CASTER_WEAPON_DEFAULTS
        elif "weapon" in base_tags:
            defaults = WEAPON_DEFAULTS
        elif "int_armour" in base_tags or "focus" in base_tags:
            defaults = ES_ARMOUR_DEFAULTS
        else:
            defaults = ARMOUR_DEFAULTS
        for target, gen in defaults:
            if len(prefixes) + len(suffixes) >= 4:
                break
            _try_add(((target, gen),))

    out_lines: list[str] = []
    for mod in (*prefixes, *suffixes):
        for sub in str(mod.get("text") or "").split(" | "):
            sub = _roll_ranges(sub.strip())
            if sub:
                out_lines.append(sub)
    return out_lines


def synthesize_rare_item_text(
    slot_entry: dict[str, Any],
    pob_slot: str,
    stage_hi: int,
    stage_idx: int,
) -> str | None:
    """Synthesize legal PoB2 Rare item text for a .build inventory_slots entry."""
    if pob_slot.startswith(("Flask", "Charm")):
        return None
    plain = strip_markup(str(slot_entry.get("additional_text") or "")).strip()
    if not plain:
        return None
    base_obj = _pick_base(plain, pob_slot, stage_hi)
    if not base_obj:
        return None

    ilvl = min(82, max(10, stage_hi))
    implicits: list[str] = []
    for raw_imp in base_obj.get("implicits") or []:
        for line in str(raw_imp).splitlines():
            rolled = _roll_ranges(line.strip())
            if rolled:
                implicits.append(rolled)

    if pob_slot == "Amulet":
        m = _ANOINT_RE.search(plain)
        if m:
            notables = _load_notable_names()
            raw_cand = re.split(r"\s+or\s+|,|/|\(", m.group(1), maxsplit=1)[0].strip().lower()
            if raw_cand in notables:
                implicits.append(f"Allocates {notables[raw_cand]}")

    explicits = _synthesize_explicit_mods(plain, base_obj, ilvl)
    if not explicits and not implicits:
        return None

    quality = 20 if (stage_hi >= 41 and pob_slot in WEAPON_ARMOUR_SLOTS) else 0
    lines = [
        "Rarity: RARE",
        f"Stage {stage_idx} {base_obj['name']}",
        base_obj["name"],
        f"Quality: {quality}",
        f"Item Level: {ilvl}",
        f"Implicits: {len(implicits)}",
        *implicits,
        *explicits,
    ]
    return "\n".join(lines)
