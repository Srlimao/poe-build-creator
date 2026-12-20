---
title: Explosive Concoction Fire Pathfinder (PoE2 1.0 — 3-Ranger Party)
tags:
  - poe2
  - ranger
  - pathfinder
  - explosive-concoction
  - fire
  - ignite
  - party
updated: 2026-12-19
---

# Explosive Concoction Fire Pathfinder — 3-Ranger Elemental Party (PoE2 1.0)

An off-meta, **zero-weapon-competition** Fire Pathfinder designed specifically as the **Fire anchor & party multiplier** alongside a **Lightning Deadeye** and a **Cold Deadeye**.

Because `Explosive Concoction` requires an **empty Main Hand** (`Unarmed`), you never compete with your two Deadeye friends for bows or quivers. In live PoE 2, Sceptres automatically snap to Main Hand when unarmed and break `Explosive Concoction`, so this build uses true **Off-Hand Bucklers/Shields** (`Rondel de Ezo` → `Rise of the Phoenix` → **`Sunsplinter`** w/ `+2 to Level of all Fire Skills`, `+3/+2/+1` Max Ele Res, `250%` Evasion, and `Parry`).

---

## Quick Import

- **In-Game Build Planner (`.build`)**: Copy [pathfinder-explosive-concoction.build](pathfinder-explosive-concoction.build) to `C:\Users\<YourName>\Documents\My Games\Path of Exile 2\BuildPlanner\` (validated with `0` errors and `0` warnings; early passive stages + 2–3 level blended transitions).
- **Path of Building 2 (4 Synchronized Loadouts)**: Import [pob.xml](pob.xml) or paste [share-code.txt](share-code.txt) — includes 4 paired `<Spec>` + `<SkillSet>` + `<ItemSet>` loadouts:
  1. `1. Act 1-2 (Lv 1-19) - Poison Leveling`
  2. `2. Act 2-3 (Lv 20-34) - Trial 1 Explosive Concoction`
  3. `3. Act 4-5 (Lv 34-56) - Mid-Game Fireflower & Deflection`
  4. `4. Endgame (Lv 56-90) - Sunsplinter & Waters of Life` *(active)*
- **Declarative Config**: [config.json](config.json) | **Leveling Guide**: [progression.md](progression.md).

---

## Verified PoB2 Metrics (Lv 90, Loadout 4 — Pinnacle Boss Baseline)

> [!NOTE] Simulation Context
> Verified with `poe2-pob calc` against [pob.xml](pob.xml) (`enemyIsBoss = Pinnacle`, `conditionEnemyIgnited = true`). Evaluates the single primary flask explosion solo — **effective party boss DPS is substantially higher** once you add up to **6 Mini Flasks** (`80%` base attack damage each at `20%` quality), `Flame Wall`, `Elemental Weakness`, `-30%` Fire Exposure, and `Harness the Elements` (+40% inc damage from your friends' Chill + Shock).

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Active Skill** | `Explosive Concoction` (Lv 25 w/ `Sunsplinter` + Amulet, 20% Q) | Empty Main Hand + `Sunsplinter` off-hand |
| **Hit DPS (Primary Flask)** | **121,495** | Single flask only (excludes up to 6 Mini Flasks) |
| **Ignite DPS** | **15,875** | 100% more Flammability Magnitude innate |
| **Combined DPS (Baseline)** | **137,370** | Solo Pinnacle baseline (before Curse/Exposure/Party) |
| **Attack Speed** | **2.45 APS** | `Rapid Attacks II` + `Running Assault` mobility |
| **Hit Chance** | **100%** | Helmet Accuracy + `Precision II` + `Honed Blade` |
| **Life** | **3,361** | + `Vitality II` (`67.2/s` regen) |
| **Evasion / Deflection / Block** | **14,311 EV** / **16,887 Deflect** / **20% Block** | **73% Deflect Chance** (40% Damage Prevented) |
| **Elemental DR** | **60% of Evasion** (`Sustainable Practices`) | Buffed from 50% in PoE2 1.0.0 |
| **Resistances** | **78% / 77% / 76% / 75% Chaos** | Boosted by `Sunsplinter` `+3/+2/+1` Max Ele Res |
| **Spirit** | **223 Total / 170 Reserved / 53 Free** | 100 Quest + 64 Amulet + 59 Body Armour (no Sceptre!) |
| **Total EHP** | **42,873** | `Relentless Pursuit` Slow immunity + `+43%` Move Speed |
| **Attributes** | **104 Str / 208 Dex / 119 Int** | Covers all Lv 80 Evasion gear & Lv 20 gems |

---

## 3-Ranger Elemental Party Synergy

| Tool | What It Does for the Trio |
| :--- | :--- |
| **`Flame Wall` (T1)** | Any projectile fired through it by you **or your two Deadeyes** gains added Fire damage and Ignites targets — pre-priming enemies so `Explosive Concoction` spawns Mini Flasks immediately. |
| **`Elemental Weakness` (T7)** | You own the party's **1 Curse limit**, lowering Fire, Cold, and Lightning resistances simultaneously so nobody overwrites each other's single-element curses. |
| **`Fire Exposure` Support** | Applies **-30% Fire Exposure** (PoE2 1.0.0 value) whenever `Explosive Concoction` Ignites, stacking alongside `Firestarter` anoint (`-5%` Fire Res on Ignited enemies). |
| **`Silverthorne` *(alt Lv 26 Buckler)*** | If you want extra party crit early, Parrying with `Silverthorne` applies **10 Critical Weakness** for all three Rangers. |
| **`Alchemist's Boon` (Tier 4 in 1.0.0)** | Shares your Life and Mana Flask recovery with both Ranger allies in your Presence while generating `+0.77` Flask Charges/sec at 20/20. |
| **`Harness the Elements`** | Grants you `+20%` increased Damage per Elemental Ailment on the enemy (`+60%` when Ignite + Chill + Shock are all up). |

