"""CLI query commands (`poe2-query patch ...`) for PoE2 patch notes and build audits."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import typer

from poe2_vault.index.db_utils import emit_output, fts_query, get_conn
from poe2_vault.index.patch_overlay import audit_build_against_patch, norm_key
from poe2_vault.paths import PATCH_NOTES_PROCESSED_ROOT

patch_app = typer.Typer(name="patch", help="Search PoE2 patch notes, check entity deltas, and audit builds against 1.0.0.")


def _row_dict(row: Any) -> dict[str, Any]:
    return json.loads(row["data_json"])


@patch_app.command("search")
def search_patch(
    query: str = typer.Argument(..., help="Search phrase across patch notes."),
    category: str | None = typer.Option(None, "--category", help="unique, skill, support, ascendancy, passive, item, player, quest, endgame, bugfix, other."),
    section: str | None = typer.Option(None, "--section", help="Section or subsection substring filter."),
    change_type: str | None = typer.Option(None, "--change-type", help="added, changed, reworked, rebalanced, removed, renamed."),
    patch: str = typer.Option("1.0.0", "--patch", help="Patch version (default 1.0.0)."),
    limit: int = typer.Option(25, "--limit", help="Maximum results."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Full-text search across PoE2 patch notes."""
    conn = get_conn()
    try:
        sql = """
            SELECT p.data_json FROM patch_notes p
            JOIN patch_notes_fts f ON f.rowid = p.id
            WHERE patch_notes_fts MATCH ? AND p.patch = ?
        """
        params: list[Any] = [fts_query(query), patch]
        if category:
            sql += " AND p.category = ?"
            params.append(category.lower())
        if section:
            sql += " AND (lower(p.section) LIKE ? OR lower(p.subsection) LIKE ?)"
            pat = f"%{section.lower()}%"
            params.extend([pat, pat])
        if change_type:
            sql += " AND p.change_type = ?"
            params.append(change_type.lower())
        sql += " ORDER BY p.id LIMIT ?"
        params.append(limit)
        items = [_row_dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()

    rows = [
        [it["entry_id"], it["category"], it["change_type"], it.get("entity_name") or it.get("subsection") or "", it["summary"][:85]]
        for it in items
    ]
    emit_output(items, as_json, f"Patch {patch} matching '{query}' ({len(items)})", ["ID", "Category", "Type", "Entity", "Summary"], rows)


@patch_app.command("entity")
def entity_patch(
    name: str = typer.Argument(..., help="Exact or partial entity name (e.g. 'Alpha's Howl', 'Alignment II', 'Find Weakness')."),
    kind: str | None = typer.Option(None, "--kind", help="Optional link kind: unique, gem, passive, ascendancy, augment, quest, class."),
    limit: int = typer.Option(30, "--limit", help="Maximum results."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Lookup all patch notes linked to a specific entity (including renames & multi-tier splits)."""
    conn = get_conn()
    key = norm_key(name)
    try:
        sql = """
            SELECT DISTINCT p.id, p.data_json
            FROM patch_entity_links l
            JOIN patch_notes p ON p.id = l.patch_note_id
            WHERE l.entity_key = ?
        """
        params: list[Any] = [key]
        if kind:
            sql += " AND l.entity_kind = ?"
            params.append(kind.lower())
        sql += " ORDER BY p.id LIMIT ?"
        params.append(limit)
        items = [_row_dict(r) for r in conn.execute(sql, params).fetchall()]
        if not items:
            items = [
                _row_dict(r)
                for r in conn.execute(
                    "SELECT data_json FROM patch_notes WHERE lower(entity_name) LIKE ? OR lower(renamed_to) LIKE ? ORDER BY id LIMIT ?",
                    (f"%{name.lower()}%", f"%{name.lower()}%", limit),
                ).fetchall()
            ]
        if not items:
            items = [
                _row_dict(r)
                for r in conn.execute(
                    "SELECT p.data_json FROM patch_notes p JOIN patch_notes_fts f ON f.rowid = p.id WHERE patch_notes_fts MATCH ? ORDER BY p.id LIMIT ?",
                    (fts_query(name), limit),
                ).fetchall()
            ]
    finally:
        conn.close()

    rows = [
        [it["entry_id"], it["category"], it["change_type"], it.get("entity_name") or "", it["summary"][:85]]
        for it in items
    ]
    emit_output(items, as_json, f"Patch notes for '{name}' ({len(items)})", ["ID", "Category", "Type", "Entity", "Summary"], rows)


@patch_app.command("section")
def section_patch(
    section_query: str = typer.Argument(..., help="Section or subsection name (e.g. 'Warbringer', 'Support Gem Changes')."),
    change_type: str | None = typer.Option(None, "--change-type", help="Filter by change_type (added, changed, reworked, removed, renamed)."),
    patch: str = typer.Option("1.0.0", "--patch", help="Patch version."),
    limit: int = typer.Option(100, "--limit", help="Maximum results."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """List patch notes entries within a section or subsection."""
    conn = get_conn()
    try:
        pat = f"%{section_query.lower()}%"
        sql = "SELECT data_json FROM patch_notes WHERE patch = ? AND (lower(section) LIKE ? OR lower(subsection) LIKE ?)"
        params: list[Any] = [patch, pat, pat]
        if change_type:
            sql += " AND change_type = ?"
            params.append(change_type.lower())
        sql += " ORDER BY id LIMIT ?"
        params.append(limit)
        items = [_row_dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()

    rows = [
        [it["entry_id"], it.get("subsection") or it["section"], it["change_type"], it.get("entity_name") or "", it["summary"][:80]]
        for it in items
    ]
    emit_output(items, as_json, f"Section '{section_query}' ({len(items)})", ["ID", "Section", "Type", "Entity", "Summary"], rows)


@patch_app.command("summary")
def summary_patch(
    patch: str = typer.Option("1.0.0", "--patch", help="Patch version."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Show counts and curated highlight lists for a patch."""
    sfile = PATCH_NOTES_PROCESSED_ROOT / f"{patch}_summary.json"
    if not sfile.is_file():
        typer.echo(f"Error: Summary file not found at {sfile}. Run `poe2-sync` first.", err=True)
        raise typer.Exit(code=1)
    data = json.loads(sfile.read_text(encoding="utf-8"))
    rows = [[k, str(v)] for k, v in data.get("counts_by_category", {}).items()]
    emit_output(data, as_json, f"Patch {patch}: {data.get('title', '')} ({data.get('total_entries', 0)} entries)", ["Category", "Count"], rows)


@patch_app.command("audit-build")
def audit_build(
    build_path: Path = typer.Argument(..., help="Path to PoE2 config.json or pob.xml."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Audit a PoE2 build (`config.json` or `pob.xml`) for 1.0.0 changes."""
    if not build_path.is_file():
        typer.echo(f"Error: Build file not found at {build_path}", err=True)
        raise typer.Exit(code=1)
    conn = get_conn()
    try:
        report = audit_build_against_patch(conn, build_path)
    finally:
        conn.close()
    rows = [
        [grp, item["name"], str(len(item["notes"])), item["notes"][0]["change_type"], item["notes"][0]["summary"][:65]]
        for grp in ("ascendancy", "uniques", "skills_and_supports", "passives")
        for item in report[grp]
    ]
    emit_output(report, as_json, f"1.0.0 Audit: {report['build_name']} ({report['summary']['total_flagged_entities']} entities)", ["Group", "Entity", "Notes", "Type", "First Note"], rows)


def register_patch_commands(app: typer.Typer) -> None:
    """Attach `patch` command group to poe2-query."""
    app.add_typer(patch_app, name="patch")
