"""Fetch PoE2 JSON datasets from repoe-fork.github.io/poe2 with ETag caching."""

from __future__ import annotations

import json
from pathlib import Path

import httpx

from poe2_vault.paths import RAW_REPOE_ROOT

REPOE2_BASE = "https://repoe-fork.github.io/poe2"

REPOE2_FILES: dict[str, tuple[str, ...]] = {
    "version.txt": (f"{REPOE2_BASE}/version.txt",),
    "active_skill_types.json": (f"{REPOE2_BASE}/active_skill_types.min.json", f"{REPOE2_BASE}/active_skill_types.json"),
    "ascendancies.json": (f"{REPOE2_BASE}/ascendancies.min.json", f"{REPOE2_BASE}/ascendancies.json"),
    "augments.json": (f"{REPOE2_BASE}/augments.min.json", f"{REPOE2_BASE}/augments.json"),
    "base_items.json": (f"{REPOE2_BASE}/base_items.min.json", f"{REPOE2_BASE}/base_items.json"),
    "buffs.json": (f"{REPOE2_BASE}/buffs.min.json", f"{REPOE2_BASE}/buffs.json"),
    "characters.json": (f"{REPOE2_BASE}/characters.min.json", f"{REPOE2_BASE}/characters.json"),
    "cost_types.json": (f"{REPOE2_BASE}/cost_types.min.json", f"{REPOE2_BASE}/cost_types.json"),
    "default_monster_stats.json": (f"{REPOE2_BASE}/default_monster_stats.min.json", f"{REPOE2_BASE}/default_monster_stats.json"),
    "gem_tags.json": (f"{REPOE2_BASE}/gem_tags.min.json", f"{REPOE2_BASE}/gem_tags.json"),
    "item_classes.json": (f"{REPOE2_BASE}/item_classes.min.json", f"{REPOE2_BASE}/item_classes.json"),
    "keywords.json": (f"{REPOE2_BASE}/keywords.min.json", f"{REPOE2_BASE}/keywords.json"),
    "mods.min.json": (f"{REPOE2_BASE}/mods.min.json", f"{REPOE2_BASE}/mods.json"),
    "mods_by_base.min.json": (f"{REPOE2_BASE}/mods_by_base.min.json", f"{REPOE2_BASE}/mods_by_base.json"),
    "skill_gems.json": (f"{REPOE2_BASE}/skill_gems.min.json", f"{REPOE2_BASE}/skill_gems.json"),
    "skills.json": (f"{REPOE2_BASE}/skills.min.json", f"{REPOE2_BASE}/skills.json"),
    "stat_value_handlers.json": (f"{REPOE2_BASE}/stat_value_handlers.min.json", f"{REPOE2_BASE}/stat_value_handlers.json"),
    "tag_details.json": (f"{REPOE2_BASE}/tag_details.min.json", f"{REPOE2_BASE}/tag_details.json"),
    "tags.json": (f"{REPOE2_BASE}/tags.min.json", f"{REPOE2_BASE}/tags.json"),
    "uniques.json": (f"{REPOE2_BASE}/uniques.min.json", f"{REPOE2_BASE}/uniques.json"),
    "world_areas.json": (f"{REPOE2_BASE}/world_areas.min.json", f"{REPOE2_BASE}/world_areas.json"),
}


def sync_repoe_data(raw_dir: Path = RAW_REPOE_ROOT) -> dict[str, str]:
    """Download RePoE PoE2 datasets using ETag / Last-Modified caching."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    etag_path = raw_dir / "_etags.json"
    etags: dict[str, dict[str, str]] = {}
    if etag_path.is_file():
        etags = json.loads(etag_path.read_text(encoding="utf-8"))

    downloaded = 0
    cached = 0
    with httpx.Client(timeout=90.0, follow_redirects=True) as client:
        for fname, urls in REPOE2_FILES.items():
            dest = raw_dir / fname
            headers: dict[str, str] = {"User-Agent": "PoeBuildCreator/0.1"}
            meta = etags.get(fname, {})
            if dest.is_file():
                if meta.get("etag"):
                    headers["If-None-Match"] = meta["etag"]
                if meta.get("last_modified"):
                    headers["If-Modified-Since"] = meta["last_modified"]

            last_resp: httpx.Response | None = None
            for url in urls:
                resp = client.get(url, headers=headers)
                last_resp = resp
                if resp.status_code == 304 and dest.is_file():
                    cached += 1
                    break
                if resp.status_code == 200:
                    dest.write_bytes(resp.content)
                    etags[fname] = {
                        "etag": resp.headers.get("ETag", ""),
                        "last_modified": resp.headers.get("Last-Modified", ""),
                    }
                    downloaded += 1
                    break
            else:
                if last_resp is not None:
                    last_resp.raise_for_status()

    etag_path.write_text(json.dumps(etags, indent=2), encoding="utf-8")
    version = (raw_dir / "version.txt").read_text(encoding="utf-8").strip() if (raw_dir / "version.txt").is_file() else "unknown"
    return {
        "repoe_version": version,
        "downloaded": str(downloaded),
        "cached": str(cached),
    }
