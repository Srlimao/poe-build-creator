"""Canonical path resolution for the PoE2 Build Creator vault."""

from __future__ import annotations

import os
from pathlib import Path


def find_vault_root(start: Path | None = None) -> Path:
    """Locate the vault root by walking upward for `poe2/tools/pyproject.toml`."""
    cur = (start or Path(__file__)).resolve()
    for parent in (cur, *cur.parents):
        if (parent / "poe2" / "tools" / "pyproject.toml").is_file():
            return parent
    return Path(__file__).resolve().parents[4]


VAULT_ROOT = find_vault_root()
POE2_ROOT = VAULT_ROOT / "poe2"
DATA_ROOT = POE2_ROOT / "data"
RAW_ROOT = DATA_ROOT / "raw"
RAW_REPOE_ROOT = RAW_ROOT / "repoe"
RAW_GGG_TREE_ROOT = RAW_ROOT / "ggg_tree"
RAW_PATCH_NOTES_ROOT = RAW_ROOT / "patch_notes"
PROCESSED_ROOT = DATA_ROOT / "processed"
PATCH_NOTES_PROCESSED_ROOT = PROCESSED_ROOT / "patch_notes"
INDEX_DB_PATH = DATA_ROOT / "index.sqlite"
MANIFEST_PATH = DATA_ROOT / "manifest.json"
OAUTH_TOKEN_CACHE_PATH = DATA_ROOT / ".poe2_oauth_tokens.json"
TRADE2_STATS_CACHE_PATH = DATA_ROOT / ".trade2_stats_cache.json"
TRADE2_CX_CACHE_PATH = DATA_ROOT / ".trade2_cx_cache.json"
MENTOR_STATE_PATH = DATA_ROOT / ".mentor_state.json"
ENGINE_ROOT = POE2_ROOT / "engine"
POB_SRC_ROOT = ENGINE_ROOT / "pob-src"
ENGINE_SNAPSHOTS_ROOT = ENGINE_ROOT / "snapshots"
ENGINE_DOCS_ROOT = ENGINE_ROOT / "docs"
PATCH_NOTES_DOCS_ROOT = POE2_ROOT / "patch-notes"
BUILDS_POE2_ROOT = VAULT_ROOT / "builds" / "poe2"


def get_local_pob2_install() -> Path | None:
    """Return the local Path of Building Community (PoE2) install directory if present."""
    candidates: list[Path] = []
    appdata = os.environ.get("APPDATA")
    if appdata:
        candidates.append(Path(appdata) / "Path of Building Community (PoE2)")
    candidates.append(Path(r"C:\Program Files\Path of Building Community (PoE2)"))
    for candidate in candidates:
        if (candidate / "Launch.lua").is_file():
            return candidate
    return None


def get_local_pob2_builds_dir() -> Path | None:
    """Return the user's Path of Building (PoE2) Builds directory if present."""
    env_dir = os.environ.get("POB2_BUILDS_DIR")
    if env_dir:
        p = Path(env_dir)
        if p.is_dir():
            return p
    home = Path.home()
    for candidate in (
        home / "Documents" / "Path of Building (PoE2)" / "Builds",
        home / "OneDrive" / "Documents" / "Path of Building (PoE2)" / "Builds",
    ):
        if candidate.is_dir():
            return candidate
    return None


def get_local_pob2_settings_path() -> Path | None:
    """Return the user's Path of Building (PoE2) Settings.xml path if present."""
    env_path = os.environ.get("POB2_SETTINGS_XML")
    if env_path:
        p = Path(env_path).expanduser()
        if p.is_file():
            return p
    home = Path.home()
    for candidate in (
        home / "Documents" / "Path of Building (PoE2)" / "Settings.xml",
        home / "OneDrive" / "Documents" / "Path of Building (PoE2)" / "Settings.xml",
    ):
        if candidate.is_file():
            return candidate
    return None
