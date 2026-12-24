---
title: Build Progression Plan
tags:
  - poe1
  - progression
  - budget
updated: 2026-12-24
---

# Progression Plan

> [!NOTE] Passive Tree Policy
> Keep **one shared passive tree** across all progression stages (growing additively with level during campaign and reusing the same `<Spec>` across late-game budget tiers). Only split into a separate tree spec when there is a **big respec** (e.g., leveling-to-endgame skill/archetype swap, CI / Low-Life / Crit / Keystone overhaul, Cluster Jewel restructuring, or build-defining unique pivot).

---

## Stage Summary (Verified via `poe-pob calc`)

| Stage | Target Budget | Level | Main Skill | Combined DPS | Life + ES | Phys / Ele Max Hit | Res (F/C/L/Ch) |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| **1. Campaign / Acts 1–10** | Starter / Self-Found | `Lv 1–68` | `<skill>` (4L) | — | — | — | `75 / 75 / 75 / —` |
| **2. Early Maps** | Budget / Starter | `Lv 70–78` | `<skill>` (4L–5L) | — | — | — | `75 / 75 / 75 / 0%+` |
| **3. Budget Atlas (2–4 Stone)** | Low Budget *(Default)* | `Lv 85` | `<skill>` (5L–6L) | — | — | — | `75 / 75 / 75 / 35%+` |
| **4. Mid-Budget T16 / T17** | Mid Budget *(Divines)* | `Lv 90` | `<skill>` (6L) | — | — | — | `75+ / 75+ / 75+ / 75%` |
| **5. High-Budget / Pinnacle & Uber** | High Budget *(Divines)* | `Lv 95+` | `<skill>` (6L) | — | — | — | `80+ / 80+ / 80+ / 75%` |

---

## Part 1 — Campaign / League-Start (By Level, Acts 1–10)

- **Main Links (4L)**: Active Skill + 3 verified supports (`poe-query skill supports-for`)
- **Auras / Utility**: Determination / Grace / Pride / Blood Rage / Molten Shell
- **Passive Milestones**: Additive nodes along the shared tree + Normal/Cruel/Merciless Lab
- **Gear Priorities**: Life + capped Elemental Resistances (75%), movement speed boots, essence-crafted weapon

---

## Part 2 — Late-Game Progression (By Budget & Level)

### Early Maps — `Lv 70–78` (`Starter / Budget`)
- **Passive Tree**: Same shared tree (fill core Life, Res, and accuracy/mana nodes).
- **Links (4L–5L)**: Core supports; keep unreserved Mana >= 1.5x skill cost.
- **Gear**: Life + Elemental Res rares validated with `poe-query mod check-item`, cheap/optional uniques only.

### Budget Atlas / 2–4 Stone — `Lv 85` (`Low Budget — Default Viable Baseline`)
- **Passive Tree**: Same shared tree (no respec required; finish Uber Lab + key masteries).
- **Links (5L–6L)**: Endgame supports verified via `poe-query skill supports-for`.
- **Crafting & Anoint**: Essence + Crafting Bench recipes (`poe-query crafting essences|bench`) and oil anoint (`poe-query crafting anoints`).
- **Pantheons**: Upgraded Major/Minor Pantheons (`poe-query world pantheons`).

### Mid-Budget T16 / T17 — `Lv 90` (`Mid Divines`)
- **Passive Tree**: Same shared tree unless transitioning to a major Cluster Jewel / keystone respec.
- **Upgrades**: Awakened/alt-quality or high-tier supports, Eldritch implicits, chaos res cap (75%), and ailment/CB immunity.
- **Boss Config**: Verify with `isBoss = "Pinnacle"` in `poe-pob calc pob.xml --json`.

### High-Budget / Pinnacle & Uber — `Lv 95+` (`High Divines`)
- **Passive Tree**: Same shared tree (add final jewel sockets / cluster points; document explicitly if a big respec occurs).
- **Upgrades**: Chase uniques, influenced/fractured crafts, Watcher's Eye / Timeless / Corrupted Jewels verified against mod legality rules.
- **Final PoB Snapshot**: Paste updated metrics from `poe-pob calc pob.xml --json` with `isBoss = "Uber"`.
