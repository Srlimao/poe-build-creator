---
title: PoE1 Data Catalog & Schemas
tags:
  - poe1
  - data
  - sqlite
updated: 2026-11-25
---

# PoE1 Data Catalog

All game data is synchronized from **Path of Building Community** and **RePoE (`repoe-fork.github.io`)** via `uv run --project poe1/tools poe-sync`.

## Directory Layout

- `manifest.json` *(Git-tracked)* — Active PoB version, passive tree version, RePoE export version, sync timestamp, and entity counts.
- `raw/` *(gitignored)* — Unmodified RePoE JSON snapshots with `_etags.json` cache headers.
- `index.sqlite` *(gitignored)* — SQLite + FTS5 database queried by `poe-query`.
- `processed/` — Normalized, category-split JSONs:
  - `uniques/` — Unique items split by slot (`amulet.json`, `body.json`, ..., `special_*.json`, `index.json`).
  - `bases/` — Item bases split by slot + `index.json`.
  - `mods/` — `mod_rules.json`, `explicit_by_slot/*.json`, `master_bench.json`, `veiled.json`, `delve.json`, `corrupted.json`, `eldritch.json`, `synthesis.json`, `flask.json`, `tincture.json`, `jewel.json`, `abyss_jewel.json`, `cluster_jewel.json`.
  - `skills/` — `active_{str,dex,int}.json`, `supports_{str,dex,int}.json`, `special_gems.json`, `skill_support_rules.json`, `gem_tags.json`, `gems_index.json`.
  - `passives/` — `classes_ascendancies.json`, `keystones.json`, `masteries.json`, `notables.json`, `cluster_jewels.json`, `tattoos.json`, `oils_anoints.json`, `timeless_meta.json`, `tree_graph.json`.
  - `crafting/` — `essences.json`, `fossils.json`, `crafting_bench.json`, `beastcraft.json`, `enchantments.json`, `item_classes_tags.json`.
  - `world/` — `bosses.json`, `pantheons.json`, `bandits.json`, `minions.json`, `spectres.json`, `monster_stats.json`.
