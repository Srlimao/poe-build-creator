---
title: Knight Blood-Stance Cyclone & Squire — Leveling Progression
tags:
  - poe2
  - duelist
  - knight
  - bleed
  - cyclone
  - squire
  - vaal-standard
  - hiltless
  - leveling
updated: 2026-12-15
---

# Knight Blood-Stance Cyclone & Squire (1.0.0) — Leveling Progression

This guide mirrors the 4 progressive `level_interval` stages (`[1, 100]`, `[23, 100]`, `[41, 100]`, `[66, 100]`, `127` unique non-duplicated passive nodes: `119` main + `8` Ascendancy) in [`knight-blood-cyclone.build`](knight-blood-cyclone.build).

---

## Core Combat Loop (Zero-Buckler, Weapon Set 2 `Hiltless` Setup)

1. **Instant Blood Ground Opener (No Buckler / No Parry Needed)**:
   - Bind **`Blade Plunge`** to **Weapon Set 2 (`Hiltless`)** and **`Cyclone` / `Worldcutter` / `Rending Dash`** to **Weapon Set 1 (your high-DPS rare 2H Sword)**.
   - Tap **`Blade Plunge`** once: PoE2 automatically swaps to `Hiltless`, consumes `Blood-Soaked`, and drops **Blood Ground** (`536.9` base Phys DoT/s scaled by `Coagulation`).
   - Immediately press **`Cyclone`**: PoE2 swaps right back to your full-DPS Weapon Set 1 sword, and spinning across `Blade Plunge`'s Blood Ground activates **`Blood-Enhanced Cyclone`** (`218%` damage + `100%` Bleed waves) without taking `Hiltless`'s `8%` self-damage per Cyclone hit!
2. **Continuous Mapping Momentum (`Blood Reave`)**:
   - Dash through low-life packs with **`Rending Dash`** linked with **`Blood Reave`** + **`Sharpened Blades`**—it culls enemies, pops Blood Loss, grants `+30%` extra Phys, and keeps you **`Blood-Soaked`** on Weapon Set 1 across packs so you rarely even need Set 2 while clearing.
3. **Bossing & `War Banner` (`Vaal Standard`)**:
   - Drop **`War Banner`** (`100` Glory): grants `25%` more Attack Damage, `+25%` Attack Speed, `+50%` Accuracy, triggers `Symbol of Defiance` (`8%` Life & Mana recovery), spawns **`Vaal Standard` Blood Ground** (`590.6` base Phys DoT/s + `30%` of damage taken Recouped as Life), and immediately fills **40 Valour (`Honourbound`)** so every Strike/`Cyclone` fires **Waves of Justice**.
   - If `War Banner` expires mid-boss before Glory refills, one quick tap of Set 2 **`Blade Plunge`** refreshes Blood Ground immediately.
   - Follow up with **`Worldcutter`** (`Brutality II` + `Heavy Swing` + `Vampirism` + `Heft` + `Magnified Area II`) on Weapon Set 1 for massive pure-Phys burst.

---

## Ascendancy Order (`Duelist2` — Knight)

