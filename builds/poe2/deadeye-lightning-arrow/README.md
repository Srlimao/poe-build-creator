---
title: Deadeye Lightning Arrow & Lightning Rod (PoE2 1.0)
tags:
  - poe2
  - ranger
  - deadeye
  - lightning-arrow
  - lightning-rod
  - bow
  - league-starter
updated: 2026-12-12
---

# Deadeye Lightning Arrow & Lightning Rod (PoE2 1.0)

A fast-clearing, boss-melting **Ranger (Deadeye)** bow build built around **electric arrows** (`Lightning Arrow`, `Lightning Rod`, `Electrocuting Arrow`, and `Stormcaller Arrow` while leveling). It pairs **Chaining Lightning beams** with **ground-planted Lightning Rods**, **Electrocute**, **Frenzy Charge-empowered Barrage**, and **auto-applied Voltaic Mark via Called Shots**.

The **in-game Build Planner** file ([deadeye-lightning-arrow.build](deadeye-lightning-arrow.build)) uses **PoE2's official Build Planner JSON format** with non-duplicated progressive `level_interval` ranges (`[1, 100]`, `[23, 100]`, `[41, 100]`, `[66, 100]`) across passives, skills, supports, and gear slots — drop it into `Documents\My Games\Path of Exile 2\BuildPlanner\` or open in `Poe2Builder` / `poe2builder.com`. All 4 passive tree stages are also embedded in [pob.xml](pob.xml) for Path of Building 2.

---

## 1. Core Electric Arrow Synergy

- **Clear (`Lightning Arrow`)**: Fires a charged arrow (80% Phys → Lightning conversion) that shoots **Chaining Lightning beams** on hitting enemies or terrain. In **1.0.0**, `Lightning Arrow` attack speed was buffed to **100% of base** (up from 90%).
- **Single-Target Engine (`Lightning Rod` + `Barrage`)**: `Lightning Rod` (100% Phys → Lightning conversion) plants arrows in the ground around a boss. Every `Lightning Arrow` beam chains into those rods, accelerating their burst delay to 100ms (`skill_lightning_rod_burst_delay_ms_override`). Pre-buff with `Barrage` (consuming Frenzy Charges from `Combat Frenzy`) to blanket the boss in overlapping rods before firing `Lightning Arrow`.
- **Electrocute & Extra Damage (`Electrocuting Arrow` + `Voltaic Mark` / `Called Shots`)**: `Electrocuting Arrow` attaches an Electrocuting Rod to bosses, converting all incoming Lightning hits into Electrocution buildup and granting **Hits against Targets with Attached Rods gain 20% of Damage as Extra Lightning Damage** (new 1.0.0 buff). `Called Shots` automatically applies `Voltaic Mark` to nearby unmarked targets; triggering Electrocution consumes the Mark for extra Lightning damage and feeds `Combat Frenzy` charges.
- **Persistent Buffs (`Herald of Thunder` + `Wind Dancer` + `Combat Frenzy` + `Called Shots`)**:
  - `Herald of Thunder` triggers AoE lightning bolts on Shocked kills and applies **Lightning Exposure (-30% Lightning Res in 1.0.0)** via `Lightning Exposure`.
  - `Wind Dancer` stacks % More Evasion Rating and knocks back attackers.
  - `Combat Frenzy` + `Charge Profusion II` sustains Frenzy Charges on Electrocution, feeding `Barrage` + `Vitality II` + `Cannibalism II`.

---

## 2. Verified PoB2 Snapshot (Level 90, Pinnacle Boss)

> [!NOTE] PoB2 `0.23.1` Baseline vs `1.0.0` Mechanics Delta
> `poe2-pob calc` currently runs against mirrored PoB2 `0.23.1` (`0_5`) Lua formulas. In live **1.0.0**, expect noticeably higher DPS and utility from `Lightning Arrow` (100% base AS vs 90%), `Electrocuting Arrow` (+20% Damage as Extra Lightning vs Attached Rods), `Innervate` (triggers on Shock/Electrocute instead of kill), `Voltaic Mark` (+10% Damage Gained as Lightning buff), `Lightning Exposure` (-30% Res vs -20%), and up to **6 Charm Slots**.

