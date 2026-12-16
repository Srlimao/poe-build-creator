"""Query commands for PoE2 passive tree nodes and shortest-path routing."""

from __future__ import annotations

import json
import sqlite3
from collections import deque
from typing import Any

import typer

from poe2_vault.index.db_utils import emit_output, fts_query, get_conn
from poe2_vault.index.patch_overlay import attach_patch_notes, fetch_added_patch_entities, norm_key

passive_app = typer.Typer(name="passive", help="Search PoE2 passive tree nodes and compute shortest paths.")


def _resolve_node_id(conn: sqlite3.Connection, ref: str) -> str | None:
    ref_s = ref.strip()
    row = conn.execute("SELECT node_id FROM passives WHERE node_id = ?", (ref_s,)).fetchone()
    if row:
        return str(row["node_id"])
    row = conn.execute("SELECT node_id FROM passives WHERE lower(name) = lower(?) LIMIT 1", (ref_s,)).fetchone()
    if row:
        return str(row["node_id"])
    row = conn.execute(
        "SELECT node_id FROM passives WHERE kind = 'class_start' AND lower(classes_start_json) LIKE ? LIMIT 1",
        (f'%"{ref_s.lower()}"%',),
    ).fetchone()
    if row:
        return str(row["node_id"])
    row = conn.execute(
        "SELECT node_id FROM passives_fts WHERE passives_fts MATCH ? LIMIT 1",
        (fts_query(ref_s),),
    ).fetchone()
    return str(row["node_id"]) if row else None


@passive_app.command("search")
def search_passives(
    query: str = typer.Argument(..., help="Node name, class, or stat text."),
    kind: str | None = typer.Option(None, "--kind", help="keystone, notable, ascendancy, small, attribute, jewel_socket, class_start."),
    anoint: bool = typer.Option(False, "--anoint", help="Include Distilled Emotion anoint recipe when available."),
    limit: int = typer.Option(20, "--limit", help="Maximum results."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Search PoE2 passive tree nodes."""
    conn = get_conn()
    try:
        sql = """
            SELECT p.data_json FROM passives p
            JOIN passives_fts f ON f.node_id = p.node_id
            WHERE passives_fts MATCH ?
        """
        params: list[Any] = [fts_query(query)]
        if kind:
            sql += " AND p.kind = ?"
            params.append(kind.lower())
        sql += " LIMIT ?"
        params.append(limit)
        nodes = [json.loads(r["data_json"]) for r in conn.execute(sql, params).fetchall()]
        if anoint:
            for n in nodes:
                arow = conn.execute("SELECT emotions_json FROM anoints WHERE node_id = ?", (n["id"],)).fetchone()
                n["anoint_emotions"] = json.loads(arow["emotions_json"]) if arow else []
        attach_patch_notes(conn, "passive", nodes)
        if len(nodes) < limit and (not kind or kind.lower() == "keystone"):
            seen = {norm_key(n["name"]) for n in nodes if n.get("name")}
            for stub in fetch_added_patch_entities(conn, "passive", query, limit - len(nodes)):
                if norm_key(stub["name"]) not in seen:
                    stub["id"] = "patch_1_0_0"
                    stub["kind"] = "keystone"
                    stub["stats"] = [stub["patch_notes_1_0"][0]["summary"]]
                    nodes.append(stub)
                    seen.add(norm_key(stub["name"]))
    finally:
        conn.close()

    rows = [
        [
            n["id"],
            f"{n['name']} [1.0 {n['patch_notes_1_0'][0]['change_type']}]" if n.get("patch_notes_1_0") else n["name"],
            n["kind"],
            n.get("ascendancy", ""),
            "; ".join(n.get("stats", [])[:2]),
        ]
        for n in nodes
    ]
    emit_output(nodes, as_json, f"Passives matching '{query}'", ["ID", "Name", "Kind", "Ascendancy", "Stats"], rows)


@passive_app.command("path")
def shortest_passive_path(
    src: str = typer.Option(..., "--from", help="Starting node ID or class/node name (e.g. 'Warrior')."),
    dst: str = typer.Option(..., "--to", help="Target node ID or name (e.g. 'Resolute Technique')."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Compute shortest path between two PoE2 passive tree nodes using BFS."""
    conn = get_conn()
    try:
        src_id = _resolve_node_id(conn, src)
        dst_id = _resolve_node_id(conn, dst)
        if not src_id or not dst_id:
            typer.echo(f"Error: Could not resolve nodes (from={src!r}->{src_id}, to={dst!r}->{dst_id}).", err=True)
            raise typer.Exit(code=1)

        adj: dict[str, list[str]] = {}
        for r in conn.execute("SELECT src_id, dst_id FROM passive_edges"):
            adj.setdefault(r["src_id"], []).append(r["dst_id"])

        proxy_ids = {
            r["node_id"]
            for r in conn.execute("SELECT node_id, data_json FROM passives")
            if json.loads(r["data_json"]).get("is_proxy")
        }

        queue: deque[str] = deque([src_id])
        parent: dict[str, str | None] = {src_id: None}
        found = False
        while queue:
            cur = queue.popleft()
            if cur == dst_id:
                found = True
                break
            for nxt in adj.get(cur, ()):
                if nxt not in parent and nxt not in proxy_ids:
                    parent[nxt] = cur
                    queue.append(nxt)

        if not found:
            typer.echo(f"No path found between {src_id} and {dst_id}.", err=True)
            raise typer.Exit(code=1)

        path_ids: list[str] = []
        cur_node: str | None = dst_id
        while cur_node is not None:
            path_ids.append(cur_node)
            cur_node = parent[cur_node]
        path_ids.reverse()

        placeholders = ",".join("?" for _ in path_ids)
        meta_rows = {
            r["node_id"]: json.loads(r["data_json"])
            for r in conn.execute(f"SELECT node_id, data_json FROM passives WHERE node_id IN ({placeholders})", path_ids)
        }
    finally:
        conn.close()

    ordered_nodes = [
        {"id": nid, "name": meta_rows[nid]["name"], "kind": meta_rows[nid]["kind"], "stats": meta_rows[nid]["stats"]}
        for nid in path_ids if nid in meta_rows
    ]
    result = {"from": src_id, "to": dst_id, "points_required": max(0, len(ordered_nodes) - 1), "node_ids": path_ids, "nodes": ordered_nodes}
    rows = [[n["id"], n["name"], n["kind"], "; ".join(n["stats"][:1])] for n in ordered_nodes]
    emit_output(result, as_json, f"Passive Path ({result['points_required']} pts)", ["ID", "Name", "Kind", "Stat"], rows)


def register_passive_commands(app: typer.Typer) -> None:
    """Attach `passive` command group to poe2-query."""
    app.add_typer(passive_app, name="passive")
