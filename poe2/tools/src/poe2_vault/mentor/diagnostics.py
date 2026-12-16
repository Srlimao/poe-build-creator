"""Character Mentor diagnostics, fingerprinting, and level/gear diffing."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from poe2_vault.pob.inspector import inspect_pob_xml
from poe2_vault.mentor.models import CharacterDiffEntry, DiagnosticItem, SlotStatus

INVENTORY_TO_POB_SLOT = {
    "Weapon": "Weapon 1",
    "Offhand": "Weapon 2",
    "Helm": "Helmet",
    "BodyArmour": "Body Armour",
    "Gloves": "Gloves",
    "Boots": "Boots",
    "Amulet": "Amulet",
    "Ring": "Ring 1",
    "Ring2": "Ring 2",
    "Ring3": "Ring 3",
    "Belt": "Belt",
}


def _unwrap_char(char_payload: dict[str, Any]) -> dict[str, Any]:
    raw = char_payload.get("character")
    return raw if isinstance(raw, dict) else char_payload


def build_character_fingerprint(char_payload: dict[str, Any]) -> str:
    """Compute a deterministic fingerprint across level, gear, passives, and skills."""
    char = _unwrap_char(char_payload)
    equip_sigs = sorted(
        f"{e.get('inventoryId')}:{e.get('id')}:{e.get('name')}:{e.get('typeLine')}"
        for e in (char.get("equipment") or [])
        if isinstance(e, dict)
    )
    skill_sigs = sorted(
        f"{s.get('typeLine')}:{len(s.get('socketedItems') or [])}"
        for s in (char.get("skills") or [])
        if isinstance(s, dict)
    )
    passives = char.get("passives") or {}
    payload = {
        "level": int(char.get("level") or 0),
        "class": str(char.get("class") or ""),
        "equip": equip_sigs,
        "skills": skill_sigs,
        "hashes": sorted(passives.get("hashes") or []),
    }
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return digest[:16]


def extract_character_snapshot(char_payload: dict[str, Any]) -> dict[str, Any]:
    """Extract compact snapshot for UI slot state and level/gear diff tracking."""
    char = _unwrap_char(char_payload)
    equipped: dict[str, dict[str, Any]] = {}
    for item in char.get("equipment") or []:
        if not isinstance(item, dict):
            continue
        pob_slot = INVENTORY_TO_POB_SLOT.get(str(item.get("inventoryId") or ""))
        if not pob_slot:
            continue
        name = str(item.get("name") or "").strip()
        type_line = str(item.get("typeLine") or "").strip()
        display = f"{name}, {type_line}" if name else type_line
        frame_type = int(item.get("frameType") or 0)
        equipped[pob_slot] = {
            "id": str(item.get("id") or ""),
            "display": display,
            "rarity": "UNIQUE" if frame_type in (3, 14) else ("RARE" if frame_type in (2, 13) else "MAGIC"),
            "is_unique": frame_type in (3, 14),
        }
    return {
        "name": str(char.get("name") or ""),
        "level": int(char.get("level") or 1),
        "class": str(char.get("class") or ""),
        "league": str(char.get("league") or ""),
        "equipped": equipped,
    }


def build_slot_statuses(snapshot: dict[str, Any], existing: dict[str, SlotStatus] | None = None) -> dict[str, SlotStatus]:
    """Sync slot metadata (equipped item, unique lock) while preserving scan history."""
    equipped = snapshot.get("equipped") or {}
    out: dict[str, SlotStatus] = {}
    for slot, prev in (existing or {}).items():
        eq = equipped.get(slot)
        out[slot] = SlotStatus(
            slot=slot,
            equipped_name=eq["display"] if eq else "",
            equipped_rarity=eq["rarity"] if eq else "",
            is_unique=bool(eq and eq["is_unique"]),
            skipped_reason=prev.skipped_reason,
            last_scanned_at=prev.last_scanned_at,
            matched_total=prev.matched_total,
            best_score_pct=prev.best_score_pct,
            trade_url=prev.trade_url,
        )
    return out


def compute_character_diff(prev: dict[str, Any] | None, cur: dict[str, Any], timestamp: str) -> CharacterDiffEntry | None:
    """Return a concise change entry if character level or equipped gear changed."""
    if not prev or prev.get("name") != cur.get("name"):
        return None
    changes: list[str] = []
    if int(cur.get("level") or 0) != int(prev.get("level") or 0):
        changes.append(f"Level {prev.get('level')} -> {cur.get('level')}")
    prev_eq = prev.get("equipped") or {}
    cur_eq = cur.get("equipped") or {}
    for slot in sorted(set(prev_eq) | set(cur_eq)):
        p_item = prev_eq.get(slot)
        c_item = cur_eq.get(slot)
        if (p_item or {}).get("id") != (c_item or {}).get("id"):
            old_lbl = (p_item or {}).get("display") or "Empty"
            new_lbl = (c_item or {}).get("display") or "Empty"
            changes.append(f"{slot}: {old_lbl} -> {new_lbl}")
    if not changes:
        return None
    return CharacterDiffEntry(timestamp=timestamp, summary=", ".join(changes[:3]), changes=changes)


def run_character_diagnostics(
    char_payload: dict[str, Any],
    pob_xml: str | None,
    calc: dict[str, Any] | None,
    fallback_reason: str | None = None,
) -> list[DiagnosticItem]:
    """Analyze character survivability, Spirit, empty sockets, and PoB2 1.0 parity gaps."""
    char = _unwrap_char(char_payload)
    level = int(char.get("level") or 1)
    items: list[DiagnosticItem] = []

    if calc:
        defn = calc.get("defence") or {}
        for res_key, label in (("FireResist", "Fire"), ("ColdResist", "Cold"), ("LightningResist", "Lightning")):
            val = float(defn.get(res_key) or 0.0)
            if val < 75.0:
                sev = "error" if (level >= 60 and val < 50.0) else "warn"
                items.append(DiagnosticItem(
                    id=f"res_{label.lower()}",
                    severity=sev,  # type: ignore[arg-type]
                    category="Resistances",
                    title=f"Uncapped {label} Resistance ({val:.0f}%)",
                    detail=f"Target 75% cap (missing {75.0 - val:.0f}%).",
                ))

        chaos = float(defn.get("ChaosResist") or 0.0)
        if chaos < 0.0 or (level >= 65 and chaos < 35.0):
            items.append(DiagnosticItem(
                id="res_chaos",
                severity="warn",
                category="Resistances",
                title=f"Low Chaos Resistance ({chaos:.0f}%)",
                detail="Chaos deals 2x damage to Energy Shield; aim for >= 0% (35%+ in endgame).",
            ))

        spirit_unres = float(defn.get("SpiritUnreserved") or 0.0)
        if spirit_unres < 0.0:
            items.append(DiagnosticItem(
                id="spirit_deficit",
                severity="error",
                category="Spirit",
                title=f"Spirit Deficit ({spirit_unres:.0f})",
                detail="Reserved Spirit exceeds total Spirit; check quest rewards or Sceptre/Amulet.",
            ))

        pool = float(defn.get("Life") or 0.0) + float(defn.get("EnergyShield") or 0.0)
        target_pool = max(600.0, level * 25.0)
        if pool < target_pool:
            items.append(DiagnosticItem(
                id="low_pool",
                severity="warn",
                category="Survivability",
                title=f"Low Life + ES Pool ({pool:.0f})",
                detail=f"At Lv {level}, aim for at least {target_pool:.0f}+ combined Life/ES.",
            ))

    # Empty rune/augment sockets on equipped gear
    empty_slots: list[str] = []
    for eq in char.get("equipment") or []:
        if not isinstance(eq, dict):
            continue
        pob_slot = INVENTORY_TO_POB_SLOT.get(str(eq.get("inventoryId") or ""))
        if not pob_slot:
            continue
        sockets = eq.get("sockets") or []
        socketed = eq.get("socketedItems") or []
        if len(sockets) > len(socketed):
            empty_slots.append(f"{pob_slot} ({len(sockets) - len(socketed)})")
    if empty_slots:
        items.append(DiagnosticItem(
            id="empty_sockets",
            severity="info",
            category="Gear",
            title="Empty Rune Sockets",
            detail="Unsocketed gear: " + ", ".join(empty_slots),
        ))

    # Unparsed 1.0 gear or skills between character.json and PoB2 XML
    if pob_xml:
        info = inspect_pob_xml(pob_xml, name=str(char.get("name") or "Char"))
        pob_items = info.get("items") or {}
        missing_slots = [
            f"{INVENTORY_TO_POB_SLOT[str(eq.get('inventoryId'))]} ({eq.get('typeLine')})"
            for eq in (char.get("equipment") or [])
            if isinstance(eq, dict)
            and str(eq.get("inventoryId") or "") in INVENTORY_TO_POB_SLOT
            and INVENTORY_TO_POB_SLOT[str(eq.get("inventoryId"))] not in pob_items
        ]
        pob_gem_names = {
            str(g.get("name") or "").lower()
            for sg in (info.get("skills") or [])
            for g in (sg.get("gems") or [])
        }
        missing_skills = [
            str(s.get("typeLine"))
            for s in (char.get("skills") or [])
            if isinstance(s, dict) and s.get("typeLine") and str(s.get("typeLine")).lower() not in pob_gem_names
        ]
        if missing_slots or missing_skills:
            parts = []
            if missing_slots:
                parts.append("Gear: " + ", ".join(missing_slots))
            if missing_skills:
                parts.append("Skills: " + ", ".join(missing_skills))
            items.append(DiagnosticItem(
                id="unparsed_1_0",
                severity="warn",
                category="PoB2 1.0 Gap",
                title="Items/Skills Not Yet Parsed by PoB2",
                detail="; ".join(parts),
            ))

    if fallback_reason:
        items.append(DiagnosticItem(
            id="zero_dps_fallback",
            severity="info",
            category="Scoring",
            title="Auto-Weighted for Defence",
            detail=fallback_reason,
        ))
    return items
