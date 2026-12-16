"""Fetch official GGG PoE2 passive skill tree export with ETag caching."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from poe2_vault.paths import RAW_GGG_TREE_ROOT

GGG_TREE_REPO = "grindinggear/poe2-skilltree-export"
GGG_TREE_DATA_URL = f"https://raw.githubusercontent.com/{GGG_TREE_REPO}/main/data.json"
GGG_TREE_TAGS_URL = f"https://api.github.com/repos/{GGG_TREE_REPO}/tags?per_page=5"


def _fetch_latest_tag(client: httpx.Client, cached_tag: str = "unknown") -> str:
    try:
        resp = client.get(GGG_TREE_TAGS_URL, headers={"User-Agent": "PoeBuildCreator/0.1"})
        if resp.status_code == 200:
            tags = resp.json()
            if isinstance(tags, list) and tags and isinstance(tags[0], dict):
                return str(tags[0].get("name") or cached_tag)
    except (httpx.HTTPError, ValueError):
        pass
    return cached_tag


def sync_ggg_tree(raw_dir: Path = RAW_GGG_TREE_ROOT) -> dict[str, Any]:
    """Download grindinggear/poe2-skilltree-export `data.json` with ETag caching."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    data_path = raw_dir / "data.json"
    meta_path = raw_dir / "_meta.json"
    meta: dict[str, Any] = {}
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))

    headers: dict[str, str] = {"User-Agent": "PoeBuildCreator/0.1"}
    if data_path.is_file():
        if meta.get("etag"):
            headers["If-None-Match"] = str(meta["etag"])
        if meta.get("last_modified"):
            headers["If-Modified-Since"] = str(meta["last_modified"])

    status = "cached"
    with httpx.Client(timeout=90.0, follow_redirects=True) as client:
        resp = client.get(GGG_TREE_DATA_URL, headers=headers)
        if resp.status_code == 304 and data_path.is_file():
            status = "cached"
        elif resp.status_code == 200:
            data_path.write_bytes(resp.content)
            meta["etag"] = resp.headers.get("ETag", "")
            meta["last_modified"] = resp.headers.get("Last-Modified", "")
            status = "downloaded"
        else:
            resp.raise_for_status()

        tag = _fetch_latest_tag(client, cached_tag=str(meta.get("tag") or "unknown"))

    size_bytes = data_path.stat().st_size if data_path.is_file() else 0
    meta.update({
        "repo": GGG_TREE_REPO,
        "tag": tag,
        "bytes": size_bytes,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    })
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return {
        "ggg_tree_tag": tag,
        "status": status,
        "bytes": size_bytes,
    }
