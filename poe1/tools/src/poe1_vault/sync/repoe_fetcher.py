"""Fetch PoE1 JSON datasets from repoe-fork.github.io with ETag caching."""

from __future__ import annotations

import json
from pathlib import Path

import httpx

from poe1_vault.paths import RAW_REPOE_ROOT

REPOE_BASE = "https://repoe-fork.github.io"
REPOE_RAW_DATA = "https://raw.githubusercontent.com/repoe-fork/repoe-fork.github.io/master/data"

REPOE_FILES: dict[str, tuple[str, ...]] = {
    "version.txt": (f"{REPOE_BASE}/version.txt",),
    "exported-version.txt": (f"{REPOE_BASE}/exported-version.txt",),
    "mods.min.json": (f"{REPOE_BASE}/mods.min.json", f"{REPOE_RAW_DATA}/mods.json"),
    "mod_types.json": (f"{REPOE_BASE}/mod_types.json", f"{REPOE_RAW_DATA}/mod_types.json"),
    "base_items.json": (f"{REPOE_BASE}/base_items.min.json", f"{REPOE_BASE}/base_items.json"),
    "item_classes.json": (f"{REPOE_BASE}/item_classes.min.json", f"{REPOE_BASE}/item_classes.json"),
    "tags.json": (f"{REPOE_BASE}/tags.min.json", f"{REPOE_BASE}/tags.json"),
    "tag_details.json": (f"{REPOE_BASE}/tag_details.min.json", f"{REPOE_BASE}/tag_details.json"),
    "gems_minimal.json": (f"{REPOE_BASE}/gems_minimal.min.json", f"{REPOE_BASE}/gems_minimal.json"),
    "gem_tags.json": (f"{REPOE_BASE}/gem_tags.min.json", f"{REPOE_BASE}/gem_tags.json"),
    "active_skill_types.json": (f"{REPOE_BASE}/active_skill_types.min.json", f"{REPOE_BASE}/active_skill_types.json"),
    "cost_types.json": (f"{REPOE_BASE}/cost_types.min.json", f"{REPOE_BASE}/cost_types.json"),
    "crafting_bench_options.json": (f"{REPOE_BASE}/crafting_bench_options.min.json", f"{REPOE_BASE}/crafting_bench_options.json"),
    "essences.json": (f"{REPOE_BASE}/essences.min.json", f"{REPOE_BASE}/essences.json"),
    "fossils.json": (f"{REPOE_BASE}/fossils.min.json", f"{REPOE_BASE}/fossils.json"),
    "cluster_jewels.json": (f"{REPOE_BASE}/cluster_jewels.min.json", f"{REPOE_BASE}/cluster_jewels.json"),
    "cluster_jewel_notables.json": (f"{REPOE_BASE}/cluster_jewel_notables.min.json", f"{REPOE_BASE}/cluster_jewel_notables.json"),
    "characters.json": (f"{REPOE_BASE}/characters.min.json", f"{REPOE_BASE}/characters.json"),
    "default_monster_stats.json": (f"{REPOE_BASE}/default_monster_stats.min.json", f"{REPOE_BASE}/default_monster_stats.json"),
    "stat_translations.json": (f"{REPOE_BASE}/stat_translations.min.json", f"{REPOE_BASE}/stat_translations.json"),
    "stats.json": (f"{REPOE_BASE}/stats.min.json", f"{REPOE_BASE}/stats.json"),
    "uniques.json": (f"{REPOE_BASE}/uniques.min.json", f"{REPOE_BASE}/uniques.json"),
}


def sync_repoe_data(raw_dir: Path = RAW_REPOE_ROOT) -> dict[str, str]:
    """Download RePoE PoE1 datasets using ETag / Last-Modified caching."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    etag_path = raw_dir / "_etags.json"
    etags: dict[str, dict[str, str]] = {}
    if etag_path.is_file():
        etags = json.loads(etag_path.read_text(encoding="utf-8"))

    downloaded = 0
    cached = 0
    with httpx.Client(timeout=90.0, follow_redirects=True) as client:
        for fname, urls in REPOE_FILES.items():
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
    exported = (raw_dir / "exported-version.txt").read_text(encoding="utf-8").strip() if (raw_dir / "exported-version.txt").is_file() else "unknown"
    return {
        "repoe_version": version,
        "repoe_exported_version": exported,
        "downloaded": str(downloaded),
        "cached": str(cached),
    }
