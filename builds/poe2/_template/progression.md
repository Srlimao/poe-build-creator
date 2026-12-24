---
title: PoE2 Build Progression Plan
tags:
  - poe2
  - progression
  - budget
updated: 2026-12-24
---

# PoE2 Progression Plan

> [!NOTE] Passive Tree Policy
> Keep **one shared, unified passive tree** across all progression stages (additive progressive `level_interval` brackets for campaign leveling in `.build`, and a single unified endgame tree across all late-game budget tiers). Only split into a separate `<Spec>` or use closed `[min, max]` respec ranges when there is a **big respec** (e.g., leveling pivot, Giant's Blood / CI / Crit / Keystone overhaul, or build-defining unique swap).

> [!TIP] Live Pricing Basis
> Verify current league prices for budget and upgrade tiers using `uv run --project poe2/tools poe2-pob trade-rates --league "<League>" --json` and `poe2-pob trade-search`.

---

## Stage Summary (Verified via `poe2-pob calc`)

| Stage | Target Budget | Level | Active Skill | Combined DPS | Life + ES | Phys / Ele Max Hit | Res (F/C/L/Ch) | Spirit (Tot/Used) | Total EHP |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Campaign (Acts 1–6)** | Starter / `< 1–3c` | `Lv 1–65` | `<skill>` (4L–5L) | — | — | — | `50%+ Ele / 0%+ Ch` | — | — |
| **2. Early Maps (T1–T10)** | Budget *(Few Chaos)* | `Lv 70–78` | `<skill>` (5L) | — | — | — | `75 / 75 / 75 / 0–15%+` | — | — |
| **3. Budget T15 Safe** ★ | Low Budget *(Default)* | `Lv 85` | `<skill>` (5L–6L) | — | — | — | `75 / 75 / 75 / 50%+` | — | — |
| **4. Mid-Budget T15–T16** | Mid Budget *(Divines)* | `Lv 90` | `<skill>` (6L) | — | — | — | `75+ / 75+ / 75+ / 75%` | — | — |
| **5. High-Budget / Pinnacle & Uber** | High Budget *(Divines)* | `Lv 95+` | `<skill>` (6L) | — | — | — | `75+ / 75+ / 75+ / 75%` | — | — |

*★ Active default budget-viable target in `pob.xml`.*

---

## Part 1 — Campaign Progression (By Level, `Lv 1–65`)

- **Acts 1–2 (`Lv 1–22`)**: Starter skill + verified supports (`poe2-query skill supports-for`); open passive stage brackets ~4–6 levels early in `.build`.
- **Acts 2–4 (`Lv 23–40`)**: First/second Ascendancy Trial nodes, Spirit reservation setup (`SpiritUnreserved >= 0`), and Freeze/Stun/Bleed Charm coverage.
- **Acts 4–6 (`Lv 41–65`)**: Finish additive campaign tree toward endgame shape, cap Elemental Resistances toward 75%, socket affordable Runes/Soul Cores (`poe2-query crafting augments`), and blend skill/support/gear transitions by 2–3 levels in `.build`.

---

## Part 2 — Late-Game Progression (By Budget & Level)

### Early Maps (T1–T10) — `Lv 70–78` (`Budget / Few Chaos`)
- **Passive Tree**: Same unified tree (allocate remaining core defence, Spirit, and accuracy nodes).
- **Links & Spirit**: 5L active setup; confirm `SpiritUnreserved >= 0` with all persistent buffs/minions enabled.
- **Gear, Runes & Charms**: Affordable rares validated via `poe2-query mod check-item`, budget Runes/Soul Cores, and essential Charm slots (up to 6 Charm slots in 1.0.0).

### Budget T15 Safe — `Lv 85` (`Low Budget — Default Viable Baseline`)
- **Passive Tree**: Same unified endgame tree (no respec needed).
- **Upgrades**: Cap Elemental Res (75%+), push Chaos Res (`50%+`; critical because Chaos deals 2x vs ES), reach 98–100% Accuracy (or Resolute Technique), and grab a budget Liquid Emotion anoint (`poe2-query crafting anoints`).
- **Verification**: Check `poe2-pob calc pob.xml --json` against [PoE2 Benchmarks](../../../poe2/AGENTS.md).

### Mid-Budget T15–T16 — `Lv 90` (`Mid Divines`)
- **Passive Tree**: Same unified endgame tree unless explicitly pivoting into a big respec.
- **Upgrades**: Full 6L setup, capped 75% Chaos Res, upgraded Runes/Soul Cores, better jewels (verify Ruby/Emerald/Sapphire weight tags), and higher gem levels (`+Skills`).
- **Boss Config**: Verify with `Pinnacle` boss preset (`poe2-query world bosses --json`).

### High-Budget / Pinnacle & Uber — `Lv 95+` (`High Divines`)
- **Passive Tree**: Same unified tree (final jewel sockets/notables; document explicitly if a big respec is used).
- **Upgrades**: Chase uniques, top-tier Essence/Bloodmarked crafts validated with `poe2-query mod check-item`, high-end Soul Cores, and corrupted/optimal jewels.
- **Final PoB2 Snapshot**: Paste updated metrics from `poe2-pob calc pob.xml --json` and re-run `poe2-pob validate-build <file.build> --json --strict`.
