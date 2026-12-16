---
title: PoE2 Vault CLI Tools
tags:
  - poe2
  - cli
  - python
updated: 2026-11-26
---

# PoE2 Vault CLI Tools (`poe2/tools/`)

Managed with `uv` on Python 3.13+.

## Commands

- `uv run --project poe2/tools poe2-sync` — Mirror PoB2 Community (`PathOfBuilding-PoE2`), fetch RePoE PoE2 JSONs, extract normalized JSONs, index PoB2 Lua symbols, and build `poe2/data/index.sqlite` (pass `--local` to copy from your local AppData/Program Files PoB2 install).
- `uv run --project poe2/tools poe2-query` — Query uniques, bases, mods, item mod legality, skills/supports, passive tree nodes/paths, crafting (essences, liquid emotions, runes/soul cores, anoints), world data (bosses, quests, minions, spectres, areas), and `patch` deltas/build audits (`patch search|entity|section|summary|audit-build`).
- `uv run --project poe2/tools poe2-pob` — List local/vault PoB2 builds (`list`), inspect gear/skills/tree/config (`inspect`), decode/encode share codes, compile `config.json` -> `pob.xml`, and run headless PoB2 calculation (`calc`).
- `uv run --project poe2/tools pytest poe2/tools/tests -v` — Run automated tests.

## Package Layout

- `src/poe2_vault/sync/` — Upstream PoB2 & RePoE2 fetchers and pipeline orchestrator
- `src/poe2_vault/extract/` — Lua loader, patch notes HTML parser/extractor (`patch_notes_extractor.py`), and 7 domain normalizers
- `src/poe2_vault/index/` — SQLite FTS5 schema, builder, and domain query commands
- `src/poe2_vault/engine_docs/` — PoB2 Lua symbol/line indexer
- `src/poe2_vault/pob/` — Share-code codec, `<PathOfBuilding2>` XML builder, and headless PoB2 runner
