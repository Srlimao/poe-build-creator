---
title: Root Agent Directives
tags:
  - agents
  - rules
  - architecture
updated: 2026-11-25
---

# AGENTS.md — Root Vault Directives

You are working inside `d:\Apps\PoeBuildCreator`, an agent-first Path of Exile build creation and mechanics research vault.

## 1. Context & Data Access Rules (CRITICAL)

- **NEVER read raw multi-megabyte JSONs** under `poe1/data/raw/` or `poe2/data/raw/` or large Lua tables under `poe1/engine/pob-src/src/Data/` or `poe2/engine/pob-src/src/Data/` directly into context.
- **ALWAYS query first** using `uv run --project poe1/tools poe-query ... --json` (PoE1) or `uv run --project poe2/tools poe2-query ... --json` (PoE2) (backed by SQLite FTS5), or inspect compact category-split files under `poe1/data/processed/` or `poe2/data/processed/`.
- **ALWAYS verify math & build numbers** using `uv run --project poe1/tools poe-pob calc <file_or_code> --json` (PoE1) or `uv run --project poe2/tools poe2-pob calc <file_or_code> --json` (PoE2) rather than estimating DPS or EHP by hand.
- **Solved Exile Fallback / Cross-Check**: When desktop PoB lags a patch or the user asks to use Solved Exile (`https://app.solvedexile.com`), follow [`.agents/skills/solved-exile/SKILL.md`](.agents/skills/solved-exile/SKILL.md) to verify or edit builds via the browser UI and PoB XML / share-code round-trip (`encode --copy` / `save-code`).
- **NEVER guess mod legality, unique wording, or support compatibility**: verify via `poe-query` / `poe2-query` (`mod check-item`, `unique`, `skill supports-for`).

## 2. Game Routing

- **Path of Exile 1 (PoE1)**: Read [poe1/AGENTS.md](poe1/AGENTS.md) for the full 8-step build creation workflow, offensive/defensive checklists, and CLI examples.
- **Path of Exile 2 (PoE2)**: Read [poe2/AGENTS.md](poe2/AGENTS.md) for the full 8-step PoE2 build creation workflow, Spirit/defensive checklists, and `poe2-*` CLI examples. For **1.0 / major patch** upgrades, run `poe2-sync` + `poe2-sync --audit` and follow [poe2/1.0-upgrade-checklist.md](poe2/1.0-upgrade-checklist.md).

## 3. Tooling & Code Hygiene Rules

- **Python Dependency Management**: Managed exclusively via `uv` inside `poe1/tools/` and `poe2/tools/` (`pyproject.toml` + `uv.lock`). Never run global `pip install`.
- **Strict File Size Limit**: Every Python module under `poe1/tools/src/` and `poe2/tools/src/` must remain **under 300 lines**. Group code by vertical domain (`sync/`, `extract/`, `index/`, `engine_docs/`, `pob/`).
- **Obsidian-Compatible Markdown**: Use YAML frontmatter (`title`, `tags`, `updated`) and standard relative Markdown links (`[label](relative/path.md)`) instead of `[[wikilinks]]` so every link works in Obsidian, GitHub, and CLI agents.
- **Git Large-File Policy**: Keep `*/data/raw/`, `*/data/index.sqlite`, `*/engine/pob-src/`, `.venv/`, and processed JSONs >5MB untracked in `.gitignore`; commit docs, scripts, build specs, and `*/data/manifest.json`.
