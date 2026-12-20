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
    format_build_notes,
    get_slot_entries,
    load_unique_raw_texts,
    resolve_build_identity,
    resolve_gem_meta,
    strip_markup,
)
from poe2_vault.pob.build_to_pob_stages import (
    append_config_sets,
    detect_progression_stages,
    is_empty_slot_entry,
    resolve_tree_skill_source,
    select_main_socket_group,
    support_family_key,
)
from poe2_vault.pob.xml_builder import DEFAULT_TARGET_VERSION, DEFAULT_TREE_VERSION


def append_spec_for_level(
    tree_el: ET.Element,
    build_data: dict[str, Any],
    hi: int,
    title: str,
    identity: tuple[str, str, int, int, str, str],
    tree_version: str,
    dropped_passives: set[str],
) -> set[str]:
    """Append one <Spec> snapshot and return its allocated numeric node IDs."""
    ref = load_ref_data()
    _, _, class_id, ascend_id, class_start, asc_start = identity
    node_nums: list[str] = [class_start] if class_start else []
    seen = set(node_nums)
    has_asc = False
    ws1: list[str] = []
    ws2: list[str] = []
    str_nodes: list[str] = []
    dex_nodes: list[str] = []
    int_nodes: list[str] = []
    errors: list[str] = []

    for entry in build_data.get("passives") or []:
        pid = entry if isinstance(entry, str) else str(entry.get("id") or "")
        iv = parse_level_interval(None if isinstance(entry, str) else entry.get("level_interval"), "p", errors)
        if not pid or iv is None or not (iv[0] <= hi <= iv[1]):
            continue
        num = ref.str_to_num.get(pid)
        if not num:
            dropped_passives.add(pid)
            continue
        node_obj = ref.nodes.get(num) or {}
        if infer_node_ascendancy(node_obj):
            has_asc = True
        if node_obj.get("isAscendancyStart") or node_obj.get("classStartIndex"):
            continue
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
        node_nums.insert(1 if class_start and node_nums else 0, asc_start)

    spec = ET.SubElement(tree_el, "Spec", attrib={
        "title": title, "treeVersion": tree_version, "classId": str(class_id),
        "ascendClassId": str(ascend_id), "nodes": ",".join(node_nums),
    })
    if ws1:
        ET.SubElement(spec, "WeaponSet1", attrib={"nodes": ",".join(ws1)})
    if ws2:
        ET.SubElement(spec, "WeaponSet2", attrib={"nodes": ",".join(ws2)})
    if str_nodes or dex_nodes or int_nodes:
        ov = ET.SubElement(spec, "Overrides")
        ET.SubElement(ov, "AttributeOverride", attrib={
            "strNodes": ",".join(str_nodes), "dexNodes": ",".join(dex_nodes), "intNodes": ",".join(int_nodes),
        })
    return seen


