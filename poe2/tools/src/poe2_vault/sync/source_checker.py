"""Check all upstream PoE2 data & calculation engine sources against local state."""

from __future__ import annotations

import json
import re
from typing import Any

import httpx
from rich.console import Console
from rich.table import Table

from poe2_vault.paths import POB_SRC_ROOT, RAW_GGG_TREE_ROOT, RAW_REPOE_ROOT
from poe2_vault.pob.engine_snapshot import list_engine_snapshots
from poe2_vault.sync.pob_fetcher import _detect_versions, detect_local_desktop_pob2

_POB2_COMMIT_URL = "https://api.github.com/repos/PathOfBuildingCommunity/PathOfBuilding-PoE2/commits/{branch}"
_POB2_MANIFEST_URL = "https://raw.githubusercontent.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/{branch}/manifest.xml"
_GGG_TAGS_URL = "https://api.github.com/repos/grindinggear/poe2-skilltree-export/tags?per_page=1"
_GGG_COMMIT_URL = "https://api.github.com/repos/grindinggear/poe2-skilltree-export/commits?per_page=1"
_REPOE_VER_URL = "https://repoe-fork.github.io/poe2/version.txt"
_REPOE_COMMIT_URL = "https://api.github.com/repos/repoe-fork/repoe/commits?per_page=1"
_TRADE2_STATS_URL = "https://www.pathofexile.com/api/trade2/data/stats"


def _check_pob2(client: httpx.Client, branch: str = "dev") -> dict[str, Any]:
    local = _detect_versions(POB_SRC_ROOT)
    local_commit = local.get("commit", "missing") if (POB_SRC_ROOT / "src" / "HeadlessWrapper.lua").is_file() else "missing"
    local_ver = local.get("pob_version", "?")
    is_dirty = local.get("dirty") == "true"
    desktop = detect_local_desktop_pob2()
    desktop_ver = desktop.get("pob_version") if desktop else None
    remote_commit = "unreachable"
    remote_ver = ""
    notes = f"tree={local.get('latest_tree_version', 'unknown')}"
    try:
        r = client.get(_POB2_COMMIT_URL.format(branch=branch))
        if r.status_code == 200:
            data = r.json()
            if isinstance(data, dict) and data.get("sha"):
                remote_commit = str(data.get("sha", ""))[:7]
                msg = str((data.get("commit") or {}).get("message", "")).splitlines()[0]
                notes = msg[:48]
        rm = client.get(_POB2_MANIFEST_URL.format(branch=branch))
        if rm.status_code == 200:
            m_ver = re.search(r'number="([^"]+)"', rm.text)
            if m_ver:
                remote_ver = m_ver.group(1)
    except (httpx.HTTPError, ValueError):
        pass

    if local_commit == "missing":
        status = "NOT_CACHED"
    elif remote_commit == "unreachable":
        status = "UNREACHABLE"
    elif is_dirty:
        status = "UPDATE_AVAILABLE"
        notes = f"dirty working tree; {notes}"
    elif local_commit.startswith(remote_commit) or remote_commit.startswith(local_commit):
        status = "UP_TO_DATE"
    else:
        status = "UPDATE_AVAILABLE"

    if desktop_ver and desktop_ver != local_ver:
        notes = f"{notes} | desktop={desktop_ver}"

    remote_disp = f"{remote_commit} ({remote_ver})" if remote_ver else remote_commit
    return {
        "source": "pob2_github",
        "branch": branch,
        "local": f"{local_commit} ({local_ver})" if local_commit != "missing" else "not synced",
        "remote": remote_disp,
        "status": status,
        "dirty": is_dirty,
        "local_app_installed": desktop is not None,
        "local_app_version": desktop_ver,
        "notes": notes,
    }


def _check_ggg_tree(client: httpx.Client) -> dict[str, Any]:
    meta_path = RAW_GGG_TREE_ROOT / "_meta.json"
    data_path = RAW_GGG_TREE_ROOT / "data.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
    local_tag = str(meta.get("tag") or "not synced") if data_path.is_file() else "not synced"

    remote_tag = "unreachable"
    remote_commit = ""
    try:
        rt = client.get(_GGG_TAGS_URL)
        if rt.status_code == 200:
            tags = rt.json()
            if isinstance(tags, list) and tags:
                remote_tag = str(tags[0].get("name", "unknown"))
        rc = client.get(_GGG_COMMIT_URL)
        if rc.status_code == 200:
            commits = rc.json()
            if isinstance(commits, list) and commits:
                remote_commit = str(commits[0].get("sha", ""))[:7]
    except (httpx.HTTPError, ValueError):
        pass

    if not data_path.is_file():
        status = "NOT_CACHED"
    elif remote_tag == "unreachable":
        status = "UNREACHABLE"
    elif local_tag == remote_tag:
        status = "UP_TO_DATE"
    else:
        status = "UPDATE_AVAILABLE"

    return {
        "source": "ggg_skilltree",
        "local": local_tag,
        "remote": f"{remote_tag} ({remote_commit})" if remote_commit else remote_tag,
        "status": status,
        "notes": "Official grindinggear/poe2-skilltree-export",
    }


