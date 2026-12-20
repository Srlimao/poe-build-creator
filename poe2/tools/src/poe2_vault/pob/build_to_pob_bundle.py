"""Merge multi-variant .zip or directory .build collections into one PoB2 XML."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

from poe2_vault.pob.build_to_pob import (
    append_itemset_for_level,
    append_skillset_for_level,
    append_spec_for_level,
    select_main_socket_group,
)
from poe2_vault.pob.build_to_pob_lookup import (
    format_build_notes,
    load_unique_raw_texts,
    resolve_build_identity,
)
from poe2_vault.pob.build_to_pob_stages import append_config_sets, detect_progression_stages
from poe2_vault.pob.xml_builder import DEFAULT_TARGET_VERSION, DEFAULT_TREE_VERSION

_ACT_RE = re.compile(r"\bacts?\s*(\d+)", re.I)
_LVL_RE = re.compile(r"(?:lvl|level)\s*(\d+)|^(\d+)\+", re.I)
_PART_RE = re.compile(r"\bpart\s*(\d+)", re.I)
_NUM_RE = re.compile(r"\b(\d+)\b")


def _extract_variant_titles(items: list[tuple[str, dict[str, Any]]]) -> list[str]:
    """Derive short per-variant titles by stripping shared guide suffixes."""
    stems = [Path(nm).stem for nm, _ in items]
    if len(stems) >= 2 and all(" - " in s for s in stems):
        rights = [s.split(" - ", 1)[1].strip().lower()[:10] for s in stems]
        if len(set(rights)) <= max(1, len(stems) // 2):
            return [s.split(" - ", 1)[0].strip() or s for s in stems]
    return stems


def _variant_sort_key(title: str, passive_count: int, filename: str) -> tuple[int, int, int, str]:
    low = title.lower()
    rank = 55
    if m := _ACT_RE.search(low):
        rank = 10 + min(int(m.group(1)), 8)
    elif m := _LVL_RE.search(low):
        lv = int(m.group(1) or m.group(2))
        rank = 10 + min(lv // 10, 6)
    elif "interlude" in low:
        rank = 19
    elif "campaign end" in low or "early map" in low or "early end" in low or "white map" in low:
        rank = 30
    elif "early" in low or "campaign" in low:
        rank = 22
    elif "swap" in low and "endgame" not in low:
        rank = 25
    elif "mid" in low or "yellow" in low or "hybrid" in low:
        rank = 42
    elif "red map" in low or "t10" in low or "late" in low:
        rank = 50
    elif "uber" in low or "mageblood" in low or "zoo" in low or "full screen" in low:
        rank = 70
    elif "low life" in low or "crit" in low or re.search(r"\bci\b", low):
        rank = 65
    elif "endgame" in low:
        rank = 60
        if "part 2" in low:
            rank = 63

    part = int(pm.group(1)) if (pm := _PART_RE.search(low)) else 0
    first_num = int(nm.group(1)) if (nm := _NUM_RE.search(low)) else 999
    return (rank, part, first_num if passive_count == 0 else passive_count, filename.lower())


def _load_variants(source_path: Path) -> list[tuple[str, dict[str, Any]]]:
    loaded: list[tuple[str, dict[str, Any]]] = []
    if source_path.is_dir():
        for p in sorted(source_path.glob("*.build")):
            loaded.append((p.name, json.loads(p.read_text(encoding="utf-8"))))
    elif source_path.suffix.lower() == ".zip":
        with zipfile.ZipFile(source_path) as zf:
            for info in sorted(zf.infolist(), key=lambda i: i.filename):
                nm = info.filename
                if info.is_dir() or nm.startswith("__MACOSX") or not nm.lower().endswith(".build"):
                    continue
                loaded.append((Path(nm).name, json.loads(zf.read(info).decode("utf-8"))))
    else:
        raise ValueError(f"Expected a .zip archive or directory of .build files: {source_path}")

    if not loaded:
        raise FileNotFoundError(f"No .build files found inside {source_path}")

    titles = _extract_variant_titles(loaded)
    paired = [(t, nm, data) for t, (nm, data) in zip(titles, loaded)]
    paired.sort(key=lambda row: _variant_sort_key(row[0], len(row[2].get("passives") or []), row[1]))
    return [(t, data) for t, _, data in paired]


def convert_build_bundle_to_pob_xml(
    source_path: Path,
    tree_version: str = DEFAULT_TREE_VERSION,
    synth_gear: bool = True,
) -> tuple[str, dict[str, Any]]:
    """Convert a .zip or directory of .build variants into one unified PoB2 XML."""
    variants = _load_variants(source_path)
    last_title, last_data = variants[-1]
    last_stages = detect_progression_stages(last_data)
    last_identity = resolve_build_identity(last_data)
    class_name, ascend_name, _, _, _, _ = last_identity
    build_lvl = 90 if last_stages[-1][2] == 100 else last_stages[-1][2]

    root = ET.Element("PathOfBuilding2")
    build_el = ET.SubElement(root, "Build", attrib={
        "level": str(build_lvl),
        "targetVersion": DEFAULT_TARGET_VERSION,
        "className": class_name,
        "ascendClassName": ascend_name,
        "mainSocketGroup": "1",
        "characterLevelAutoMode": "false",
    })
    tree_el = ET.SubElement(root, "Tree", attrib={"activeSpec": str(len(variants))})
    skills_el = ET.SubElement(root, "Skills", attrib={
        "activeSkillSet": str(len(variants)),
        "sortGemsByDPS": "true",
        "defaultGemLevel": "normalMaximum",
        "defaultGemQuality": "20",
    })
    items_el = ET.SubElement(root, "Items", attrib={"activeItemSet": str(len(variants)), "useSecondWeaponSet": "false"})

    dropped_passives: set[str] = set()
    unresolved_gems: set[str] = set()
    uniques = load_unique_raw_texts()
    unique_ids: dict[str, str] = {}
    synth_ids: dict[str, str] = {}
    next_id = 1
    note_chunks: list[str] = []
    stage_summaries: list[dict[str, Any]] = []

    for idx, (title, v_data) in enumerate(variants, start=1):
        v_stages = detect_progression_stages(v_data)
        v_hi = v_stages[-1][2]
        v_identity = resolve_build_identity(v_data)
        allocated = append_spec_for_level(tree_el, v_data, v_hi, title, v_identity, tree_version, dropped_passives)
        append_skillset_for_level(skills_el, idx, v_hi, title, v_data, unresolved_gems, allocated_nodes=allocated)
        next_id = append_itemset_for_level(
            items_el, idx, v_hi, title, v_data, uniques, unique_ids, synth_ids, next_id, synth_gear=synth_gear
        )
        stage_summaries.append({"stage": idx, "min_level": 1, "max_level": v_hi, "title": title})
        note_chunks.append(f"================ {title} ================\n" + format_build_notes(v_data, [(1, 1, v_hi, title)]))

    build_el.attrib["mainSocketGroup"] = select_main_socket_group(skills_el)
    append_config_sets(root, [t for t, _ in variants])
    ET.SubElement(root, "Notes").text = "\n\n".join(note_chunks)
    ET.indent(root, space="  ")

    summary = {
        "name": source_path.stem,
        "class": class_name,
        "ascendancy": ascend_name,
        "level": build_lvl,
        "tree_version": tree_version,
        "stages": stage_summaries,
        "unique_items": len(unique_ids),
        "synthesized_items": len(synth_ids),
        "dropped_passives": sorted(dropped_passives),
        "unresolved_gems": sorted(unresolved_gems),
    }
    return ET.tostring(root, encoding="unicode"), summary
