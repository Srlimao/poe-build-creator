"""Convert PoE2 In-Game Build Planner (.build) JSON into multi-stage PoB2 XML."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from poe2_vault.pob.build_planner_data import infer_node_ascendancy, load_ref_data, parse_level_interval
from poe2_vault.pob.build_to_pob_gear import synthesize_rare_item_text
from poe2_vault.pob.build_to_pob_lookup import (
    SLOT_MAP,
    detect_progression_stages,
    format_build_notes,
    load_unique_raw_texts,
    resolve_build_identity,
    resolve_gem_meta,
    strip_markup,
)
from poe2_vault.pob.xml_builder import DEFAULT_TARGET_VERSION, DEFAULT_TREE_VERSION


def _append_tree_specs(
    root: ET.Element,
    build_data: dict[str, Any],
    stages: list[tuple[int, int, int, str]],
    identity: tuple[str, str, int, int, str, str],
    tree_version: str,
) -> None:
    ref = load_ref_data()
    _, _, class_id, ascend_id, class_start, asc_start = identity
    tree_el = ET.SubElement(root, "Tree", attrib={"activeSpec": str(len(stages))})
    errors: list[str] = []

    for _, _, hi, title in stages:
        node_nums: list[str] = [class_start] if class_start else []
        seen = set(node_nums)
        has_asc = False
        ws1: list[str] = []
        ws2: list[str] = []
        str_nodes: list[str] = []
        dex_nodes: list[str] = []
        int_nodes: list[str] = []

        for entry in build_data.get("passives") or []:
            pid = entry if isinstance(entry, str) else str(entry.get("id") or "")
            iv = parse_level_interval(None if isinstance(entry, str) else entry.get("level_interval"), "p", errors)
            if not pid or iv is None or not (iv[0] <= hi <= iv[1]):
                continue
            num = ref.str_to_num.get(pid)
            if not num:
                continue
            if infer_node_ascendancy(ref.nodes.get(num) or {}):
                has_asc = True
            if num not in seen:
                seen.add(num)
                node_nums.append(num)
            if isinstance(entry, dict):
                ws = entry.get("weapon_set")
                if ws == 1:
                    ws1.append(num)
                elif ws == 2:
                    ws2.append(num)
                plain = strip_markup(str(entry.get("additional_text") or "")).lower()
                if re.search(r"\bstrength\b", plain) and "+5" in plain:
                    str_nodes.append(num)
                elif re.search(r"\bdexterity\b", plain) and "+5" in plain:
                    dex_nodes.append(num)
                elif re.search(r"\bintelligence\b", plain) and "+5" in plain:
                    int_nodes.append(num)

        if has_asc and asc_start and asc_start not in seen:
            idx = 1 if class_start and node_nums else 0
            node_nums.insert(idx, asc_start)

        spec = ET.SubElement(
            tree_el,
            "Spec",
            attrib={
                "title": title,
                "treeVersion": tree_version,
                "classId": str(class_id),
                "ascendClassId": str(ascend_id),
                "nodes": ",".join(node_nums),
            },
        )
        if ws1:
            ET.SubElement(spec, "WeaponSet1", attrib={"nodes": ",".join(ws1)})
        if ws2:
            ET.SubElement(spec, "WeaponSet2", attrib={"nodes": ",".join(ws2)})
        if str_nodes or dex_nodes or int_nodes:
            ov = ET.SubElement(spec, "Overrides")
            ET.SubElement(
                ov,
                "AttributeOverride",
                attrib={
                    "strNodes": ",".join(str_nodes),
                    "dexNodes": ",".join(dex_nodes),
                    "intNodes": ",".join(int_nodes),
                },
            )


def _append_skills(
    root: ET.Element,
    build_data: dict[str, Any],
    stages: list[tuple[int, int, int, str]],
) -> None:
    skills_el = ET.SubElement(
        root,
        "Skills",
        attrib={
            "activeSkillSet": str(len(stages)),
            "sortGemsByDPS": "true",
            "defaultGemLevel": "normalMaximum",
            "defaultGemQuality": "20",
        },
    )
    errors: list[str] = []

    for idx, _, hi, title in stages:
        ss_el = ET.SubElement(skills_el, "SkillSet", attrib={"id": str(idx), "title": title})
        gem_lvl = str(min(20, max(1, (hi + 3) // 4)))
        gem_qual = "20" if hi >= 66 else "0"

        for sk in build_data.get("skills") or []:
            sid = sk if isinstance(sk, str) else str(sk.get("id") or "")
            iv = parse_level_interval(None if isinstance(sk, str) else sk.get("level_interval"), "s", errors)
            if not sid or iv is None or not (iv[0] <= hi <= iv[1]):
                continue
            active_meta = resolve_gem_meta(sid)
            raw_note = "" if isinstance(sk, str) else strip_markup(str(sk.get("additional_text") or "")).strip()
            label = raw_note.splitlines()[0][:80] if raw_note else active_meta["nameSpec"]

            grp = ET.SubElement(
                ss_el,
                "Skill",
                attrib={
                    "enabled": "true",
                    "includeInFullDPS": "true",
                    "label": label,
                    "mainActiveSkill": "1",
                    "mainActiveSkillCalcs": "1",
                },
            )
            g_attr = {k: v for k, v in active_meta.items() if v}
            g_attr.update({"level": gem_lvl, "quality": gem_qual, "enabled": "true", "count": "1"})
            ET.SubElement(grp, "Gem", attrib=g_attr)

            dedup_sups: dict[str, dict[str, str]] = {}
            for sup in ([] if isinstance(sk, str) else (sk.get("support_skills") or [])):
                sup_id = sup if isinstance(sup, str) else str(sup.get("id") or "")
                s_iv = parse_level_interval(None if isinstance(sup, str) else sup.get("level_interval"), "sup", errors)
                if not sup_id or s_iv is None or not (s_iv[0] <= hi <= s_iv[1]):
                    continue
                s_meta = resolve_gem_meta(sup_id)
                dedup_sups[s_meta["nameSpec"]] = s_meta
            for s_meta in dedup_sups.values():
                s_attr = {k: v for k, v in s_meta.items() if v}
                s_attr.update({"level": "1", "quality": "0", "enabled": "true", "count": "1"})
                ET.SubElement(grp, "Gem", attrib=s_attr)


def _append_items_and_notes(
    root: ET.Element,
    build_data: dict[str, Any],
    stages: list[tuple[int, int, int, str]],
    synth_gear: bool = True,
) -> tuple[int, int]:
    items_el = ET.SubElement(root, "Items", attrib={"activeItemSet": str(len(stages)), "useSecondWeaponSet": "false"})
    uniques = load_unique_raw_texts()
    unique_ids: dict[str, str] = {}
    synth_ids: dict[str, str] = {}
    next_id = 1
    errors: list[str] = []

    for idx, _, hi, title in stages:
        iset = ET.SubElement(items_el, "ItemSet", attrib={"id": str(idx), "title": title, "useSecondWeaponSet": "false"})
        slotted_in_stage: set[str] = set()
        for sl in build_data.get("inventory_slots") or []:
            if not isinstance(sl, dict):
                continue
            iv = parse_level_interval(sl.get("level_interval"), "slot", errors)
            if iv is None or not (iv[0] <= hi <= iv[1]):
                continue
            inv_id = str(sl.get("inventory_id") or "")
            pob_slot = SLOT_MAP.get(inv_id)
            u_name = str(sl.get("unique_name") or "").strip()
            if u_name:
                if pob_slot and u_name.lower() in uniques and pob_slot not in slotted_in_stage:
                    key = u_name.lower()
                    if key not in unique_ids:
                        uid = str(next_id)
                        next_id += 1
                        unique_ids[key] = uid
                        it_el = ET.SubElement(items_el, "Item", attrib={"id": uid})
                        it_el.text = f"\nRarity: UNIQUE\n{uniques[key]}\n"
                    ET.SubElement(iset, "Slot", attrib={"name": pob_slot, "itemId": unique_ids[key]})
                    slotted_in_stage.add(pob_slot)
                continue
            if synth_gear and pob_slot and pob_slot not in slotted_in_stage:
                rare_text = synthesize_rare_item_text(sl, pob_slot, hi, idx)
                if rare_text:
                    if rare_text not in synth_ids:
                        uid = str(next_id)
                        next_id += 1
                        synth_ids[rare_text] = uid
                        it_el = ET.SubElement(items_el, "Item", attrib={"id": uid})
                        it_el.text = f"\n{rare_text}\n"
                    ET.SubElement(iset, "Slot", attrib={"name": pob_slot, "itemId": synth_ids[rare_text]})
                    slotted_in_stage.add(pob_slot)

    cfg_el = ET.SubElement(root, "Config", attrib={"activeConfigSet": "1"})
    ET.SubElement(cfg_el, "ConfigSet", attrib={"id": "1", "title": "Default"})

    notes_el = ET.SubElement(root, "Notes")
    notes_el.text = format_build_notes(build_data, stages)
    return len(unique_ids), len(synth_ids)


def convert_build_to_pob_xml(
    build_data: dict[str, Any],
    tree_version: str = DEFAULT_TREE_VERSION,
    synth_gear: bool = True,
) -> tuple[str, dict[str, Any]]:
    """Convert a .build dict into multi-stage <PathOfBuilding2> XML and a summary dict."""
    stages = detect_progression_stages(build_data)
    identity = resolve_build_identity(build_data)
    class_name, ascend_name, _, _, _, _ = identity
    final_hi = stages[-1][2]
    build_lvl = 90 if final_hi == 100 else final_hi

    root = ET.Element("PathOfBuilding2")
    ET.SubElement(
        root,
        "Build",
        attrib={
            "level": str(build_lvl),
            "targetVersion": DEFAULT_TARGET_VERSION,
            "className": class_name,
            "ascendClassName": ascend_name,
            "mainSocketGroup": "1",
            "characterLevelAutoMode": "false",
        },
    )
    _append_tree_specs(root, build_data, stages, identity, tree_version)
    _append_skills(root, build_data, stages)
    unique_count, synth_count = _append_items_and_notes(root, build_data, stages, synth_gear=synth_gear)
    ET.indent(root, space="  ")
    summary = {
        "name": build_data.get("name") or "Build",
        "class": class_name,
        "ascendancy": ascend_name,
        "level": build_lvl,
        "tree_version": tree_version,
        "stages": [{"stage": i, "min_level": lo, "max_level": hi, "title": t} for i, lo, hi, t in stages],
        "unique_items": unique_count,
        "synthesized_items": synth_count,
    }
    return ET.tostring(root, encoding="unicode"), summary


def convert_build_file_to_pob_xml(
    build_file: Path,
    tree_version: str = DEFAULT_TREE_VERSION,
    synth_gear: bool = True,
) -> tuple[str, dict[str, Any]]:
    """Load a .build JSON file from disk and convert it to multi-stage PoB2 XML."""
    data = json.loads(build_file.read_text(encoding="utf-8"))
    return convert_build_to_pob_xml(data, tree_version=tree_version, synth_gear=synth_gear)
