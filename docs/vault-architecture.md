---
title: Vault Architecture
tags:
  - architecture
  - pipeline
  - sqlite
updated: 2026-11-25
---

# Vault Architecture

## Design Principles

1. **Dual-Source Truth**:
   - **Path of Building Community** (`poe1/engine/pob-src/`) provides exact PoB uniques (including variants and PoB mod tags), skill/support calc definitions, base items, passive tree `tree.lua`, boss presets, pantheons, minions, spectres, and the authoritative Lua calculation engine (`Calcs.lua`).
   - **RePoE (`repoe-fork.github.io`)** (`poe1/data/raw/repoe/`) provides GGPK-accurate `mods.min.json` spawn weights, mod groups, domain/tag rules, crafting bench recipes, essences, fossils, gem tags, and `stat_translations.json`.
2. **Category-Split Processed JSONs + SQLite FTS5**:
   - Raw files (20–45 MB each) are normalized into clean, domain-split JSONs under `poe1/data/processed/`.
   - All entities are indexed into `poe1/data/index.sqlite` with FTS5 virtual tables and passive graph adjacency edges so `poe-query` returns exact answers in milliseconds.
3. **Headless PoB Verification**:
   - `poe-pob calc` boots PoB's `HeadlessWrapper.lua` via LuaJIT (`poe1/engine/pob-src/`) to evaluate real builds and emit structured JSON metrics.
4. **Git Large-File Strategy**:
   - Docs, `AGENTS.md` playbooks, Python CLI tools, build configs, and `poe1/data/manifest.json` are tracked in Git.
   - Regenerable blobs (`raw/`, `pob-src/`, `index.sqlite`, `.venv/`, JSONs >5MB) are gitignored and rebuilt via `uv run --project poe1/tools poe-sync`.

## PoE2 Support (`poe2/`)

`poe2/` mirrors `poe1/`'s vertical layout (`engine/`, `data/`, `tools/`, `AGENTS.md`, `README.md`) targeting `PathOfBuildingCommunity/PathOfBuilding-PoE2` (`dev` branch, tree `0_5`) and `https://repoe-fork.github.io/poe2/`, with `poe2-sync`, `poe2-query`, and `poe2-pob` CLIs and `<PathOfBuilding2>` headless calculation support.