def append_skillset_for_level(
    skills_el: ET.Element,
    ss_id: int,
    hi: int,
    title: str,
    build_data: dict[str, Any],
    unresolved_gems: set[str],
    allocated_nodes: set[str] | None = None,
) -> None:
    """Append one <SkillSet> from `build_data` skills active at level `hi`."""
    ss_el = ET.SubElement(skills_el, "SkillSet", attrib={"id": str(ss_id), "title": title})
    gem_lvl = str(min(20, max(1, (hi + 3) // 4)))
    gem_qual = "20" if hi >= 66 else "0"
    errors: list[str] = []

    for sk in build_data.get("skills") or []:
        sid = sk if isinstance(sk, str) else str(sk.get("id") or "")
        iv = parse_level_interval(None if isinstance(sk, str) else sk.get("level_interval"), "s", errors)
        if not sid or iv is None or not (iv[0] <= hi <= iv[1]):
            continue
        active_meta = resolve_gem_meta(sid)
        if not active_meta.get("skillId"):
            unresolved_gems.add(sid)
        raw_note = "" if isinstance(sk, str) else strip_markup(str(sk.get("additional_text") or "")).strip()
        label = raw_note.splitlines()[0][:80] if raw_note else active_meta["nameSpec"]

        grp_attr = {
            "enabled": "true", "includeInFullDPS": "true", "label": label,
            "mainActiveSkill": "1", "mainActiveSkillCalcs": "1",
        }
        tree_src = resolve_tree_skill_source(active_meta["nameSpec"], allocated_nodes)
        if tree_src:
            grp_attr["source"] = tree_src
        grp = ET.SubElement(ss_el, "Skill", attrib=grp_attr)
        g_attr = {k: v for k, v in active_meta.items() if v}
        g_attr.update({"level": gem_lvl, "quality": gem_qual, "enabled": "true", "count": "1"})
        ET.SubElement(grp, "Gem", attrib=g_attr)

        dedup_sups: dict[str, tuple[tuple[int, int], dict[str, str], bool]] = {}
        for sup in ([] if isinstance(sk, str) else (sk.get("support_skills") or [])):
            sup_id = sup if isinstance(sup, str) else str(sup.get("id") or "")
            s_iv = parse_level_interval(None if isinstance(sup, str) else sup.get("level_interval"), "sup", errors)
            if not sup_id or s_iv is None or not (s_iv[0] <= hi <= s_iv[1]):
                continue
            s_meta = resolve_gem_meta(sup_id)
            if not s_meta.get("skillId"):
                unresolved_gems.add(sup_id)
            is_support = "SupportGem" in sup_id.rsplit("/", 1)[-1]
            fam = support_family_key(s_meta["nameSpec"]) if is_support else s_meta["nameSpec"].lower()
            rank = (s_iv[0], s_iv[1])
            prev = dedup_sups.get(fam)
            if prev is None or rank >= prev[0]:
                dedup_sups[fam] = (rank, s_meta, is_support)
        for _, s_meta, is_support in dedup_sups.values():
            s_attr = {k: v for k, v in s_meta.items() if v}
            s_attr.update({"level": "1" if is_support else gem_lvl, "quality": "0" if is_support else gem_qual, "enabled": "true", "count": "1"})
            ET.SubElement(grp, "Gem", attrib=s_attr)


def append_itemset_for_level(
    items_el: ET.Element,
    iset_id: int,
    hi: int,
    title: str,
    build_data: dict[str, Any],
    uniques: dict[str, str],
    unique_ids: dict[str, str],
    synth_ids: dict[str, str],
    next_id: int,
    synth_gear: bool = True,
) -> int:
    """Append one <ItemSet> for level `hi` and deduplicate new <Item> entries."""
    iset = ET.SubElement(items_el, "ItemSet", attrib={"id": str(iset_id), "title": title, "useSecondWeaponSet": "false"})
    by_slot: dict[str, list[tuple[int, int, int, dict[str, Any]]]] = {}
    errors: list[str] = []

    for orig_idx, sl in enumerate(get_slot_entries(build_data)):
        if not isinstance(sl, dict):
            continue
        iv = parse_level_interval(sl.get("level_interval"), "slot", errors)
        if iv is None or not (iv[0] <= hi <= iv[1]):
            continue
        pob_slot = SLOT_MAP.get(str(sl.get("inventory_id") or ""))
        if not pob_slot:
            continue
        by_slot.setdefault(pob_slot, []).append((iv[0], iv[1], -orig_idx, sl))

    for pob_slot, candidates in by_slot.items():
        candidates.sort(key=lambda row: (row[0], row[1], row[2]), reverse=True)
        for _, _, _, sl in candidates:
            if is_empty_slot_entry(sl):
                break
            u_name = str(sl.get("unique_name") or "").strip()
            if u_name:
                key = u_name.lower()
                if key in uniques:
                    if key not in unique_ids:
                        unique_ids[key] = str(next_id)
                        next_id += 1
                        ET.SubElement(items_el, "Item", attrib={"id": unique_ids[key]}).text = f"\nRarity: UNIQUE\n{uniques[key]}\n"
                    ET.SubElement(iset, "Slot", attrib={"name": pob_slot, "itemId": unique_ids[key]})
                    break
                continue
            if synth_gear:
                rare_text = synthesize_rare_item_text(sl, pob_slot, hi, iset_id)
                if rare_text:
                    if rare_text not in synth_ids:
                        synth_ids[rare_text] = str(next_id)
                        next_id += 1
                        ET.SubElement(items_el, "Item", attrib={"id": synth_ids[rare_text]}).text = f"\n{rare_text}\n"
                    ET.SubElement(iset, "Slot", attrib={"name": pob_slot, "itemId": synth_ids[rare_text]})
                    break
    return next_id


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
    build_el = ET.SubElement(root, "Build", attrib={
        "level": str(build_lvl), "targetVersion": DEFAULT_TARGET_VERSION, "className": class_name,
        "ascendClassName": ascend_name, "mainSocketGroup": "1", "characterLevelAutoMode": "false",
    })
    tree_el = ET.SubElement(root, "Tree", attrib={"activeSpec": str(len(stages))})
    skills_el = ET.SubElement(root, "Skills", attrib={
        "activeSkillSet": str(len(stages)), "sortGemsByDPS": "true",
        "defaultGemLevel": "normalMaximum", "defaultGemQuality": "20",
    })
    items_el = ET.SubElement(root, "Items", attrib={"activeItemSet": str(len(stages)), "useSecondWeaponSet": "false"})

    dropped_passives: set[str] = set()
    unresolved_gems: set[str] = set()
    uniques = load_unique_raw_texts()
    unique_ids: dict[str, str] = {}
    synth_ids: dict[str, str] = {}
    next_id = 1

    for idx, _, hi, title in stages:
        allocated = append_spec_for_level(tree_el, build_data, hi, title, identity, tree_version, dropped_passives)
        append_skillset_for_level(skills_el, idx, hi, title, build_data, unresolved_gems, allocated_nodes=allocated)
        next_id = append_itemset_for_level(
            items_el, idx, hi, title, build_data, uniques, unique_ids, synth_ids, next_id, synth_gear=synth_gear
        )

    build_el.attrib["mainSocketGroup"] = select_main_socket_group(skills_el)
    append_config_sets(root, [t for _, _, _, t in stages])
    ET.SubElement(root, "Notes").text = format_build_notes(build_data, stages)
    ET.indent(root, space="  ")

    summary = {
        "name": build_data.get("name") or "Build",
        "class": class_name,
        "ascendancy": ascend_name,
        "level": build_lvl,
        "tree_version": tree_version,
        "stages": [{"stage": i, "min_level": lo, "max_level": hi, "title": t} for i, lo, hi, t in stages],
        "unique_items": len(unique_ids),
        "synthesized_items": len(synth_ids),
        "dropped_passives": sorted(dropped_passives),
        "unresolved_gems": sorted(unresolved_gems),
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
