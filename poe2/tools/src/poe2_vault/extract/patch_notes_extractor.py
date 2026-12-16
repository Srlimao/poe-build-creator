"""Extract official PoE2 patch notes HTML into normalized JSON and entity links."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from poe2_vault.extract.patch_notes_parser import PatchHTMLParser, write_patch_markdown
from poe2_vault.paths import PATCH_NOTES_DOCS_ROOT, PATCH_NOTES_PROCESSED_ROOT, RAW_PATCH_NOTES_ROOT

_TIER_RE = re.compile(r"^(.+?)\s+((?:(?:I|II|III|IV)(?:\s*,\s*|\s+and\s+|\s*,\s*and\s+)?){2,})$")
_CAT_MAP = {
    "Unique Items": "unique",
    "Skill Changes": "skill",
    "Other New Skills": "skill",
    "Support Gem Changes": "support",
    "Ascendancy Changes": "ascendancy",
    "Passive Skill Tree Changes": "passive",
    "Item Changes": "item",
    "Player Changes": "player",
    "Quest Changes": "quest",
    "The Complete Six-Act Campaign": "quest",
    "Endgame Changes": "endgame",
    "League Changes": "endgame",
    "Conquerors of Wraeclast League": "endgame",
    "Monster Changes": "endgame",
    "Bug Fixes": "bugfix",
}


def norm_key(name: str) -> str:
    """Canonical lowercase alphanumeric key for matching patch entities across sources."""
    return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()


def _flatten_children(children: list[dict[str, Any]], depth: int = 0) -> list[str]:
    out: list[str] = []
    for ch in children:
        if ch["text"]:
            out.append(("  " * depth + ch["text"]) if depth else ch["text"])
        if ch["children"]:
            out.extend(_flatten_children(ch["children"], depth + 1))
    return out


def _expand_support_names(raw_name: str) -> list[str]:
    names = [raw_name]
    if "I" in raw_name and ("," in raw_name or " and " in raw_name):
        if m := _TIER_RE.match(raw_name):
            base = m.group(1).strip()
            tiers = re.findall(r"\b(?:IV|III|II|I)\b", m.group(2))
            names = [f"{base} {t}" for t in tiers] + [base]
        elif re.search(r"\b(?:IV|III|II|I)\b", raw_name):
            parts = [p.strip() for p in re.split(r"\s*,\s*|\s+and\s+", raw_name) if p.strip()]
            if parts:
                base = re.sub(r"\s+(?:IV|III|II|I)$", "", parts[0]).strip()
                names = parts + ([base] if base else [])
    for n in list(names):
        if n.endswith(" Support"):
            names.append(n[:-8].strip())
    return list(dict.fromkeys(x for x in names if x))


def _detect_change_type(text: str, default: str = "changed") -> str:
    low = text.lower()
    if "has been renamed to " in low:
        return "renamed"
    if any(p in low for p in ("can no longer be obtained", "has been disabled", "no longer obtainable", "have been disabled")):
        return "removed"
    if "has been reworked" in low or low.startswith("reworked "):
        return "reworked"
    if low.startswith("rebalanced "):
        return "rebalanced"
    return default


def _classify_entry(h2: str, h3: str, text: str) -> tuple[str, str, str, str | None, list[tuple[str, str]]]:
    cat = _CAT_MAP.get(h2, "other")
    if h2.startswith("New Class:"):
        cat = "ascendancy" if text.startswith("New Ascendancy:") else (
            "skill" if text.startswith("New Skill:") else ("item" if "base item types" in text else "class")
        )
    ctype, entity, renamed_to, links = _detect_change_type(text), "", None, []
    if m := re.search(r"[Hh]as been renamed to ([^.,;]+)", text):
        renamed_to = m.group(1).strip().rstrip(".")

    if cat == "unique":
        if m := re.match(r"^(New|Reworked|Rebalanced)\s+Unique\s+[Ii]tem:\s*(.+?)\.?$", text, re.I):
            verb = m.group(1).lower()
            ctype, entity = ("added" if verb == "new" else verb), m.group(2).strip()
        elif m := re.match(r"^([^:,]{2,55}):", text):
            entity = m.group(1).strip()
        elif m := re.match(r"^The\s+(.+?)\s+Unique\b", text):
            entity = m.group(1).strip()
        if entity:
            links.append(("unique", norm_key(entity)))
    elif cat == "skill":
        if m := re.match(r"^New(?: [A-Za-z]+)* Skill:\s*(.+?)\.?$", text):
            ctype, entity = "added", m.group(1).strip()
        elif m := re.match(r"^([^:,]{2,55}):", text):
            entity = m.group(1).strip()
        elif m := re.match(r"^([A-Z][A-Za-z' -]{2,40})\s+now\s+", text):
            entity = m.group(1).strip()
        if entity:
            links.append(("gem", norm_key(entity)))
    elif cat == "support":
        if m := re.match(r"^New (?:Lineage )?Support:\s*(.+?)\.?$", text):
            ctype, entity = "added", m.group(1).strip()
            links.append(("gem", norm_key(entity)))
        elif m := re.match(r"^([^:]{2,65}):", text):
            entity = m.group(1).strip()
            for n in _expand_support_names(entity):
                links.append(("gem", norm_key(n)))
        elif m := re.match(r"^([A-Z][A-Za-z' -]{2,40})\s+[Ss]upport\s+now\b", text):
            entity = m.group(1).strip()
            links.append(("gem", norm_key(entity)))
        if renamed_to:
            for n in _expand_support_names(renamed_to):
                links.append(("gem", norm_key(n)))
    elif cat == "passive":
        if m := re.match(r"^Added a new Keystone Passive Skill[^:]*:\s*([^.]+)\.", text):
            ctype, entity = "added", m.group(1).strip()
        elif m := re.match(r"^The (.+?) (?:Keystone|Notable|Annoint-Only Notable|Anoint-Only Notable) Passive Skill", text):
            entity = m.group(1).strip()
        if entity:
            links.append(("passive", norm_key(entity)))
    elif cat == "ascendancy":
        if m := re.match(r"^New Ascendancy:\s*(?:The\s+)?(.+?)\.?$", text):
            ctype, entity = "added", m.group(1).strip()
            links.append(("ascendancy", norm_key(entity)))
        elif h3:
            links.append(("ascendancy", norm_key(h3)))
            if m := re.match(r"^The (.+?) Ascendancy Passive Skill", text):
                entity = m.group(1).strip()
                links.append(("passive", norm_key(entity)))
            else:
                entity = h3
    elif cat == "item":
        if m := re.match(r"^Added new Socketable:\s*(.+?)\.?$", text):
            ctype, entity = "added", m.group(1).strip()
            links.append(("augment", norm_key(entity)))
        else:
            for pat, suf in (
                (r"^The (Legacy of .+?) Rune\b", " Rune"),
                (r"^The (Rune of .+?) (?:has|now|no longer)", ""),
                (r"^The (Celestial Alloy|Swift Allo[wy])\b", ""),
                (r"^(.+? Soul Core)\b", ""),
                (r"^(Essence of [^.,;]+)", ""),
            ):
                if m := re.match(pat, text):
                    entity = m.group(1).strip()
                    links.append(("augment", norm_key(entity)))
                    if suf:
                        links.append(("augment", norm_key(entity + suf)))
                    break
        if renamed_to:
            links.append(("augment", norm_key(renamed_to)))
    elif cat == "quest" and "quests have been disabled" in text.lower() and ":" in text:
        ctype, entity = "removed", "Disabled Interlude Quests"
        qlist = text.split(":", 1)[1].rstrip(".")
        for q in [p.strip() for p in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", qlist) if p.strip()]:
            links.append(("quest", norm_key(q)))
    elif cat == "class" and h2.startswith("New Class:") and text.startswith("Added a new playable character class"):
        ctype, entity = "added", h2.replace("New Class:", "").replace("The ", "").strip()
        links.append(("class", norm_key(entity)))

    return cat, ctype, entity, renamed_to, list(dict.fromkeys(links))


def _build_entries(patch_ver: str, sections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    idx = 0
    for sec in sections:
        h2, h3 = sec["h2"], sec["h3"]
        for it in sec["items"]:
            txt = it["text"]
            cat, ctype, entity, renamed_to, links = _classify_entry(h2, h3, txt)
            details = _flatten_children(it["children"])
            if h2 == "Ascendancy Changes" and h3 == "Gemling Legionnaire" and it["children"]:
                idx += 1
                entries.append({
                    "entry_id": f"{patch_ver}:{idx:04d}", "patch": patch_ver, "section": h2, "subsection": h3,
                    "category": cat, "change_type": ctype, "entity_name": "Gemling Legionnaire", "renamed_to": None,
                    "entity_links": [["ascendancy", norm_key("Gemling Legionnaire")]],
                    "summary": txt, "details": [f"{len(it['children'])} skill quality updates (see individual skills)"],
                    "full_text": f"{txt} ({len(it['children'])} skill quality updates)",
                })
                for ch in it["children"]:
                    if m := re.match(r"^([^:]{2,55}):", ch["text"]):
                        sk = m.group(1).strip()
                        idx += 1
                        entries.append({
                            "entry_id": f"{patch_ver}:{idx:04d}", "patch": patch_ver, "section": h2,
                            "subsection": "Gemling Legionnaire — Advanced Thaumaturgy", "category": "ascendancy",
                            "change_type": "changed", "entity_name": sk, "renamed_to": None,
                            "entity_links": [["ascendancy", norm_key("Gemling Legionnaire")], ["gem", norm_key(sk)]],
                            "summary": ch["text"], "details": _flatten_children(ch["children"]), "full_text": ch["text"],
                        })
                continue
            idx += 1
            entries.append({
                "entry_id": f"{patch_ver}:{idx:04d}", "patch": patch_ver, "section": h2, "subsection": h3,
                "category": cat, "change_type": ctype, "entity_name": entity, "renamed_to": renamed_to,
                "entity_links": [list(p) for p in links], "summary": txt, "details": details,
                "full_text": txt + (" | " + " | ".join(details) if details else ""),
            })
    return entries


def extract_patch_notes(
    raw_dir: Path = RAW_PATCH_NOTES_ROOT,
    out_dir: Path = PATCH_NOTES_PROCESSED_ROOT,
    docs_dir: Path = PATCH_NOTES_DOCS_ROOT,
) -> dict[str, int]:
    """Extract all HTML patch notes under raw_dir into processed JSON and Markdown."""
    html_files = sorted(raw_dir.glob("*.html")) if raw_dir.is_dir() else []
    if not html_files:
        idx_file = out_dir / "index.json"
        if not idx_file.is_file():
            return {"patch_notes_versions": 0, "patch_notes_entries": 0}
        vers = json.loads(idx_file.read_text(encoding="utf-8")).get("versions", [])
        total = sum(len(json.loads((out_dir / f"{v}_entries.json").read_text(encoding="utf-8"))) for v in vers if (out_dir / f"{v}_entries.json").is_file())
        return {"patch_notes_versions": len(vers), "patch_notes_entries": total}

    out_dir.mkdir(parents=True, exist_ok=True)
    versions: list[str] = []
    total_entries = 0
    for fpath in html_files:
        ver = fpath.stem
        parser = PatchHTMLParser()
        parser.feed(fpath.read_text(encoding="utf-8", errors="replace"))
        entries = _build_entries(ver, parser.sections)
        summary = {
            "patch": ver, "title": parser.title, "total_entries": len(entries),
            "counts_by_category": dict(Counter(e["category"] for e in entries)),
            "counts_by_change_type": dict(Counter(e["change_type"] for e in entries)),
            "counts_by_section": dict(Counter(e["section"] for e in entries)),
            "new_classes": [e["entity_name"] for e in entries if e["category"] == "class" and e["change_type"] == "added"],
            "new_ascendancies": [e["entity_name"] for e in entries if e["category"] == "ascendancy" and e["change_type"] == "added"],
            "new_keystones": [e["entity_name"] for e in entries if e["category"] == "passive" and e["change_type"] == "added"],
            "new_skills": [e["entity_name"] for e in entries if e["category"] == "skill" and e["change_type"] == "added"],
            "new_supports": [e["entity_name"] for e in entries if e["category"] == "support" and e["change_type"] == "added"],
            "new_uniques": [e["entity_name"] for e in entries if e["category"] == "unique" and e["change_type"] == "added"],
            "removed_entities": [{"category": e["category"], "name": e["entity_name"], "summary": e["summary"]} for e in entries if e["change_type"] == "removed"],
            "renamed_entities": [{"category": e["category"], "from": e["entity_name"], "to": e["renamed_to"]} for e in entries if e["change_type"] == "renamed"],
        }
        (out_dir / f"{ver}_entries.json").write_text(json.dumps(entries, indent=2), encoding="utf-8")
        (out_dir / f"{ver}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        write_patch_markdown(ver, parser.title, parser.sections, docs_dir / f"{ver}-full.md")
        versions.append(ver)
        total_entries += len(entries)

    (out_dir / "index.json").write_text(json.dumps({"latest_patch": versions[-1], "versions": versions}, indent=2), encoding="utf-8")
    return {"patch_notes_versions": len(versions), "patch_notes_entries": total_entries}
