---
title: Knight Blood-Stance Cyclone & Squire — Campaign Leveling (PoE2 1.0.0)
tags:
  - poe2
  - duelist
  - knight
  - bleed
  - cyclone
  - squire
  - vaal-standard
  - hiltless
  - campaign
updated: 2026-12-16
---

# Knight Blood-Stance Cyclone & Squire — Campaign (Lv 1–66)

**Class / Ascendancy**: Duelist → Knight (`Duelist2`)  
**Scope**: Acts 1–6 Campaign Leveling (`Lv 1–66`, `84` main + `6` Ascendancy = `90` total points).  
**Post-Campaign Pivot**: At **Level 66+**, switch to [**Knight Blood Cyclone — Mapping Lazhwar Block (`Lv 66–100`)**](../knight-blood-cyclone-giants-blood/README.md) (single 2H Sword + **`Stone of Lazhwar`** + **`Righteous Bastion`** — **no `Giant's Blood` or Shield**, since `Cyclone` has `RequiresBothHands`).
**Weapons**: **Weapon Set 1**: High-Phys Rare Two-Hand Sword (`Cyclone` / `Worldcutter` / `Rending Dash`) | **Weapon Set 2**: **`Hiltless`** (`Blade Plunge` zero-Buckler Blood Ground opener) | **Summon Squire**: Hand-me-down 2H Sword or `Sadist's Mercy`  
**Playstyle**: Level smoothly through Acts 2–3 on **Perforate**, then drop your Buckler and Parry forever once **`Hiltless`** (Weapon Set 2 `Blade Plunge`), **`Blood Reave`** (`Rending Dash`), and **`Bannerlord` (`Vaal Standard`)** come online. Tap Set 2 `Blade Plunge` to drop instant Blood Ground without Parrying, spin across it with Set 1 **Blood-Enhanced `Cyclone`**, drop **`War Banner`** for instant **`Honourbound`** (`Wave of Justice`) + `Vaal Standard` Blood Ground, and gear your **Squire** as an unkillable aura/Impale/Recoup tank.

## Files in This Build

- [`knight-blood-cyclone.build`](knight-blood-cyclone.build) — Official PoE2 In-Game Build Planner Version 1 JSON (`90` passive entries across 3 campaign stages `[1, 100]`, `[23, 100]`, `[41, 100]`, `11` total skill entries retiring `Bloodied Blade` & `Perforate` at Lv 40, and `19` campaign gear/belt/flask entries including `Weapon2` `Hiltless`).
- [`pob.xml`](pob.xml) & [`share-code.txt`](share-code.txt) — Multi-stage Path of Building 2 / Solved Exile export generated via `uv run --project poe2/tools poe2-pob build-to-pob` (`Stage 1 (Lv 1-22)` through `Stage 3 (Lv 41-100)`).
- [`progression.md`](progression.md) — Zero-Buckler combat loop, `Bannerlord (Vaal Standard)` + `War Banner` Glory/Valour engine, **Summon Squire Gear Guide**, Spirit budget, and Level 66 transition checklist into [Lazhwar Block Mapping](../knight-blood-cyclone-giants-blood/README.md).

## How to Use In-Game

Copy [`knight-blood-cyclone.build`](knight-blood-cyclone.build) to your PoE2 `BuildPlanner` folder:

- **Windows**: `C:\Users\<YourName>\Documents\My Games\Path of Exile 2\BuildPlanner\`
- **SteamOS / Linux**: `/home/deck/.local/share/Steam/steamapps/compatdata/2315204395/pfx/drive_c/users/steamuser/Documents/My Games/Path of Exile 2/BuildPlanner/`

PoE2's file watcher will detect the build automatically and highlight your passive tree pathing, gems, supports, and gear stat priorities by character level.
