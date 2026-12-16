"""Canonical path resolution for the PoE Build Creator vault."""

from __future__ import annotations

import os
from pathlib import Path


def find_vault_root(start: Path | None = None) -> Path:
    """Locate the vault root by walking upward for `poe1/tools/pyproject.toml`."""
    cur = (start or Path(__file__)).resolve()
    for parent in (cur, *cur.parents):
        if (parent / "poe1" / "tools" / "pyproject.toml").is_file():
            return parent
    return Path(__file__).resolve().parents[4]


VAULT_ROOT = find_vault_root()
POE1_ROOT = VAULT_ROOT / "poe1"
DATA_ROOT = POE1_ROOT / "data"
RAW_ROOT = DATA_ROOT / "raw"
RAW_REPOE_ROOT = RAW_ROOT / "repoe"
PROCESSED_ROOT = DATA_ROOT / "processed"
INDEX_DB_PATH = DATA_ROOT / "index.sqlite"
MANIFEST_PATH = DATA_ROOT / "manifest.json"
ENGINE_ROOT = POE1_ROOT / "engine"
POB_SRC_ROOT = ENGINE_ROOT / "pob-src"
ENGINE_DOCS_ROOT = ENGINE_ROOT / "docs"
BUILDS_POE1_ROOT = VAULT_ROOT / "builds" / "poe1"


def get_local_pob_install() -> Path | None:
    """Return the local Path of Building Community install directory if present."""
    appdata = os.environ.get("APPDATA")
    if appdata:
        candidate = Path(appdata) / "Path of Building Community"
        if (candidate / "Launch.lua").is_file():
            return candidate
    return None


def get_local_pob_builds_dir() -> Path | None:
    """Return the user's Path of Building Builds directory if present."""
    env_dir = os.environ.get("POB_BUILDS_DIR")
    if env_dir:
        p = Path(env_dir)
        if p.is_dir():
            return p
    home = Path.home()
    for candidate in (
        home / "Documents" / "Path of Building" / "Builds",
        home / "OneDrive" / "Documents" / "Path of Building" / "Builds",
    ):
        if candidate.is_dir():
            return candidate
    return None
