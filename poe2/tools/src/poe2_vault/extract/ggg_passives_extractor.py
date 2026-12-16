"""Extract PoE2 passive tree, classes/ascendancies, edges, and anoints from official GGG data.json."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from poe2_vault.paths import PROCESSED_ROOT, RAW_GGG_TREE_ROOT, RAW_REPOE_ROOT

_PIPE_MARKUP_RE = re.compile(r"\[[^|\]]+\|([^\]]+)\]")
_BARE_BRACKET_RE = re.compile(r"\[([A-Za-z0-9_ ]+)\]")
_TAG_WRAP_RE = re.compile(r"<[a-zA-Z0-9_-]+>\{([^}]*)\}")


def _clean_markup(text: str) -> str:
    cleaned = _TAG_WRAP_RE.sub(r"\1", text)
    cleaned = _PIPE_MARKUP_RE.sub(r"\1", cleaned)
    cleaned = _BARE_BRACKET_RE.sub(r"\1", cleaned)
    return cleaned.strip()


def _node_kind(node: dict[str, Any], classes_start: list[str]) -> str:
    if node.get("isKeystone"):
        return "keystone"
    if node.get("isMastery"):
        return "mastery"
    if node.get("isAscendancyStart"):
        return "ascendancy_start"
    if node.get("ascendancyName") or node.get("ascendancyId"):
        return "ascendancy"
    if node.get("isNotable"):
        return "notable"
    if node.get("isJewelSocket"):
        return "jewel_socket"
    if classes_start or node.get("classStartIndex") is not None:
        return "class_start"
    if node.get("isAttribute") or node.get("isGenericAttribute") or node.get("name") == "Attribute":
        return "attribute"
    return "small"


def extract_passives_from_ggg(
    raw_ggg: Path = RAW_GGG_TREE_ROOT,
    raw_repoe: Path = RAW_REPOE_ROOT,
    out_root: Path = PROCESSED_ROOT,
) -> dict[str, int]:
    """Extract PoE2 passive tree datasets directly from official `grindinggear/poe2-skilltree-export`."""
    data_path = raw_ggg / "data.json"
    if not data_path.is_file():
        raise FileNotFoundError(f"GGG tree data.json not found at {data_path}; run `poe2-sync` first.")

    tree = json.loads(data_path.read_text(encoding="utf-8"))
    meta_path = raw_ggg / "_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
    tree_version = str(meta.get("tag") or tree.get("tree") or "ggg")

    out_dir = out_root / "passives"
    out_dir.mkdir(parents=True, exist_ok=True)

    classes_raw = tree.get("classes") or []
    class_idx_to_name: dict[int, str] = {}
    asc_id_to_name: dict[str, str] = {}
    classes_clean: list[dict[str, Any]] = []
    for idx, cls in enumerate(classes_raw if isinstance(classes_raw, list) else []):
        if not isinstance(cls, dict):
            continue
        cname = str(cls.get("name", ""))
        class_idx_to_name[idx] = cname
        asc_list = []
        for a_idx, asc in enumerate(cls.get("ascendancies") or [], start=1):
            if not isinstance(asc, dict):
                continue
            aid = str(asc.get("id", ""))
            aname = str(asc.get("name", ""))
            if aid and aname:
                asc_id_to_name[aid] = aname
            asc_list.append({
                "ascendancy_id": a_idx,
                "id": aid,
                "name": aname,
                "internal_id": asc.get("internalId", aid),
            })
        classes_clean.append({
            "class_id": idx,
            "name": cname,
            "base_str": cls.get("base_str", 0),
            "base_dex": cls.get("base_dex", 0),
            "base_int": cls.get("base_int", 0),
            "ascendancies": asc_list,
        })

    characters = json.loads((raw_repoe / "characters.json").read_text(encoding="utf-8")) if (raw_repoe / "characters.json").is_file() else []
    ascendancies = json.loads((raw_repoe / "ascendancies.json").read_text(encoding="utf-8")) if (raw_repoe / "ascendancies.json").is_file() else {}
    (out_dir / "classes_ascendancies.json").write_text(
        json.dumps({"classes": classes_clean, "characters": characters, "ascendancies": ascendancies}, indent=2),
        encoding="utf-8",
    )

    nodes_raw = tree.get("nodes") or {}
    neighbors: dict[str, set[str]] = {}
    for nid, n in nodes_raw.items():
        if not isinstance(n, dict) or str(nid) == "root":
            continue
        u = str(nid)
        neighbors.setdefault(u, set())
        for edge_key in ("out", "in"):
            for target in n.get(edge_key) or []:
                v = str(target)
                if v == "root":
                    continue
                neighbors[u].add(v)
                neighbors.setdefault(v, set()).add(u)

    keystones: list[dict[str, Any]] = []
    notables: list[dict[str, Any]] = []
    anoints: list[dict[str, Any]] = []
    graph_nodes: dict[str, dict[str, Any]] = {}

    for nid, n in nodes_raw.items():
        if not isinstance(n, dict) or str(nid) == "root":
            continue
        uid = str(nid)
        cs_indices = n.get("classStartIndex") or []
        if isinstance(cs_indices, int):
            cs_indices = [cs_indices]
        classes_start = [class_idx_to_name[i] for i in cs_indices if isinstance(i, int) and i in class_idx_to_name]
        kind = _node_kind(n, classes_start)
        asc_id = str(n.get("ascendancyId") or "")
        asc_name = str(n.get("ascendancyName") or asc_id_to_name.get(asc_id, ""))
        stats = [_clean_markup(str(s)) for s in (n.get("stats") or []) if str(s).strip()]
        adj_list = sorted(neighbors.get(uid, set()))
        rec = {
            "id": uid,
            "name": str(n.get("name", "")),
            "kind": kind,
            "ascendancy": asc_name,
            "classes_start": classes_start,
            "stats": stats,
            "reminder": [_clean_markup(str(r)) for r in (n.get("reminderText") or [])],
            "recipe": n.get("recipe") or [],
            "is_proxy": bool(n.get("isProxy", False)),
            "neighbors": adj_list,
        }
        graph_nodes[uid] = {
            "id": uid,
            "name": rec["name"],
            "kind": kind,
            "ascendancy": asc_name,
            "classes_start": classes_start,
            "stats": stats,
            "is_proxy": rec["is_proxy"],
            "neighbors": adj_list,
        }
        if kind == "keystone":
            keystones.append(rec)
        elif kind == "notable":
            notables.append(rec)
            if rec["recipe"]:
                anoints.append({"node_id": rec["id"], "name": rec["name"], "emotions": rec["recipe"], "stats": stats})

    (out_dir / "keystones.json").write_text(json.dumps(keystones, indent=2), encoding="utf-8")
    (out_dir / "notables.json").write_text(json.dumps(notables, indent=2), encoding="utf-8")
    (out_dir / "emotions_anoints.json").write_text(json.dumps(anoints, indent=2), encoding="utf-8")
    (out_dir / "tree_graph.json").write_text(json.dumps({"tree_version": tree_version, "source": "ggg", "nodes": graph_nodes}, indent=2), encoding="utf-8")
    if not (out_dir / "timeless_meta.json").is_file():
        (out_dir / "timeless_meta.json").write_text(json.dumps({"data_files": [], "source": "ggg"}, indent=2), encoding="utf-8")

    return {
        "passive_nodes": len(graph_nodes),
        "keystones": len(keystones),
        "notables": len(notables),
        "anoints": len(anoints),
    }
