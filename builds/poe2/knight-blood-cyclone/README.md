---
title: Knight Blood-Stance Cyclone & Squire (PoE2 1.0.0)
tags:
  - poe2
  - duelist
  - knight
  - bleed
  - cyclone
  - squire
  - vaal-standard
  - hiltless
updated: 2026-12-15
---

# Knight Blood-Stance Cyclone & Squire (PoE2 1.0.0)

**Class / Ascendancy**: Duelist → Knight (`Duelist2`)  
**Weapons**: **Weapon Set 1**: High-Phys Rare Two-Hand Sword (`Cyclone` / `Worldcutter` / `Rending Dash`) | **Weapon Set 2**: **`Hiltless`** (`Blade Plunge` zero-Buckler Blood Ground opener) | **Summon Squire**: Hand-me-down 2H Sword or `Sadist's Mercy`  
**Playstyle**: Level smoothly through Acts 2–3 on **Perforate**, then drop your Buckler and Parry forever once **`Hiltless`** (Weapon Set 2 `Blade Plunge`), **`Blood Reave`** (`Rending Dash`), and **`Bannerlord` (`Vaal Standard`)** come online. Tap Set 2 `Blade Plunge` to drop instant Blood Ground without Parrying, spin across it with Set 1 **Blood-Enhanced `Cyclone`**, drop **`War Banner`** for instant **`Honourbound`** (`Wave of Justice`) + `Vaal Standard` Blood Ground, and gear your **Squire** as an unkillable aura/Impale/Recoup tank.

## Files in This Build

- [`knight-blood-cyclone.build`](knight-blood-cyclone.build) — Official PoE2 In-Game Build Planner Version 1 JSON (`127` unique passive entries across progressive intervals `[1, 100]`, `[23, 100]`, `[41, 100]`, `[66, 100]`, `12` verified skill setups, and `29` gear/belt/flask/charm entries including `Weapon2` `Hiltless`).
- [`pob.xml`](pob.xml) & [`share-code.txt`](share-code.txt) — Multi-stage Path of Building 2 / Solved Exile export generated via `uv run --project poe2/tools poe2-pob build-to-pob`, containing 4 level-split `<Spec>`, `<SkillSet>`, and `<ItemSet>` variants (`Stage 1 (Lv 1-22)` through `Stage 4 (Lv 66-100)`), synthesized stage gear, and concise non-repetitive `<Notes>`.
- [`progression.md`](progression.md) — Updated zero-Buckler combat loop, `Bannerlord (Vaal Standard)` + `War Banner` Glory/Valour engine, full **Summon Squire Gear Guide**, Spirit budget, and endgame `Beetlebite` pivot notes.

## How to Use In-Game

Copy [`knight-blood-cyclone.build`](knight-blood-cyclone.build) to your PoE2 `BuildPlanner` folder:

- **Windows**: `C:\Users\<YourName>\Documents\My Games\Path of Exile 2\BuildPlanner\`
- **SteamOS / Linux**: `/home/deck/.local/share/Steam/steamapps/compatdata/2315204395/pfx/drive_c/users/steamuser/Documents/My Games/Path of Exile 2/BuildPlanner/`

PoE2's file watcher will detect the build automatically and highlight your passive tree pathing, gems, supports, and gear stat priorities by character level.
