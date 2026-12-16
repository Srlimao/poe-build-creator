---
title: PoE1 Vault CLI Tools
tags:
  - poe1
  - cli
  - python
updated: 2026-11-25
---

# PoE1 Vault CLI Tools (`poe1/tools/`)

Managed with `uv` on Python 3.13+.

## Commands

- `uv run --project poe1/tools poe-sync` — Mirror PoB Community, fetch RePoE JSONs, extract normalized JSONs, index PoB Lua symbols, and build `poe1/data/index.sqlite`.
- `uv run --project poe1/tools poe-query` — Query uniques, bases, mods, item mod legality, skills/supports, passive tree nodes/paths, crafting, and world data.
- `uv run --project poe1/tools poe-pob` — List local/vault PoB builds (`list`), inspect gear/skills/tree/config (`inspect`), decode/encode share codes, compile `config.json` -> `pob.xml`, and run headless PoB calculation (`calc`). Accepts `.xml` files (including `Path of Building/Builds/*.xml`), `pob.txt`, build folders, build names, or `pobb.in` URLs directly.
- `uv run --project poe1/tools pytest poe1/tools/tests -v` — Run automated tests.

## Package Layout

- `src/poe1_vault/sync/` — Upstream PoB & RePoE fetchers and pipeline orchestrator
- `src/poe1_vault/extract/` — Lua loader & 7 domain normalizers
- `src/poe1_vault/index/` — SQLite FTS5 schema, builder, and domain query commands
- `src/poe1_vault/engine_docs/` — PoB Lua symbol/line indexer
- `src/poe1_vault/pob/` — Share-code codec, XML builder, and headless PoB runner
