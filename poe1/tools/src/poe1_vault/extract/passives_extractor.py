"""Extract PoE1 passive tree, classes/ascendancies, cluster jewels, tattoos, and anoints."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from poe1_vault.extract.lua_loader import create_pob_lua_runtime, eval_lua_file
from poe1_vault.paths import POB_SRC_ROOT, PROCESSED_ROOT, RAW_REPOE_ROOT


def _node_kind(node: dict[str, Any]) -> str:
    if node.get("isKeystone"):
        return "keystone"
    if node.get("isMastery"):
        return "mastery"
    if node.get("ascendancyName"):
        return "ascendancy"
    if node.get("isNotable"):
        return "notable"
    if node.get("isJewelSocket"):
        return "jewel_socket"
    if node.get("classStartIndex") is not None:
        return "class_start"
    return "small"


def extract_passives(
    pob_src: Path = POB_SRC_ROOT,
    raw_repoe: Path = RAW_REPOE_ROOT,
    out_root: Path = PROCESSED_ROOT,
    tree_version: str = "3_30",
) -> dict[str, int]:
    """Extract passive tree graph, keystones, notables, masteries, classes, clusters, tattoos, and anoints."""
    out_dir = out_root / "passives"
    out_dir.mkdir(parents=True, exist_ok=True)
    lua = create_pob_lua_runtime(pob_src)

    tree_lua = pob_src / "src" / "TreeData" / tree_version / "tree.lua"
    tree = eval_lua_file(lua, tree_lua)
    if not isinstance(tree, dict):
        raise RuntimeError(f"Failed to load tree.lua from {tree_lua}")

    classes = tree.get("classes") or []
    alt_asc = tree.get("alternate_ascendancies") or []
    characters = json.loads((raw_repoe / "characters.json").read_text(encoding="utf-8")) if (raw_repoe / "characters.json").is_file() else []
    (out_dir / "classes_ascendancies.json").write_text(
        json.dumps({"classes": classes, "alternate_ascendancies": alt_asc, "characters": characters}, indent=2),
        encoding="utf-8",
    )

    nodes_raw = tree.get("nodes") or {}
    keystones: list[dict[str, Any]] = []
    notables: list[dict[str, Any]] = []
    masteries: list[dict[str, Any]] = []
    anoints: list[dict[str, Any]] = []
    graph_nodes: dict[str, dict[str, Any]] = {}

    for nid, n in nodes_raw.items():
        if not isinstance(n, dict) or str(nid) == "root":
            continue
        kind = _node_kind(n)
        out_edges = [str(x) for x in (n.get("out") or [])]
        in_edges = [str(x) for x in (n.get("in") or [])]
        rec = {
            "id": str(nid),
            "name": n.get("name", ""),
            "kind": kind,
            "ascendancy": n.get("ascendancyName", ""),
            "stats": n.get("stats") or [],
            "reminder": n.get("reminderText") or [],
            "recipe": n.get("recipe") or [],
            "mastery_effects": n.get("masteryEffects") or [],
            "is_blighted": bool(n.get("isBlighted", False)),
            "is_proxy": bool(n.get("isProxy", False)),
            "out": out_edges,
            "in": in_edges,
        }
        graph_nodes[str(nid)] = {
            "id": str(nid),
            "name": rec["name"],
            "kind": kind,
            "ascendancy": rec["ascendancy"],
            "stats": rec["stats"],
            "is_proxy": rec["is_proxy"],
            "out": out_edges,
            "in": in_edges,
        }
        if kind == "keystone":
            keystones.append(rec)
        elif kind == "notable":
            notables.append(rec)
            if rec["recipe"]:
                anoints.append({"node_id": rec["id"], "name": rec["name"], "oils": rec["recipe"], "stats": rec["stats"]})
        elif kind == "mastery":
            masteries.append(rec)

    (out_dir / "keystones.json").write_text(json.dumps(keystones, indent=2), encoding="utf-8")
    (out_dir / "notables.json").write_text(json.dumps(notables, indent=2), encoding="utf-8")
    (out_dir / "masteries.json").write_text(json.dumps(masteries, indent=2), encoding="utf-8")
    (out_dir / "oils_anoints.json").write_text(json.dumps(anoints, indent=2), encoding="utf-8")
    (out_dir / "tree_graph.json").write_text(json.dumps({"tree_version": tree_version, "nodes": graph_nodes}, indent=2), encoding="utf-8")

    cj_pob = eval_lua_file(lua, pob_src / "src" / "Data" / "ClusterJewels.lua") if (pob_src / "src" / "Data" / "ClusterJewels.lua").is_file() else {}
    cj_repoe = json.loads((raw_repoe / "cluster_jewels.json").read_text(encoding="utf-8")) if (raw_repoe / "cluster_jewels.json").is_file() else {}
    cj_notables = json.loads((raw_repoe / "cluster_jewel_notables.json").read_text(encoding="utf-8")) if (raw_repoe / "cluster_jewel_notables.json").is_file() else []
    (out_dir / "cluster_jewels.json").write_text(
        json.dumps({"pob": cj_pob, "repoe_jewels": cj_repoe, "repoe_notables": cj_notables}, indent=2),
        encoding="utf-8",
    )

    tattoos = eval_lua_file(lua, pob_src / "src" / "Data" / "TattooPassives.lua") if (pob_src / "src" / "Data" / "TattooPassives.lua").is_file() else {}
    (out_dir / "tattoos.json").write_text(json.dumps(tattoos, indent=2), encoding="utf-8")

    timeless_dir = pob_src / "src" / "Data" / "TimelessJewelData"
    timeless_files = sorted(f.name for f in timeless_dir.iterdir()) if timeless_dir.is_dir() else []
    (out_dir / "timeless_meta.json").write_text(json.dumps({
        "jewels": ["Glorious Vanity (Vaal)", "Lethal Pride (Karui)", "Brutal Restraint (Maraketh)", "Militant Faith (Templar)", "Elegant Hubris (Eternal Empire)"],
        "data_files": timeless_files,
    }, indent=2), encoding="utf-8")

    return {"passive_nodes": len(graph_nodes), "keystones": len(keystones), "notables": len(notables), "anoints": len(anoints)}
