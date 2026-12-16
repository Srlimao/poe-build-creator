---
title: PoE2 Patch Notes Hub
tags:
  - poe2
  - patch-notes
  - moc
updated: 2026-12-08
---

# PoE2 Patch Notes & Release Deltas

Official Path of Exile 2 patch notes integrated into the vault as a queryable delta and overlay layer on top of the current PoB2 (`0.23.1` / Tree `0_5`) + RePoE (`0.5.5.10`) database.

## Documents

- **[1.0.0 Mechanics Delta](1.0.0-mechanics-delta.md)** — Curated summary of core formula, ailment, crit, spell-gear, passive tree, and campaign changes in Content Update 1.0.0.
- **[Full 1.0.0 Patch Notes](1.0.0-full.md)** — Complete, deduplicated Markdown archive of *Content Update 1.0.0 — Path of Exile 2: Full Release* (1,438 extracted entries).

## CLI Lookup Commands

```powershell
# High-level 1.0.0 counts & curated entity lists
uv run --project poe2/tools poe2-query patch summary --json

# Full-text search across 1.0.0 patch notes
uv run --project poe2/tools poe2-query patch search "Corrupted Blood" --json

# Lookup all notes for an entity (handles renames & multi-tier supports)
uv run --project poe2/tools poe2-query patch entity "Alpha's Howl" --json
uv run --project poe2/tools poe2-query patch entity "Find Weakness" --json

# Browse a section or subsection
uv run --project poe2/tools poe2-query patch section "Warbringer" --json

# Audit an existing PoE2 build against 1.0.0 changes
uv run --project poe2/tools poe2-query patch audit-build builds/poe2/tactician-passive-aurabot/config.json --json
```

> [!NOTE] Overlay Behavior
> Standard `poe2-query` commands (`unique`, `skill search`, `skill supports-for`, `passive search`, `crafting augments`, `world quests`) automatically attach `patch_notes_1_0` entries to matching 0.5 entities and surface newly added 1.0.0 entities as stubs (`source: "patch_1.0.0_notes"`) until PoB2 1.0 and RePoE 1.0 datamines arrive.
