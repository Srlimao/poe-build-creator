---
title: Builds Workspace
tags:
  - builds
  - poe1
  - poe2
updated: 2026-12-24
---

# Builds Workspace

Each build lives in its own folder under `builds/poe1/<build-slug>/` or `builds/poe2/<build-slug>/` (copied from [poe1/_template](poe1/_template/README.md) or [poe2/_template](poe2/_template/README.md)).

## Structure per Build

- `README.md` — Build overview, metadata frontmatter, mechanics summary, and offensive/defensive checklist.
- `progression.md` — Campaign progression by level, late-game progression by **budget and level**, gear/gem milestones, crafting notes, and passive tree notes (single shared tree unless big respecs).
- `config.json` — Declarative PoB/PoB2 specification compiled by `poe-pob build-xml` / `poe2-pob build-xml`.
- `pob.xml` — Generated or imported Path of Building XML.
- `share-code.txt` — Base64+zlib Path of Building import code.

## Default Build & Progression Conventions

- **Budget-First by Default**: Unless explicitly specified otherwise, every build must run comfortably on a budget (accessible rares and cheap/optional uniques). Put expensive/chase items in higher late-game budget tiers.
- **Single Shared Passive Tree Unless Big Respecs**: Keep one consistent passive tree across progression (additive points by level; same tree reused across late-game budget tiers). Only split into separate tree specs/variants for a **big respec** (major leveling pivot, keystone/archetype overhaul, Cluster Jewel restructuring, or build-defining unique swap).
- **Late-Game Progression by Budget & Level**: Campaign/early stages progress by character level; late-game/endgame stages pair a **budget tier with a character level target**.

## Existing Builds

- **PoE1**: [Template](poe1/_template/README.md) | [Smoke Test Build](poe1/_smoke-test/README.md)
- **PoE2**: [Template](poe2/_template/README.md) | [Smoke Test Build](poe2/_smoke-test/README.md)
