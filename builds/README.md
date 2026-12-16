---
title: Builds Workspace
tags:
  - builds
  - poe1
updated: 2026-11-25
---

# Builds Workspace

Each build lives in its own folder under `builds/poe1/<build-slug>/` or `builds/poe2/<build-slug>/` (copied from [poe1/_template](poe1/_template/README.md) or [poe2/_template](poe2/_template/README.md)).

## Structure per Build

- `README.md` — Build overview, metadata frontmatter, mechanics summary, and offensive/defensive checklist.
- `progression.md` — Campaign/league-start, mid-game, and endgame gear, gem links, passive milestones, and crafting notes.
- `config.json` — Declarative PoB/PoB2 specification compiled by `poe-pob build-xml` / `poe2-pob build-xml`.
- `pob.xml` — Generated or imported Path of Building XML.
- `share-code.txt` — Base64+zlib Path of Building import code.

## Existing Builds

- **PoE1**: [Template](poe1/_template/README.md) | [Smoke Test Build](poe1/_smoke-test/README.md)
- **PoE2**: [Template](poe2/_template/README.md) | [Smoke Test Build](poe2/_smoke-test/README.md)
