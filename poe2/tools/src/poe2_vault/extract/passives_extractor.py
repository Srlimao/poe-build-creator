"""Extract PoE2 passive tree, classes/ascendancies, bidirectional edges, and emotion anoints."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from poe2_vault.extract.ggg_passives_extractor import extract_passives_from_ggg
from poe2_vault.extract.lua_loader import create_pob_lua_runtime, eval_lua_file
from poe2_vault.paths import POB_SRC_ROOT, PROCESSED_ROOT, RAW_GGG_TREE_ROOT, RAW_REPOE_ROOT


def _node_kind(node: dict[str, Any]) -> str:
    if node.get("isKeystone"):
        return "keystone"
    if node.get("isMastery"):
        return "mastery"
    if node.get("isAscendancyStart"):
        return "ascendancy_start"
    if node.get("ascendancyName"):
        return "ascendancy"
    if node.get("isNotable"):
        return "notable"
    if node.get("isJewelSocket"):
        return "jewel_socket"
    if node.get("classesStart"):
        return "class_start"
    if node.get("isAttribute"):
        return "attribute"
    return "small"


def extract_passives(
    pob_src: Path = POB_SRC_ROOT,
    raw_repoe: Path = RAW_REPOE_ROOT,
    out_root: Path = PROCESSED_ROOT,
    tree_version: str = "0_5",
    source: str = "auto",
    raw_ggg: Path = RAW_GGG_TREE_ROOT,
) -> dict[str, int]:
    """Extract PoE2 passive tree graph, keystones, notables, classes, and emotion anoints."""
    tree_lua = pob_src / "src" / "TreeData" / tree_version / "tree.lua"
    if source == "ggg" or (source == "auto" and not tree_lua.is_file()):
        return extract_passives_from_ggg(raw_ggg=raw_ggg, raw_repoe=raw_repoe, out_root=out_root)

    out_dir = out_root / "passives"
    out_dir.mkdir(parents=True, exist_ok=True)
    lua = create_pob_lua_runtime(pob_src)

    tree = eval_lua_file(lua, tree_lua)
    if not isinstance(tree, dict):
        raise RuntimeError(f"Failed to load tree.lua from {tree_lua}")

    classes_raw = tree.get("classes") or []
    classes_clean: list[dict[str, Any]] = []
    for cls in classes_raw if isinstance(classes_raw, list) else classes_raw.values():
        if not isinstance(cls, dict):
            continue
        asc_list = []
        for idx, asc in enumerate(cls.get("ascendancies") or [], start=1):
            if isinstance(asc, dict):
                asc_list.append({"ascendancy_id": idx, "id": asc.get("id", ""), "name": asc.get("name", ""), "internal_id": asc.get("internalId", "")})
        classes_clean.append({
            "class_id": cls.get("integerId", 0),
            "name": cls.get("name", ""),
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
        for conn in n.get("connections") or []:
            if isinstance(conn, dict) and conn.get("id") is not None:
                v = str(conn["id"])
                neighbors[u].add(v)
                neighbors.setdefault(v, set()).add(u)
        for edge_key in ("out", "in"):
            for target in n.get(edge_key) or []:
                v = str(target)
                neighbors[u].add(v)
                neighbors.setdefault(v, set()).add(u)

    ggg_recipes: dict[str, list[Any]] = {}
    ggg_data_path = raw_ggg / "data.json"
    if ggg_data_path.is_file():
        ggg_nodes = (json.loads(ggg_data_path.read_text(encoding="utf-8")).get("nodes") or {})
        for g_nid, g_node in ggg_nodes.items():
            if isinstance(g_node, dict) and g_node.get("recipe"):
                ggg_recipes[str(g_nid)] = g_node["recipe"]

    keystones: list[dict[str, Any]] = []
    notables: list[dict[str, Any]] = []
    anoints: list[dict[str, Any]] = []
    graph_nodes: dict[str, dict[str, Any]] = {}

    for nid, n in nodes_raw.items():
        if not isinstance(n, dict) or str(nid) == "root":
            continue
        uid = str(nid)
        kind = _node_kind(n)
        adj_list = sorted(neighbors.get(uid, set()))
        classes_start = [str(c) for c in (n.get("classesStart") or [])]
        rec = {
            "id": uid,
            "name": n.get("name", ""),
            "kind": kind,
            "ascendancy": n.get("ascendancyName", ""),
            "classes_start": classes_start,
            "stats": n.get("stats") or [],
            "reminder": n.get("reminderText") or [],
            "recipe": n.get("recipe") or ggg_recipes.get(uid) or [],
            "is_proxy": bool(n.get("isProxy", False)),
            "neighbors": adj_list,
        }
        graph_nodes[uid] = {
            "id": uid,
            "name": rec["name"],
            "kind": kind,
            "ascendancy": rec["ascendancy"],
            "classes_start": classes_start,
            "stats": rec["stats"],
            "is_proxy": rec["is_proxy"],
            "neighbors": adj_list,
        }
        if kind == "keystone":
            keystones.append(rec)
        elif kind == "notable":
            notables.append(rec)
            if rec["recipe"]:
                anoints.append({"node_id": rec["id"], "name": rec["name"], "emotions": rec["recipe"], "stats": rec["stats"]})

    (out_dir / "keystones.json").write_text(json.dumps(keystones, indent=2), encoding="utf-8")
    (out_dir / "notables.json").write_text(json.dumps(notables, indent=2), encoding="utf-8")
    (out_dir / "emotions_anoints.json").write_text(json.dumps(anoints, indent=2), encoding="utf-8")
    (out_dir / "tree_graph.json").write_text(json.dumps({"tree_version": tree_version, "nodes": graph_nodes}, indent=2), encoding="utf-8")

    timeless_dir = pob_src / "src" / "Data" / "TimelessJewelData"
    timeless_files = sorted(f.name for f in timeless_dir.iterdir()) if timeless_dir.is_dir() else []
    (out_dir / "timeless_meta.json").write_text(json.dumps({"data_files": timeless_files}, indent=2), encoding="utf-8")

    return {"passive_nodes": len(graph_nodes), "keystones": len(keystones), "notables": len(notables), "anoints": len(anoints)}
