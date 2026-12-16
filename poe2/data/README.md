---
title: PoE2 Data Catalog & Schemas
tags:
  - poe2
  - data
  - sqlite
updated: 2026-11-26
---

# PoE2 Data Catalog

All game data is synchronized from **Path of Building Community (PoE2)** (`PathOfBuilding-PoE2`) and **RePoE (`repoe-fork.github.io/poe2/`)** via `uv run --project poe2/tools poe2-sync`.

## Directory Layout

- `manifest.json` *(Git-tracked)* — Active PoB2 version, passive tree version, RePoE PoE2 version, sync timestamp, and entity counts.
- `raw/` *(gitignored)* — Unmodified RePoE PoE2 JSON snapshots with `_etags.json` cache headers.
- `index.sqlite` *(gitignored)* — SQLite + FTS5 database queried by `poe2-query`.
- `processed/` — Normalized, category-split JSONs:
  - `uniques/` — Unique items split by slot (`amulet.json`, `body.json`, `crossbow.json`, `focus.json`, ..., `index.json`).
  - `bases/` — Item bases split by slot + `index.json`.
  - `mods/` — `mod_rules.json`, `explicit_by_slot/*.json`, `runes_soulcores.json`, `veiled.json`, `corrupted.json`, `flask.json`, `charm.json`, `jewel.json`, `incursion_limb.json`, `map.json`, `item_exclusive.json`.
  - `skills/` — `active_{str,dex,int}.json`, `supports_{str,dex,int}.json`, `other.json`, `skill_support_rules.json`, `gem_tags.json`, `gems_index.json`.
  - `passives/` — `classes_ascendancies.json`, `keystones.json`, `notables.json`, `emotions_anoints.json`, `timeless_meta.json`, `tree_graph.json`.
  - `crafting/` — `essences.json`, `liquid_emotions.json`, `augments.json`, `item_classes_tags.json`.
  - `world/` — `bosses.json`, `quest_rewards.json`, `minions.json`, `spectres.json`, `world_areas.json`, `monster_stats.json`.
