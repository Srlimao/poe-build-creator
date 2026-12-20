"""Fetch or update Path of Building Community (PoE2) source into poe2/engine/pob-src."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import httpx

from poe2_vault.paths import POB_SRC_ROOT, get_local_pob2_install

POB2_REPO_URL = "https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2.git"
RAW_BASE = "https://raw.githubusercontent.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/dev"


def _copy_local_fallback(dest: Path) -> bool:
    local_pob = get_local_pob2_install()
    if not local_pob:
        return False
    src_dir = dest / "src"
    rt_lua = dest / "runtime" / "lua"
    src_dir.mkdir(parents=True, exist_ok=True)
    rt_lua.mkdir(parents=True, exist_ok=True)

    for folder in ("Modules", "Classes", "Data", "TreeData"):
        target = src_dir / folder
        if (local_pob / folder).is_dir():
            shutil.copytree(local_pob / folder, target, dirs_exist_ok=True)
    for fname in ("Launch.lua", "GameVersions.lua", "manifest.xml"):
        if (local_pob / fname).is_file():
            shutil.copy2(local_pob / fname, src_dir / fname)
            if fname == "manifest.xml":
                shutil.copy2(local_pob / fname, dest / fname)
    if (local_pob / "lua").is_dir():
        shutil.copytree(local_pob / "lua", rt_lua, dirs_exist_ok=True)

    for headless_file in ("HeadlessWrapper.lua", "_SimpleGraphic.def.lua"):
        target = src_dir / headless_file
        if not target.is_file():
            try:
                resp = httpx.get(f"{RAW_BASE}/src/{headless_file}", timeout=20.0)
                if resp.status_code == 200:
                    target.write_text(resp.text, encoding="utf-8")
            except httpx.HTTPError:
                pass
    return True


def detect_local_desktop_pob2() -> dict[str, str] | None:
    """Inspect local desktop PoB2 install manifest if present."""
    local_pob = get_local_pob2_install()
    if not local_pob:
        return None
    info = {"path": str(local_pob), "pob_version": "unknown", "branch": "unknown"}
    manifest_path = local_pob / "manifest.xml"
    if manifest_path.is_file():
        mtext = manifest_path.read_text(encoding="utf-8", errors="replace")
        m_ver = re.search(r'number="([^"]+)"', mtext)
        m_br = re.search(r'branch="([^"]+)"', mtext)
        if m_ver:
            info["pob_version"] = m_ver.group(1)
        if m_br:
            info["branch"] = m_br.group(1)
    return info


def _detect_versions(pob_src: Path) -> dict[str, str]:
    info = {"pob_version": "unknown", "latest_tree_version": "0_5", "commit": "local", "branch": "unknown", "dirty": "false"}
    gv_path = pob_src / "src" / "GameVersions.lua"
    if gv_path.is_file():
        text = gv_path.read_text(encoding="utf-8", errors="replace")
        m_list = re.search(r"treeVersionList\s*=\s*\{([^}]+)\}", text, re.S)
        if m_list:
            versions = re.findall(r'"([^"]+)"', m_list.group(1))
            if versions:
                info["latest_tree_version"] = versions[-1]
    manifest_path = pob_src / "manifest.xml"
    if not manifest_path.is_file():
        manifest_path = pob_src / "src" / "manifest.xml"
    if manifest_path.is_file():
        mtext = manifest_path.read_text(encoding="utf-8", errors="replace")
        m_ver = re.search(r'number="([^"]+)"', mtext)
        if m_ver:
            info["pob_version"] = m_ver.group(1)
    if (pob_src / ".git").is_dir():
        res = subprocess.run(
            ["git", "-C", str(pob_src), "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0:
            info["commit"] = res.stdout.strip()
        br = subprocess.run(
            ["git", "-C", str(pob_src), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
        if br.returncode == 0:
            info["branch"] = br.stdout.strip()
        st = subprocess.run(
            ["git", "-C", str(pob_src), "status", "--porcelain", "--untracked-files=no"],
            capture_output=True,
            text=True,
            check=False,
        )
        if st.returncode == 0 and st.stdout.strip():
            info["dirty"] = "true"
    return info


def sync_pob_source(
    use_local: bool = False,
    branch: str = "dev",
    reset_dirty: bool = True,
    pob_src: Path = POB_SRC_ROOT,
    repo_url: str = POB2_REPO_URL,
) -> dict[str, str]:
    """Clone or update PoB2 Community into `poe2/engine/pob-src`, with local fallback."""
    pob_src.parent.mkdir(parents=True, exist_ok=True)
    source_mode = f"github:{branch}"
    warning = ""
    if use_local:
        if not _copy_local_fallback(pob_src):
            raise RuntimeError("Local PoB2 install not found in AppData or Program Files.")
        source_mode = "local-appdata"
    elif (pob_src / ".git").is_dir():
        fetch_res = subprocess.run(
            ["git", "-C", str(pob_src), "fetch", "--depth", "1", "origin", branch],
            capture_output=True,
            text=True,
            check=False,
        )
        if fetch_res.returncode != 0:
            source_mode = "github-cached"
            warning = fetch_res.stderr.strip() or fetch_res.stdout.strip() or "git fetch failed"
        elif reset_dirty:
            co_res = subprocess.run(
                ["git", "-C", str(pob_src), "checkout", "-f", "-B", branch, "FETCH_HEAD"],
                capture_output=True,
                text=True,
                check=False,
            )
            cl_res = subprocess.run(
                ["git", "-C", str(pob_src), "clean", "-fd", "-e", ".headless_user"],
                capture_output=True,
                text=True,
                check=False,
            )
            if co_res.returncode != 0 or cl_res.returncode != 0:
                source_mode = "github-cached"
                warning = (co_res.stderr or cl_res.stderr or "git checkout/clean failed").strip()
        else:
            mg_res = subprocess.run(
                ["git", "-C", str(pob_src), "merge", "--ff-only", "FETCH_HEAD"],
                capture_output=True,
                text=True,
                check=False,
            )
            if mg_res.returncode != 0:
                source_mode = "github-cached"
                warning = mg_res.stderr.strip() or "git merge --ff-only failed"
    elif not (pob_src / "src" / "Modules").is_dir():
        res = subprocess.run(
            ["git", "clone", "--depth", "1", "--branch", branch, repo_url, str(pob_src)],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            if not _copy_local_fallback(pob_src):
                raise RuntimeError(f"Failed to clone PoB2 and no local install found: {res.stderr}")
            source_mode = "local-appdata"
    else:
        source_mode = "local-cached"

    versions = _detect_versions(pob_src)
    versions["source_mode"] = source_mode
    if warning:
        versions["warning"] = warning
    return versions