| Order | Ascendancy Node | Effect & Role |
| :---: | :--- | :--- |
| **1st** *(Done)* | **Esteemed Mentor** | Grants **Summon Squire** (0 Spirit; takes `80%` less damage; `+20%` more damage per unique skill used in the last 8s; `+120` all Attributes at L20). |
| **2nd** | **Bannerlord** *(Select **Vaal Standard**)* | Placed Banners (**War Banner** & **Liberator's Chariot**) periodically spawn **Blood Ground** (`590.6` base Phys DoT/s, scaled by `Coagulation`, `30%` Recoup as Life) that automatically refreshes Blood-Enhanced `Cyclone`. |
| **3rd** | **Honourbound** | Generates **Valour** (`4` per `10` Glory consumed + `4/2s` near Rares/Uniques) for up to `40%` more Armour & Evasion and triggers **Wave of Justice** on Strikes/`Cyclone`. |
| **4th** | **Glorious Entrance** *(Alt: **Oathsworn**)* | Grants **Liberator's Chariot** (counts as a placed Banner, doubles `Vaal Standard` Blood Ground spawn speed, and spends 100 Glory to trigger `Honourbound`). Swap to **Oathsworn** if you prefer 20s non-damaging Shrine buffs on every `War Banner` drop. |

> [!WARNING] Valour vs. Rage Conflict
> Once you allocate **Honourbound**, gaining Valour removes Rage (and Rage is blocked while you have Valour). **Do not run Rage buffs** such as `Sanguine Revelry` or `Blood Rage` after taking `Honourbound`.

---

## Summon Squire Skills Setup (Skills Panel)

Your Squire casts socketed **Melee Attacks, Warcries, and Marks**. Supports restricted to *"Skills you use yourself"* (`Haemocrystals`, `Second Wind`) do not work on Companions:

- **Support on `Summon Squire`**: Socket **`Loyalty`** (`10%` of hit damage redirected to Squire) early, and upgrade to the Lineage support **`Romira's Requital`** in endgame (**Recoups `200%` of redirected damage as Life** = `20%` total hit Recoup!).
- **Squire Socketed Skills**:
  1. **`Intimidate`** *(Magnified Area I/II + Cooldown Recovery I/II)* — Intimidates nearby enemies for 8s (`10%` increased damage taken) and adds a unique skill stack for Squire's `+20%` more damage passive.
  2. **`Bloodhound's Mark`** *(Cooldown Recovery I/II + Prolonged Duration I/II + Magnified Area II)* — Turns your Bleed/Blood Loss into Heavy Stun buildup and triggers Blood Explosions on stun/kill.
  3. **`Haemorrhage`** *(Brutality I/II + Rapid Attacks I/II + Maim + Close Combat I/II + Impale)* — Cannot inflict Bleed (never overwrites yours), **stacks up to 20 Impales** (extracted by your `Cyclone` & `Worldcutter` hits to boost base Phys & Bleed), applies **Maim**, and triggers gore explosions.
  4. **`Perforate`** *(Brutality I/II + Open Wound I/II + Deep Cuts I/II + Close Combat I/II + Heft)* — Hand over after Acts 2–3 for bossing backup + 4th unique skill stack.

---

## Summon Squire Gear Guide (Inventory in Skills Panel)

Your Squire can equip **any non-Talisman Melee weapon** and **Helm, Body Armour, Gloves, and Boots** (no jewellery/belt/shield).

### How Squire Defences & Scaling Work (1.0.0)
- **Built-in Tankiness**: Squire naturally takes **`80%` less damage** (`active_skill_minion_damage_taken_+%_final = -80`), has **`30%` base Elemental Resistances**, gains **`+120` to all Attributes** at gem L20 (`+25` per matching socketed gem color), and scales monster-difficulty tankiness with `%` Life.
- **Attribute & Leech Sharing**: **`Brother in Arms`** makes your Life Leech heal your Squire for the same amount, and **`Sturdy Ally`** gives your Squire **all of your Strength** (boosting his melee Phys damage and gear eligibility).
- **Resistance Cap**: Since Squire starts at `30%` Ele Res (and gets `+25%` all Ele Res inside your `War Banner` / `Liberator's Chariot` via `Inspiring Leader`), only **`+45%` Fire/Cold/Lightning Resistance** total across his rare armour caps him at `75%`!

### Slot-by-Slot Squire Gear Priorities (Early → Endgame BIS)

| Slot | Campaign / Budget Rares | Endgame BIS / Chase Uniques | Why It's Strong on Squire |
| :--- | :--- | :--- | :--- |
| **Weapon** | Hand-me-down **2H Sword** (highest Phys DPS you outgrew) | **`Sadist's Mercy`** *(1H Mace)* **OR** high-Phys **2H Sword** **OR** **`Brutus' Lead Sprinkler`** *(with high STR)* | A 2H Sword scales Squire's `Perforate` + `Haemorrhage` Impale stacks; **`Sadist's Mercy`** inflicts *Gruelling Madness*, raising enemy Power so you generate **more Glory** per hit for `War Banner`! *(Fast Spear + `Rake` is another strong bleed/utility option.)* |
| **Helmet** | Life + Ele/Chaos Res + Armour/Evasion | **`Leer Cast`** *(Aura)* **OR** **`Blood Price`** *(Bossing)* **OR** **`Corona of the Red Sun`** *(Sustain)* | **Highest-impact Squire slot!** **`Leer Cast`** gives *you* `50%` increased Damage (`25%` reduced damage penalty only hits Squire); **`Blood Price`** reserves `10%+` of boss max Life in Presence (~`11%` effective more DPS); **`Corona`** makes Squire's Leech heal *you*. |
| **Body Armour** | STR/DEX Armour with High Life + Ele/Chaos Res | **`Kaom's Heart`** *(BIS Tank)* **OR** **`Belly of the Beast`** **OR** **`Perfidy`** | **`Kaom's Heart`** (`+1000` / `+1500` flat Life) has **zero downside on Squire** (*"You have no Spirit"* doesn't affect him!) and makes him virtually immortal even while soaking `10%` of your incoming hits via `Loyalty` / `Romira's Requital`. |
| **Gloves** | Attack Speed + Accuracy + Life + Res | **`Lochtonial Caress`** **OR** Rare AS + Accuracy + Life/Chaos Res | **`Lochtonial Caress`** grants `10–15%` Skill Speed (faster `Haemorrhage` Impale stacking) and **shares Charges** with allies in Presence; rare gloves help cap Chaos Res + Accuracy. |
| **Boots** | **`25–35%` Movement Speed** + Life + Res | High-MS Rare (`30–35%` MS + Life + Chaos Res) **OR** **`Trampletoe`** | **Movement Speed is mandatory on Squire** so his AI keeps up with `Cyclone` + `Rending Dash` instead of lagging behind packs! |

---

## Spirit Budget

| Stage | Persistent Buffs | Total Spirit |
| :--- | :--- | :---: |
| **Acts 1–2** | `Herald of Blood` (30) + `Summon Squire` (0) | **30** |
| **Acts 2–6** | `Herald of Blood` (30) + `War Banner` (30) + `Summon Squire` (0) | **60** *(Campaign rewards)* |
| **Endgame (90+ Spirit)** | Add `Wind Dancer` (30) via `Solar Amulet` / Body Armour `+Spirit` | **90** |

---

## 4-Stage Level Progression

### Stage 1: Levels 1–22 (Acts 1–2 — `Perforate` & `Bloodied Blade` Opener)
- **Passive Tree (`21` pts)**: Exit via `Armour and Evasion` / `Attack Speed` → `Battle-hardened` → `Devastation` → `Bloodletting` (`20%` inc Attack Dmg vs Bleeding + `10%` faster Bleed) → `Fortifying Blood` (Life Leech + `40%` AR/EV while Leeching).
- **Skills**:
  - Clear & Early Stance: **`Bloodied Blade`** (`Rapid Attacks I` + `Brutality I` + `Open Wound`).
  - Main Bossing & Campaign Carrier: **`Perforate`** (`Brutality I` + `Open Wound`) + **`Haemorrhage`** (`Brutality I` + `Rapid Attacks I`) finisher.
  - Level 10+: Activate **`Herald of Blood`** (`Magnified Area I` + `Brutality I` + `Vitality I`).
  - Level 14+: Add **`Blade Plunge`** (`Brutality I` + `Magnified Area I` + `Prolonged Duration I`) and **`Rending Dash`** (`Rapid Attacks I` + `Execute I`).
- **Gear**: Upgrade 2H Sword every ~8–10 levels (`Vampiric Longsword` L9 → `Rippled Longsword` L16 → `Ritual Sword` L23).

### Stage 2: Levels 23–40 (Acts 2–4 — Stay on `Perforate` Until `Cyclone` + `Hiltless`/Sustain Are Ready)
- **Passive Tree (`51` main + `2` Ascendancy = `53` pts)**:
  - Main Tree: `Voracious` (`+15%` AS while Leeching) → `Staggering Wounds` (`+15%` Bleed Magnitude) → **`Crimson Assault`** (always Aggravated + `50%` more Magnitude, `1s` duration) → **`Coagulation`** (Bleed Magnitude scales Blood Ground DoT + `20%` more Ground AoE) → `Bleeding Out` (`10%` faster Bleed + Duration).
  - Ascendancy: `Companion Damage` → **`Esteemed Mentor`** (`Summon Squire`).
- **Skills & Transition Timing**:
  - Keep **`Perforate`** (`Brutality I` + `Open Wound` + `Deep Cuts I` + `Close Combat I`) as your main skill through Acts 2–3, then transition to **`Cyclone`** at **Level 36–41** (or L27+ if you grab **`Hiltless`** + Mana Leech early).
  - Activate **`War Banner`** (30 Spirit; `Glorious Carnage` + `Magnified Area I` + `Prolonged Duration I` + `Clarity I` + `Precision I`) to reach 60 Spirit alongside `Herald of Blood`.
  - Move **`Haemorrhage`** (`Brutality I` + `Rapid Attacks I` + `Maim` + `Close Combat I`) onto **Summon Squire** alongside **`Intimidate`** and (L31) **`Bloodhound's Mark`**.
- **Gear**: As soon as you get **`Hiltless`** (L27 Arced Blade), put it on **Weapon Set 2** for `Blade Plunge` and **drop your Buckler permanently**. Get `Physical Attack Damage Leeched as Mana` on `Ring2`.

### Stage 3: Levels 41–65 (Acts 4–6 & Early Maps — `Vaal Standard`, `Blood Reave`, `Inspiring Leader` & Retire `Bloodied Blade`)
- **Passive Tree (`84` main + `6` Ascendancy = `90` pts)**:
  - Main Tree: **`Perpetual Motion`** (`50%` Stun Avoidance while Channelling + `25%` Channelling Mana Cost Efficiency) → **`Presence Present`** (`+35%` Attack Dmg with Squire in Presence) → `Nourishing Ally` → **`Sanguinic Corruption`** (Blood Ground applies Blood Fever / Corrupted Blood) → **`Rivers of Blood`** (`10%` Blood Ground corpse explosions) → `Jewel Socket` (`jewel_slot1980`) → **`Symbol of Defiance`** (`banners3` → `banners14` → `banners11`: `8%` Life & Mana recovery on Banner placement) → `Jewel Socket` (`jewel_slot1984`) → **`Inspiring Leader`** (`banners10`: Banners grant `+25%` all Elemental Resistances to you & Squire). *(We skip `Champion of Theopolis` & `Slicing Stance` because Set 2 `Hiltless` + `Blood Reave` + `Vaal Standard` bypass manual Ready Stance completely.)*
  - Ascendancy: `Banner Duration` → **`Bannerlord`** (**`Vaal Standard`**) → `Armour and Evasion` → **`Honourbound`**.
- **Skills**:
  - **Retire `Bloodied Blade` & Buckler** at L41!
  - Bind **`Blade Plunge`** to **Weapon Set 2 (`Hiltless`)** and **`Cyclone`** (`Rapid Attacks II` + `Brutality II` + `Deep Cuts II` + `Life Leech II` + `Close Combat II`) to **Weapon Set 1** (`Saw Blade` / `Claymore` / `Montante` / `Dread Longsword`).
  - Hand **`Perforate`** (+ `Heft`) to **Summon Squire** and add **`Impale`** onto Squire's **`Haemorrhage`**.
  - Link **`Blood Reave`** + **`Sharpened Blades`** onto **`Rending Dash`** for permanent mapping `Blood-Soaked`.
  - Add **`Worldcutter`** (`Brutality II` + `Heavy Swing` + `Vampirism` + `Heft` + `Magnified Area II`) on Weapon Set 1.
- **Anoint**: **`Barbed Head`** (`12%` faster Bleed) or **`Strike Fast`** (`+50%` Bleed Magnitude).

### Stage 4: Levels 66–100 (Maps & Endgame)
- **Passive Tree (`119` main + `8` Ascendancy = `127` pts)**:
  - Main Tree: **`Thrill of the Fight`** (`strength71` → `attributes6` → `strength70` → `glory13` → `glory11` → `glory12` → `glory16`: up to **`+60%` Attack Damage** for 6s after placing `War Banner` / `Liberator's Chariot`!) → `Bloodthirsty` → `Brother in Arms` → `Sturdy Ally` → `Knight of Tarcus` → `Mutewind Agility` → `Brinerot Ferocity` → `Path of the Renegade`.
  - Ascendancy: `Glory Generation` → **`Glorious Entrance`** (**Liberator's Chariot**).
- **Skills & 90 Spirit**: Reach `90` total Spirit (`Solar Amulet` + Body Armour `+Spirit`) to turn on **`Wind Dancer`** (`Herbalism II` + `Warm Blooded`). Upgrade Squire's `Loyalty` to **`Romira's Requital`**.
- **Endgame Gear & Chase Uniques**:
  - **Weapon Set 1 (2H Sword)**: T1 `% Phys` + Hybrid `% Phys` + Flat Phys + Attack Speed + `+3–4 Melee Skills` on `Flamberge` (L71, refreshes Bleed on hit), `Greatsword` (L73, highest single-hit Phys), or `Balanced Longsword` (L79).
  - **Weapon Set 2 (`Hiltless`)**: Base or Verisium Runeforged `Hiltless` (L48) strictly for Set 2 `Blade Plunge` Blood Ground openers.
  - **Body Armour / Gloves**: `Death Mail` / `Thane Mail` (`+Spirit` + Life/AR/EV) or **`Couture of Crimson`**; rare Flat Phys + AS + `+Melee Skills` gloves or **`Atziri's Acuity` (Variant 3)**.
  - **Belt / Charms**: 3+ Charm slots (`Thawing`, `Staunching`, `Stone`, `Grounding`) + Instant Low-Life Flask.

> [!TIP] Optional Endgame Bossing Pivot (`Beetlebite` Boots)
> If you acquire **`Beetlebite`** boots (*Aggravate Bleeding on Enemies when they Enter your Presence*), you can **respec out of `Crimson Assault`** (`1` point) to restore the full **8-second 1.0.0 Bleed duration** while keeping every enemy permanently Aggravated. In that variant, you can also self-cast **`Haemorrhage` + `Haemocrystals`** for massive 8s Rupture boss bursts instead of leaving `Haemorrhage` solely on your Squire.
