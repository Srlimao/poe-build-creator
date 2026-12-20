"""Query commands for PoE2 active skills, supports, and exact support-gem compatibility."""

from __future__ import annotations

import json
from typing import Any

import typer

from poe2_vault.index.db_utils import emit_output, fts_query, get_conn
from poe2_vault.index.patch_overlay import attach_patch_notes, fetch_added_patch_entities, norm_key

skill_app = typer.Typer(name="skill", help="Search PoE2 gems/skills and evaluate support compatibility.")


def does_type_expression_match(check_types: list[str], skill_types: set[str]) -> bool:
    """Evaluate PoB2's postfix SkillType expression (OR / AND / NOT)."""
    if not check_types:
        return True
    stack: list[bool] = []
    for st in check_types:
        if st == "OR":
            other = stack.pop() if stack else False
            if stack:
                stack[-1] = stack[-1] or other
            else:
                stack.append(other)
        elif st == "AND":
            other = stack.pop() if stack else False
            if stack:
                stack[-1] = stack[-1] and other
            else:
                stack.append(other)
        elif st == "NOT":
            if stack:
                stack[-1] = not stack[-1]
        else:
            stack.append(st in skill_types)
    return any(stack)


@skill_app.command("search")
def search_skills(
    query: str = typer.Argument(..., help="Gem name, tag, or description keyword."),
    gem_type: str | None = typer.Option(None, "--type", help="active, support, spell, attack, buff, minion."),
    tag: str | None = typer.Option(None, "--tag", help="Filter by gem tag (e.g. fire, spell, slam, persistent)."),
    include_unobtainable: bool = typer.Option(False, "--include-unobtainable", help="Include legacy/removed gems not obtainable in 1.0."),
    limit: int = typer.Option(25, "--limit", help="Maximum results."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Search PoE2 skill and support gems."""
    conn = get_conn()
    try:
        sql = """
            SELECT g.data_json FROM gems g
            JOIN gems_fts f ON f.rowid = g.id
            WHERE gems_fts MATCH ?
        """
        params: list[Any] = [fts_query(query)]
        if gem_type:
            gt = gem_type.lower()
            if gt == "active":
                sql += " AND g.is_support = 0"
            elif gt == "support":
                sql += " AND g.is_support = 1"
            else:
                sql += " AND lower(g.gem_type) = ?"
                params.append(gt)
        if tag:
            sql += " AND g.tags_json LIKE ?"
            params.append(f'%"{tag.lower()}"%')
        if not include_unobtainable:
            sql += " AND g.obtainable = 1"
        sql += " LIMIT ?"
        params.append(limit)
        gems = [json.loads(r["data_json"]) for r in conn.execute(sql, params).fetchall()]
        attach_patch_notes(conn, "gem", gems)
        if len(gems) < limit and not tag:
            seen = {norm_key(g["name"]) for g in gems}
            gt_low = gem_type.lower() if gem_type else None
            cats: list[tuple[str, bool, str]] = []
            if gt_low in (None, "active"):
                cats.append(("skill", False, "Active"))
            if gt_low in (None, "support"):
                cats.append(("support", True, "Support"))
            for cat, is_sup, label in cats:
                if len(gems) >= limit:
                    break
                for stub in fetch_added_patch_entities(conn, cat, query, limit - len(gems)):
                    if norm_key(stub["name"]) not in seen:
                        stub["is_support"] = is_sup
                        stub["gem_type"] = label
                        stub["color"] = "unknown"
                        stub["tag_string"] = "1.0.0 NEW"
                        gems.append(stub)
                        seen.add(norm_key(stub["name"]))
    finally:
        conn.close()

    def _fmt_name(g: dict[str, Any]) -> str:
        nm = g["name"]
        if g.get("obtainable") is False:
            nm += " [UNOBTAINABLE]"
        elif g.get("is_lineage"):
            nm += " [Lineage]"
        if g.get("patch_notes_1_0"):
            nm += f" [1.0 {g['patch_notes_1_0'][0]['change_type']}]"
        return nm

    rows = [
        [
            _fmt_name(g),
            g.get("gem_type") or ("Support" if g["is_support"] else "Skill"),
            g["color"],
            g.get("tag_string", ""),
            str(g.get("spirit_cost") or g.get("mana_multiplier") or ""),
        ]
        for g in gems
    ]
    emit_output(gems, as_json, f"Gems matching '{query}'", ["Name", "Type", "Color", "Tags", "Spirit/Mult"], rows)


@skill_app.command("supports-for")
def supports_for_skill(
    active_skill: str = typer.Argument(..., help="Exact or partial active skill gem name."),
    tag: str | None = typer.Option(None, "--tag", help="Optional support tag filter."),
    include_unobtainable: bool = typer.Option(False, "--include-unobtainable", help="Include legacy/removed supports not obtainable in 1.0."),
    limit: int = typer.Option(300, "--limit", help="Maximum supports to return."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """List support gems compatible with an active skill using PoB2 SkillType rules."""
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT data_json FROM gems WHERE is_support = 0 AND lower(name) = lower(?) LIMIT 1",
            (active_skill.strip(),),
        ).fetchone()
        if not row:
            row = conn.execute(
                "SELECT g.data_json FROM gems g JOIN gems_fts f ON f.rowid = g.id WHERE g.is_support = 0 AND gems_fts MATCH ? LIMIT 1",
                (fts_query(active_skill),),
            ).fetchone()
        if not row:
            typer.echo(f"Error: Active skill '{active_skill}' not found.", err=True)
            raise typer.Exit(code=1)
        active = json.loads(row["data_json"])
        active_types = set(active.get("skill_types", []))

        sup_sql = "SELECT data_json FROM gems WHERE is_support = 1"
        if not include_unobtainable:
            sup_sql += " AND obtainable = 1"
        support_rows = conn.execute(sup_sql).fetchall()

        compatible: list[dict[str, Any]] = []
        for sr in support_rows:
            sup = json.loads(sr["data_json"])
            if tag and tag.lower() not in [t.lower() for t in sup.get("tags", [])]:
                continue
            exc = sup.get("exclude_skill_types") or []
            req = sup.get("require_skill_types") or []
            if exc and does_type_expression_match(exc, active_types):
                continue
            if req and not does_type_expression_match(req, active_types):
                continue
            compatible.append(sup)

        compatible.sort(key=lambda g: g["name"])
        out_list = compatible[:limit]
        attach_patch_notes(conn, "gem", [active])
        attach_patch_notes(conn, "gem", out_list)
    finally:
        conn.close()

    changed_cnt = sum(1 for g in out_list if g.get("patch_notes_1_0"))
    removed_sups = [g["name"] for g in out_list if g.get("removed_in_1_0")]
    renamed_sups = [
        {"from": g["name"], "to": n["renamed_to"]}
        for g in out_list
        for n in g.get("patch_notes_1_0", [])
        if n.get("renamed_to")
    ]
    payload: dict[str, Any] = {
        "active_skill": active["name"],
        "active_skill_types": sorted(active_types),
        "compatible_count": len(compatible),
        "filtered_unobtainable": not include_unobtainable,
        "supports": out_list,
        "patch_1_0_summary": {
            "changed_supports": changed_cnt,
            "removed_supports": removed_sups,
            "renamed_supports": renamed_sups,
            "note": "82 new Supports and 12 new Lineage Supports added in 1.0.0; query via `poe2-query patch section 'Support Gem Changes' --change-type added`.",
        },
    }
    if active.get("patch_notes_1_0"):
        payload["active_patch_notes_1_0"] = active["patch_notes_1_0"]
    def _fmt_sup(g: dict[str, Any]) -> str:
        nm = g["name"]
        if g.get("obtainable") is False:
            nm += " [UNOBTAINABLE]"
        elif g.get("is_lineage"):
            nm += " [Lineage]"
        if g.get("patch_notes_1_0"):
            nm += f" [1.0 {g['patch_notes_1_0'][0]['change_type']}]"
        return nm

    rows = [
        [
            _fmt_sup(g),
            g["color"],
            g.get("tag_string", ""),
            str(g.get("mana_multiplier") or ""),
        ]
        for g in out_list
    ]
    emit_output(payload, as_json, f"Supports compatible with {active['name']} ({len(compatible)} total)", ["Support", "Color", "Tags", "ManaMult"], rows)


def register_skill_commands(app: typer.Typer) -> None:
    """Attach `skill` command group to poe2-query."""
    app.add_typer(skill_app, name="skill")
