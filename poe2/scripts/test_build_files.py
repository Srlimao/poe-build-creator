"""Automated format, tree budget, and RePoE skill/support validator for PoE2 .build files."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.table import Table

from poe2_vault.paths import BUILDS_POE2_ROOT, RAW_REPOE_ROOT
from poe2_vault.pob.build_planner_data import infer_node_ascendancy, load_ref_data, parse_level_interval
from poe2_vault.pob.build_planner_validator import validate_build_file

app = typer.Typer(add_completion=False)
console = Console()


@dataclass(frozen=True)
class RepoeSkillData:
    base_items: dict[str, dict[str, Any]]
    skill_gems: dict[str, dict[str, Any]]
    skills: dict[str, dict[str, Any]]


@lru_cache(maxsize=1)
def load_repoe_skill_data() -> RepoeSkillData:
    """Load RePoE base_items, skill_gems, and skills JSONs once lazily."""
    return RepoeSkillData(
        base_items=json.loads((RAW_REPOE_ROOT / "base_items.json").read_text(encoding="utf-8")),
        skill_gems=json.loads((RAW_REPOE_ROOT / "skill_gems.json").read_text(encoding="utf-8")),
        skills=json.loads((RAW_REPOE_ROOT / "skills.json").read_text(encoding="utf-8")),
    )


def discover_build_files(paths: list[Path]) -> list[Path]:
    """Resolve explicit .build files or recursively discover *.build under directories."""
    if not paths:
        return sorted(BUILDS_POE2_ROOT.rglob("*.build"))
    found: list[Path] = []
    seen: set[Path] = set()
    for p in paths:
        candidates = sorted(p.rglob("*.build")) if p.is_dir() else [p]
        for c in candidates:
            rc = c.resolve()
            if rc not in seen:
                seen.add(rc)
                found.append(c)
    return found


def eval_rpn(expr: list[str] | None, skill_types: list[str]) -> bool:
    """Evaluate a RePoE RPN allowed_types / excluded_types expression."""
    if not expr:
        return True
    st = set(skill_types)
    stack: list[bool] = []
    for tok in expr:
        if tok == "AND":
            b, a = stack.pop(), stack.pop()
            stack.append(a and b)
        elif tok == "OR":
            b, a = stack.pop(), stack.pop()
            stack.append(a or b)
        elif tok == "NOT":
            stack.append(not stack.pop())
        else:
            stack.append(tok in st)
    return any(stack)


def _audit_passive_budgets(data: dict[str, Any], errors: list[str], warnings: list[str]) -> dict[str, Any]:
    """Check main + ascendancy point counts per distinct level_interval."""
    raw_passives = data.get("passives")
    if not isinstance(raw_passives, list):
        return {"intervals": []}

    ref = load_ref_data()
    by_iv: dict[tuple[int, int], set[str]] = {}
    dummy_errs: list[str] = []
    for item in raw_passives:
        if isinstance(item, str):
            pid, iv = item, (0, 100)
        elif isinstance(item, dict):
            pid = item.get("id")
            iv = parse_level_interval(item.get("level_interval"), "passives", dummy_errs)
        else:
            continue
        if isinstance(pid, str) and iv is not None:
            by_iv.setdefault(iv, set()).add(pid)

    stages: list[dict[str, Any]] = []
    intervals = sorted(by_iv)
    for idx, iv in enumerate(intervals):
        active_pids = {pid for (alo, ahi), pids in by_iv.items() for pid in pids if alo <= iv[0] <= ahi}
        main_cnt = 0
        asc_cnt = 0
        for pid in active_pids:
            num = ref.str_to_num.get(pid)
            node = ref.nodes.get(num, {}) if num else {}
            if infer_node_ascendancy(node):
                asc_cnt += 1
            else:
                main_cnt += 1
        total = main_cnt + asc_cnt
        eff_hi = intervals[idx + 1][0] - 1 if iv[1] == 100 and idx + 1 < len(intervals) else iv[1]
        stages.append({"interval": list(iv), "main": main_cnt, "ascendancy": asc_cnt, "total": total})
        if asc_cnt > 8:
            errors.append(f"budget {list(iv)}: {asc_cnt} ascendancy points exceeds PoE2 max of 8.")
        if total > 123:
            errors.append(f"budget {list(iv)}: {total} total passive points exceeds max of 123.")
        if main_cnt > eff_hi + 24:
            warnings.append(f"budget {list(iv)}: {main_cnt} main-tree points looks high for max level {eff_hi}.")
    return {"intervals": stages}


def _audit_skills(data: dict[str, Any], errors: list[str], warnings: list[str]) -> dict[str, Any]:
    """Check max 5 simultaneous supports, interval bounds, release_state, and RePoE RPN compatibility."""
    raw_skills = data.get("skills")
    if not isinstance(raw_skills, list):
        return {"checked": 0}

    repoe = load_repoe_skill_data()
    dummy_errs: list[str] = []
    for idx, entry in enumerate(raw_skills):
        if isinstance(entry, str):
            sid, s_iv, sups = entry, (0, 100), []
        elif isinstance(entry, dict):
            sid = entry.get("id")
            s_iv = parse_level_interval(entry.get("level_interval"), f"skills[{idx}]", dummy_errs) or (0, 100)
            sups = entry.get("support_skills") or []
        else:
            continue
        if not isinstance(sid, str) or sid not in repoe.base_items:
            continue

        s_name = repoe.base_items[sid].get("name") or sid
        if repoe.base_items[sid].get("release_state") != "released":
            warnings.append(f"skills[{idx}] ({s_name}): release_state is {repoe.base_items[sid].get('release_state')!r}.")

        s_ges = (repoe.skill_gems.get(sid) or {}).get("grants_skills") or []
        s_type_sets = [((repoe.skills.get(ge) or {}).get("active_skill") or {}).get("types") or [] for ge in s_ges]

        sup_ivs: list[tuple[int, int]] = []
        for j, sup_item in enumerate(sups if isinstance(sups, list) else []):
            uid = sup_item if isinstance(sup_item, str) else sup_item.get("id") if isinstance(sup_item, dict) else None
            u_iv = (
                (0, 100)
                if isinstance(sup_item, str)
                else (parse_level_interval(sup_item.get("level_interval"), f"skills[{idx}].support_skills[{j}]", dummy_errs) or (0, 100))
                if isinstance(sup_item, dict)
                else (0, 100)
            )
            sup_ivs.append(u_iv)
            if u_iv[0] < s_iv[0] or u_iv[1] > s_iv[1]:
                warnings.append(f"skills[{idx}] ({s_name}) support[{j}]: interval {list(u_iv)} falls outside parent {list(s_iv)}.")
            if not isinstance(uid, str) or uid not in repoe.base_items:
                continue

            u_name = repoe.base_items[uid].get("name") or uid
            if repoe.base_items[uid].get("release_state") != "released":
                warnings.append(f"skills[{idx}] ({s_name}) + {u_name}: support release_state is {repoe.base_items[uid].get('release_state')!r}.")

            u_ges = (repoe.skill_gems.get(uid) or {}).get("grants_skills") or []
            u_sg = (repoe.skills.get(u_ges[0]) or {}).get("support_gem") or {} if u_ges else {}
            allowed, excluded = u_sg.get("allowed_types"), u_sg.get("excluded_types")
            if s_type_sets and u_sg:
                compat = any(
                    eval_rpn(allowed, ts) and (not eval_rpn(excluded, ts) if excluded else True)
                    for ts in s_type_sets
                )
                if not compat:
                    warnings.append(f"skills[{idx}] ({s_name}) + {u_name}: RePoE RPN support types incompatible (allowed={allowed}).")

        peak = max((sum(1 for lo, hi in sup_ivs if lo <= lv <= hi) for lv in range(s_iv[0], s_iv[1] + 1)), default=0)
        if peak > 5:
            errors.append(f"skills[{idx}] ({s_name}): {peak} simultaneous supports exceeds PoE2 max of 5.")
    return {"checked": len(raw_skills)}


def audit_build_file(path: Path) -> dict[str, Any]:
    """Run format, tree connectivity, passive budget, and RePoE skill/support audits on one .build file."""
    report = validate_build_file(path)
    errors = list(report["errors"])
    warnings = list(report["warnings"])
    budget: dict[str, Any] = {"intervals": []}
    skills_info: dict[str, Any] = {"checked": 0}

    if path.is_file():
        raw_text = path.read_text(encoding="utf-8")
        if not raw_text.lstrip("\ufeff").lstrip().startswith("<"):
            try:
                data = json.loads(raw_text)
            except json.JSONDecodeError:
                data = None
            if isinstance(data, dict):
                budget = _audit_passive_budgets(data, errors, warnings)
                skills_info = _audit_skills(data, errors, warnings)

    tree_ok = not any("disconnected" in e or "unreachable" in e or "non-allocatable" in e or "start node" in e for e in errors)
    format_ok = len(report["errors"]) == 0
    budget_ok = not any(e.startswith("budget ") for e in errors)
    skills_ok = not any("simultaneous supports" in e for e in errors)
    return {
        "path": str(path),
        "name": (report.get("summary") or {}).get("name") or path.stem,
        "ascendancy": (report.get("summary") or {}).get("ascendancy") or "?",
        "format_ok": format_ok,
        "tree_ok": tree_ok,
        "budget_ok": budget_ok,
        "skills_ok": skills_ok,
        "budget": budget,
        "skills_checked": skills_info["checked"],
        "errors": errors,
        "warnings": warnings,
        "passed": len(errors) == 0,
    }


@app.command()
def main(
    paths: list[Path] = typer.Argument(None, help="Optional .build files or directories (defaults to builds/poe2/**/*.build)."),
    strict: bool = typer.Option(False, "--strict", help="Treat warnings as failures."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Validate PoE2 .build files (format, tree connectivity, point budgets, and RePoE support rules)."""
    files = discover_build_files(paths or [])
    if not files:
        console.print("[red]No .build files found.[/red]")
        raise typer.Exit(code=1)

    results = [audit_build_file(p) for p in files]
    all_passed = all(r["passed"] and (not strict or not r["warnings"]) for r in results)

    if as_json:
        typer.echo(json.dumps({"passed": all_passed, "total": len(results), "files": results}, indent=2))
        if not all_passed:
            raise typer.Exit(code=1)
        return

    tbl = Table(title=f"PoE2 .build Validation Suite ({len(results)} files)")
    for col in ("File", "Asc", "Status", "Format", "Tree", "Budget", "Skills", "Err", "Warn"):
        tbl.add_column(col)
    for r in results:
        ok = r["passed"] and (not strict or not r["warnings"])
        mark = lambda flag: "[green]OK[/green]" if flag else "[red]FAIL[/red]"
        tbl.add_row(
            Path(r["path"]).name, str(r["ascendancy"]), "[green]PASS[/green]" if ok else "[red]FAIL[/red]",
            mark(r["format_ok"]), mark(r["tree_ok"]), mark(r["budget_ok"]), mark(r["skills_ok"]),
            str(len(r["errors"])), str(len(r["warnings"])),
        )
    console.print(tbl)

    for r in results:
        if r["errors"] or r["warnings"]:
            console.print(f"\n[bold]{r['path']}[/bold]")
            for err in r["errors"]:
                console.print(f"  [red]ERROR:[/red] {err}")
            for warn in r["warnings"]:
                console.print(f"  [yellow]WARN:[/yellow]  {warn}")

    if not all_passed:
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
