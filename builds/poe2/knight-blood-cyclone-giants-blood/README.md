---
title: Knight Blood Cyclone — Mapping Lazhwar Block (PoE2 1.0.0)
tags:
  - poe2
  - duelist
  - knight
  - bleed
  - cyclone
  - stone-of-lazhwar
  - righteous-bastion
  - block
  - squire
  - vaal-standard
  - hiltless
updated: 2026-12-19
---

# Knight Blood Cyclone — Mapping Lazhwar Block (Lv 72–100)

**Class / Ascendancy**: Duelist → Knight (`Duelist2`)  
**Prerequisite Campaign Build**: [Knight Blood Cyclone — Campaign (Lv 1–66)](../knight-blood-cyclone/README.md)  
**Weapons & Core Uniques**: **Weapon Set 1**: Single Two-Hand Sword (`Regalia Longsword` / `Montante` L56 / `Flamberge` L71 / `Greatsword` L73) — **no `Giant's Blood` and no Shield** | **Weapon Set 2**: **`Hiltless`** (`Blade Plunge` opener) | **Amulet**: **`Stone of Lazhwar`** *(1.0.0 rework)* | **Body Armour**: **`Couture of Crimson`** *(Overflow Leech)* | **Gloves**: **`Atziri's Acuity`** *(`Vaal Pact` + `0`-Spirit `Herald of the Royal Queen`)* | **Summon Squire**: `Sadist's Mercy` or hand-me-down 2H Sword *(never a Shield or dual shortswords)*  
**Playstyle**: Post-campaign mapping & pinnacle build synced to live **Level 72 `WillSwords`**. Because **`Cyclone` has `SkillType.RequiresBothHands`**, pairing a 2H Sword with a Tower Shield via `Giant's Blood` **disables `Cyclone` in-game**. Instead, stay on a **single 2H Sword** (full attack speed, full STR Life, normal attribute reqs) and cap Block (`50–52%`) via **`Stone of Lazhwar`** (`+5%` Block per `10%` max Mana; loses `10%` max Mana on Block, sustained by **`Greater Mind Rune`** `7%` Phys Mana Leech + `Clarity II`). Pair **`Couture of Crimson`** + **`Atziri's Acuity`** for **`Vaal Pact` Overflow Leech** (`~2×` effective HP, and `0`-Spirit **`Herald of the Royal Queen`** corpse explosions; avoid `Cannibalism II` / `Vitality II` / `Romira's Requital` since `Vaal Pact` blocks non-leech Life recovery). Stage-unified endgame tree (`[72, 100]`) adds **`Inspiring Leader`**, **`Thrill of the Fight`**, **`Vigilance`** (`+2%` max Block), **`Rivers of Blood`**, and 3rd/4th Knight Ascendancies **`Righteous Bastion`** (`25%` of Damage Blocked gained as Guard for 4s) + **`Lead the Crusade`** (`3` Glory/2s for permanent `Vaal Standard`/`War Banner` uptime). Main `Cyclone` runs **`Burgeon II` + `Pure Brutality` + `Momentum` + `Close Combat II`** *(+ **`Open Wound II`** on 5L)*; **`Herald of the Royal Queen` + `Herald of Blood`** stack for `35%` Blood-Loss double-pops chained by `Atziri's Acuity` and run AoE/utility/aura supports (**`Magnified Area II`**, **`Mana Leech`**, **`Clarity II`**, **`Precision II`**, **`Pin`**, **`Maim`**) since their Blood-Loss blasts are unscalable; **`War Banner`** runs **`Refraction II`**; **`Rending Dash`** carries **`Culling Strike II`** (boss `<5%` / rare `<10%` execute); Squire runs a shared 4L bar (`Haemorrhage` + `Impale` + `Intimidate` + `Loyalty`, solo-only `Bloodhound's Mark`) and Aura-Bot uniques (**`Blood Price`** / **`Leer Cast`**, **`Perfidy`**, or **`The Coming Calamity`** with a Lightning Arrow friend).

> [!NOTE] Folder & Filename Kept for Compatibility
> This folder and `.build` filename (`knight-blood-cyclone-giants-blood.build`) were kept unchanged so existing links and PoE2 `BuildPlanner` copies overwrite cleanly without leaving duplicate builds.

## Files in This Build

- [`knight-blood-cyclone-giants-blood.build`](knight-blood-cyclone-giants-blood.build) — Official PoE2 In-Game Build Planner Version 1 JSON (`129` passive entries in a single unified `[72, 100]` endgame stage, `10` verified PoE2 1.0–obtainable skill setups, and `11` gear/flask entries with **`Stone of Lazhwar`**, **`Couture of Crimson`**, and **`Atziri's Acuity`** — no `Offhand1` Shield).
- [`pob.xml`](pob.xml) & [`share-code.txt`](share-code.txt) — Multi-stage Path of Building 2 / Solved Exile export generated via `uv run --project poe2/tools poe2-pob build-to-pob`.
- [`progression.md`](progression.md) — Why `Giant's Blood` + Shield fails on `Cyclone`, low-gold Level 66–69 transition checklist, `Stone of Lazhwar` Mana-on-Block sustain, Spirit budget (`135+` without a Spirit amulet), passive tree upgrades, and Summon Squire BIS gear.

## How to Use In-Game

Copy [`knight-blood-cyclone-giants-blood.build`](knight-blood-cyclone-giants-blood.build) to your PoE2 `BuildPlanner` folder (when you hit Level 66+ after campaign):

- **Windows**: `C:\Users\<YourName>\Documents\My Games\Path of Exile 2\BuildPlanner\`
- **SteamOS / Linux**: `/home/deck/.local/share/Steam/steamapps/compatdata/2315204395/pfx/drive_c/users/steamuser/Documents/My Games/Path of Exile 2/BuildPlanner/`