| Metric | Verified Value (`poe2-pob calc`) | Target / Benchmark |
| :--- | :--- | :--- |
| **Lightning Arrow DPS (`TotalDPS`)** | **75,699.38** (2.57 APS, 100% Hit) | Smooth T15+ clear |
| **Full Combo DPS (`FullDPS`)** | **177,364.84** (LA + Rods + EA + HoT) | Pinnacle bossing |
| **Life / Unreserved** | **2,544** / 2,544 | >= 2,200+ Life + Evasion/Deflection |
| **Mana / Unreserved** | **1,023** / 1,023 (100%) | Unreserved; Mana Leech + Gain on Kill |
| **Spirit (Total / Reserved / Free)** | **221** / **200** / **21** | `SpiritUnreserved >= 0` |
| **Evasion / Deflection** | **9,395** EV / **6,952** Deflect (42% chance, 43% eff) | High Avoidance + Deflection |
| **Elemental Resistances** | **75% / 75% / 75%** (+51% / +64% / +51% overcap) | Capped + overcapped |
| **Chaos Resistance** | **75%** (+50% overcap) | Capped 75% |
| **Movement Speed** | **1.43x** (+43% base; higher with Tailwind) | Fast mapping & kiting |
| **Attributes (Gear + Base)** | 56 Str / 191 Dex / 52 Int | Pick Str/Int on Attribute travel nodes |

---

## 3. Offensive & Defensive Checklist

- [x] **100% Hit Chance** via `Eagle Eye`, `Bow Accuracy` nodes, and `Precision II`
- [x] **75% Fire / Cold / Lightning / Chaos Resistances** with +50%+ overcap on all 4
- [x] **Positive Spirit Budget** (`221` total from Campaign +100, `Solar Amulet` +15, Amulet prefix +48, `Corsair Coat` +58; `200` reserved, `21` unreserved)
- [x] **All 10 Rare Gear Slots Verified Legal** (`ilvl 82`, `P=3 / S=3`, `errors=[]` via `poe2-query mod check-item`)
- [x] **All Support Gems Verified 1.0-Compatible** (zero removed gems via `poe2-query skill supports-for` and `patch audit-build`)
- [x] **Mana Sustain**: `Siphon` (2% Mana on kill + 25% Leech), `Gain 40 Mana per enemy killed` on Bow, `Leech 6.5% Physical Attack Damage as Mana` on Ring, `Mark of Siphoning II` on `Voltaic Mark`, and `Clarity II`

---

## 4. Files in This Build

- [Deadeye Lightning Arrow .build](deadeye-lightning-arrow.build) — Official PoE2 In-Game Build Planner JSON (`BuildPlanner/*.build`, with non-duplicated progressive `level_interval` ranges; validate via `uv run --project poe2/tools poe2-pob validate-build builds/poe2/deadeye-lightning-arrow/deadeye-lightning-arrow.build --json --strict` or `powershell -ExecutionPolicy Bypass -File poe2\scripts\run-tests.ps1 -Strict -TreeReport`)
- [PoE2 Build Planner (`.build`) Guide](../../../docs/poe2-build-planner-format.md) — Schema reference, non-duplicated progressive range rules, and tester CLI docs
- [Level Progression Guide](progression.md) — Act 1–6 & Endgame leveling, gem unlocks, Spirit checkpoints, crafting & rotation
- [PoB2 XML](pob.xml) — Compiled `<PathOfBuilding2>` XML
- [Declarative Config](config.json) — Source config for `poe2-pob build-xml`
- [Share Code](share-code.txt) — Base64+zlib import string