def _check_repoe(client: httpx.Client) -> dict[str, Any]:
    v_path = RAW_REPOE_ROOT / "version.txt"
    local_ver = v_path.read_text(encoding="utf-8").strip() if v_path.is_file() else "not synced"
    remote_ver = "unreachable"
    remote_commit = ""
    try:
        rv = client.get(_REPOE_VER_URL)
        if rv.status_code == 200:
            remote_ver = rv.text.strip()
        rc = client.get(_REPOE_COMMIT_URL)
        if rc.status_code == 200:
            commits = rc.json()
            if isinstance(commits, list) and commits:
                remote_commit = str(commits[0].get("sha", ""))[:7]
    except (httpx.HTTPError, ValueError):
        pass

    if not v_path.is_file():
        status = "NOT_CACHED"
    elif remote_ver == "unreachable":
        status = "UNREACHABLE"
    elif local_ver == remote_ver:
        status = "UP_TO_DATE"
    else:
        status = "UPDATE_AVAILABLE"

    return {
        "source": "repoe_poe2",
        "local": local_ver,
        "remote": f"{remote_ver} ({remote_commit})" if remote_commit else remote_ver,
        "status": status,
        "notes": "Client datamine JSON (repoe-fork/repoe)",
    }


def _check_trade2(client: httpx.Client) -> dict[str, Any]:
    try:
        r = client.get(_TRADE2_STATS_URL)
        if r.status_code == 200:
            payload = r.json()
            cats = len(payload.get("result") or []) if isinstance(payload, dict) else 0
            return {
                "source": "trade2_api",
                "local": "-",
                "remote": f"HTTP 200 ({cats} stat groups)",
                "status": "UP_TO_DATE",
                "notes": "Official PoE2 Trade API stat schema reachable",
            }
        return {"source": "trade2_api", "local": "-", "remote": f"HTTP {r.status_code}", "status": "UNREACHABLE", "notes": ""}
    except (httpx.HTTPError, ValueError) as exc:
        return {"source": "trade2_api", "local": "-", "remote": "error", "status": "UNREACHABLE", "notes": str(exc)[:48]}


def _check_snapshot() -> dict[str, Any]:
    snaps = list_engine_snapshots()
    pob_commit = _detect_versions(POB_SRC_ROOT).get("commit", "missing")
    if not snaps:
        return {
            "source": "pob2_engine_snapshot",
            "local": "none",
            "remote": "-",
            "status": "NOT_CACHED",
            "notes": "Run `poe2-pob engine-snapshot` to preserve calc engine",
        }
    latest = snaps[-1]
    matches = latest.get("commit") == pob_commit
    status = "UP_TO_DATE" if (latest.get("verified") and matches) else "UPDATE_AVAILABLE"
    return {
        "source": "pob2_engine_snapshot",
        "local": f"{latest['id']} ({latest.get('size_mb', '?')} MB)",
        "remote": pob_commit,
        "status": status,
        "verified": bool(latest.get("verified")),
        "notes": "Verified headless Lua calc snapshot" if latest.get("verified") else "Unverified snapshot",
    }


def check_all_sources(as_json: bool = False, branch: str = "dev") -> dict[str, Any]:
    """Query all upstream PoE2 sources + local engine snapshot status."""
    with httpx.Client(timeout=12.0, follow_redirects=True, headers={"User-Agent": "PoeBuildCreator/0.1"}) as client:
        checks = [
            _check_pob2(client, branch=branch),
            _check_ggg_tree(client),
            _check_repoe(client),
            _check_trade2(client),
            _check_snapshot(),
        ]

    actions: list[str] = []
    for c in checks:
        src = c["source"]
        st = c["status"]
        if src in {"pob2_github", "ggg_skilltree", "repoe_poe2"} and st in {"NOT_CACHED", "UPDATE_AVAILABLE"}:
            actions.append(f"Run `uv run --project poe2/tools poe2-sync` to update {src} ({c['local']} -> {c['remote']}).")
        elif src == "pob2_engine_snapshot" and st in {"NOT_CACHED", "UPDATE_AVAILABLE"}:
            actions.append("Run `uv run --project poe2/tools poe2-pob engine-snapshot` to save a verified PoB2 engine snapshot.")

    pob2_update = checks[0]["status"] in {"NOT_CACHED", "UPDATE_AVAILABLE"}
    has_updates = any(c["status"] in {"NOT_CACHED", "UPDATE_AVAILABLE"} for c in checks)
    report = {
        "sources": checks,
        "recommended_actions": actions,
        "has_updates": has_updates,
        "pob2_update_available": pob2_update,
    }
    if as_json:
        print(json.dumps(report, indent=2))
    else:
        console = Console()
        tbl = Table(title="PoE2 Upstream Sources & Engine Status")
        tbl.add_column("Source")
        tbl.add_column("Local")
        tbl.add_column("Remote")
        tbl.add_column("Status")
        tbl.add_column("Notes")
        for c in checks:
            tbl.add_row(c["source"], str(c["local"]), str(c["remote"]), str(c["status"]), str(c.get("notes", "")))
        console.print(tbl)
        for act in actions:
            console.print(f"[yellow]* {act}[/yellow]")
    return report