---

## Mana Flask Charge Sustain Math (Endgame — No Sceptre Idol)

`Explosive Concoction` consumes **5 Mana Flask charges** per throw (`3.8` after `24%` reduced Flask Charges used on belt, or **`~3.42` effective charges/throw** after `Combat Alchemy`'s 10% free-throw chance):

- `Alchemist's Boon` (Lv 20, 20% Quality in 1.0.0): **+0.77 charges/sec**
- `Wide Belt` (`Flasks gain 0.60 charges per Second`): **+0.60 charges/sec**
- `Ultimate Mana Flask` (`Gains 0.25 Charges per Second`): **+0.25 charges/sec**
- `Arcane Alchemy` + `Waters of Life` notables: **+0.50 charges/sec**
- **Base passive rate**: **`2.12` charges/sec** × `(1 + 1.58 increased Flask Charges gained)` = **`~5.47` charges/sec** passively on single-target (plus kill charges while mapping, and a `75`-charge tank on `Ultimate Mana Flask` for long uninterrupted boss burst windows; or keep `Keelhaul` for infinite stationary spam).

---

## Gem Links (Loadout 4 — Endgame)

### 1. Main Skill — `Explosive Concoction` (Granted by `Brew Concoction`)
- `Explosive Concoction` (20% Quality for +2 Mini Flasks, up to 6 total)
- `Elemental Armament II` · `Fire Attunement` · `Rapid Attacks II` · `Fire Exposure` · `Deliberation`
  - *Pinnacle Boss Swap*: `Deliberation` → `Concentrated Area` (30% more Area Damage).
  - *Dense Clear Swap*: `Deliberation` or `Fire Exposure` → `Wildfire` (Ignite spread every 0.5s in 1.0.0).

### 2. Party Projectile Buff — `Flame Wall`
- `Flame Wall` + `Fortress II` (no AoE penalty in 1.0.0!) + `Prolonged Duration II` + `Efficiency II` + `Rapid Casting II`

### 3. Party Curse — `Elemental Weakness`
- `Elemental Weakness` + `Heightened Curse` + `Focused Curse` + `Cursed Ground` + `Magnified Area II`

### 4. Persistent Spirit Buff — `Alchemist's Boon`
- `Alchemist's Boon` + `Vitality II` + `Herbalism II` + `Cannibalism II` + `Precision II` + `Clarity II`

---

## Ascendancy Order & Passive Stages (Pathfinder — `Ranger3`)

Opened **4–6 levels early** so campaign quest passive points never outrun highlights:
- **Ascendancy:** Trial 1 (`[19, 100]`) `Mana Flask Charges` → **`Brew Concoction`** (`Explosive Concoction`) · Trial 2 (`[34, 100]`) `Skill Speed` → **`Relentless Pursuit`** · Trial 3 (`[54, 100]`) `Skill Speed` → **`Running Assault`** · Trial 4 (`[70, 100]`) `Evasion` → **`Sustainable Practices`**.
- **Stage 1 (`[1, 100]`, 20 pts):** `Honed Instincts`, `Blur`, `Combat Alchemy`, `Cautious Concoctions`, `Arcane Alchemy`, `Vile Wounds`.
- **Stage 2 (`[16, 100]`, 43 cum pts):** `Harness the Elements`, `Clean Shot`, `Careful Aim`, `Sweeping Flame`, `Catlike Agility`, `Imbibed Power`.
- **Stage 3 (`[34, 100]`, 79 cum pts):** `Crystal Elixir`, `Emboldened Avatar`, `Escape Velocity`, `Agile Succession`, `Precision Salvo`, `Catapult`, `Weary Traveller`, `Hale Traveller`.
- **Stage 4 (`[56, 100]`, 111 cum pts):** `The Wild Cat`, `Enhanced Reflexes`, `Staunch Deflection`, `Beastial Skin`, `Honed Blade`, `Waters of Life`.
- **Attribute Highway Split:** `14` Intelligence (`119 Int`), `4` Strength (`104 Str`), rest Dexterity (`208 Dex`).
- **Amulet Anoint:** **`Firestarter`** (`Diluted Liquid Greed` + `Concentrated Liquid Isolation` + `Diluted Liquid Guilt`).

---

## Gear, Runes & Cheap Leveling Uniques

| Slot | Endgame Setup | Leveling / Progression Uniques (Blended 2–3 Levels) |
| :--- | :--- | :--- |
| **Weapon 1 (Main Hand)** | **EMPTY (UNARMED)** | `Widowhail` (`[1, 23]`) → **EMPTY** (`[20, 100]`) |
| **Weapon 2 (Off-Hand)** | **`Sunsplinter`** (`+2 Fire`, `+3/+2/+1` Max Res, `250%` EV, `Perfect Iron Rune`) | `Blackgleam` (`[8, 23]`) → `Rondel de Ezo` (`[20, 38]`, alt `Saffell's Frame` / `Silverthorne`) → `Rise of the Phoenix` (`[35, 61]`) → `Sunsplinter` (`[58, 100]`) |
| **Helmet** | `Freebooter Cap` (Life, % EV, Accuracy, Deflection, Fire/Chaos Res) + 2× `Perfect Body Rune` | `Innsmouth` (`[1, 23]`, alt `Goldrim`) → `Radiant Grief` (`[20, 66]`) → Rare (`[63, 100]`) |
| **Body Armour** | `Corsair Coat` (Life, % EV, +Spirit, 25% EV as Deflection, Cold/Chaos Res) + `Perfect Body Rune` + `Legacy of Briskwrap` | `Enfolding Dawn` (`[1, 23]`) → `Briskwrap` (`[20, 71]`, alt `Cloak of Flame`) → Rare (`[68, 100]`) |
| **Gloves** | `Polished Bracers` (T1 Flat Fire, Life, 14–16% AS, % EV, Res) + `Perfect Body Rune` + `Perfect Iron Rune` | `Plaguefinger` (`[4, 23]`) → `Lochtonial Caress` (`[20, 51]`) → Rare (`[48, 100]`) |
| **Boots** | `Drakeskin Boots` (35% MS, Life, % EV, Res) + `Perfect Body Rune` + `Perfect Iron Rune` | `Luminous Pace` (`[1, 12]`) → `Wanderlust` (`[10, 34]`) → `Birth of Fury` (`[32, 39]`) → Rare (`[36, 100]`) |
| **Amulet** | `Solar Amulet` (**+3 Projectile Skills**, +Spirit, Life, % Life, All Res, Int) — Anoint `Firestarter` | `Stone of Lazhwar` (`[1, 23]`) → Rare (`[20, 53]`) → `Fireflower` (`[51, 76]`) → Rare (`[73, 100]`) |
| **Ring 1** | `Ruby Ring` (T1 Flat Fire, Life, % Fire, Str, Res) | `Blackheart` (`[1, 23]`) → `Glowswarm` (`[20, 66]`) → Rare (`[63, 100]`) |
| **Ring 2** | `Sapphire Ring` (T1 Flat Fire, Life, % Fire, Dex, Res) | `Blackheart` (`[1, 23]`) → `Cracklecreep` (`[20, 43]`) → `The Taming` (`[41, 71]`) → Rare (`[68, 100]`) |
| **Belt** | `Wide Belt` (3 Charm slots, `0.60 charges/s`, `24%` reduced used, `38%` gained, Life, Str) | `Keelhaul` (`[1, 76]`, alt Lv 14: `Birthright Buckle`) → Rare (`[73, 100]`) |
| **Flasks / Charms** | `Ultimate Life Flask` + `Ultimate Mana Flask` (`71–80%` Low Life/Mana + `0.25/s`) · Freeze/Bleed/Shock Charms | `Greater` → `Colossal` → `Ultimate` Flasks |
