---
title: Knight Blood Cyclone — Mapping Lazhwar Block Progression (Lv 66–100)
tags:
  - poe2
  - duelist
  - knight
  - bleed
  - cyclone
  - stone-of-lazhwar
  - righteous-bastion
  - block
  - mapping
updated: 2026-12-18
---

# Knight Blood Cyclone — Mapping Lazhwar Block (Lv 66–100)

This guide covers the post-campaign pivot from [Knight Blood Cyclone — Campaign (Lv 1–66)](../knight-blood-cyclone/progression.md) into **Single 2H Sword + `Stone of Lazhwar` + `Righteous Bastion` Block**, mirroring the 2 progressive intervals (`[66, 100]` = `84` main + `6` asc = `90` total, and `[80, 100]` = `119` main + `8` asc = `127` total) in [`knight-blood-cyclone-giants-blood.build`](knight-blood-cyclone-giants-blood.build).

---

## Why Single 2H + `Stone of Lazhwar` (Not `Giant's Blood` + Shield)

1. **`Cyclone` Cannot Be Used With a Shield**: `Cyclone` carries `SkillType.RequiresBothHands` (only 3 skills in PoE2 1.0 have it: `Cyclone`, `Arctic Cyclone`, `Duplicity`). PoB2 `0.26.0` never enforced this flag, so the old Tower Shield plan looked valid on paper—in-game, equipping a Shield alongside a 2H Sword via `Giant's Blood` disables `Cyclone` completely.
2. **Dual-Wielding Two 2H Swords Gives `0%` Block**: PoE2 has no inherent dual-wield Block and no dual-wield Block passives, while still applying `Cyclone`'s `35% less Attack Speed while Dual Wielding` penalty and `Giant's Blood`'s half STR Life + 3× attribute requirements.
3. **`Stone of Lazhwar` Caps Block Shieldlessly (Budget: ~1 Regal)**:
   - Reworked in 1.0.0: **`+5%` chance to Block per `10%` of maximum Mana** (`50%` flat Block cap at full Mana), **`20–30%` increased Mana Cost Efficiency**, and **`Lose 10% of your maximum Mana when you Block`** (note live 1.0.0c items roll `10%`, not `5%`).
   - Triggers **`Righteous Bastion`** (`Gain Guard for 4s equal to 25% of Damage Blocked`), **`Lay Siege`** (`1%` inc Damage per `1%` Block), **`Vigilance`**, and **`Hunker Down`** — **none of them require a shield**.

### PoB2 Verification (Simulated on Live Lv 69 `WillSwords`)
*(PoB2 `0.26.0` doesn't yet parse 1.0.0 `Stone of Lazhwar` natively, so Block was modeled via custom mods; `Righteous Bastion`'s Guard buffer adds further EHP on top.)*

| Setup | Cyclone Hit DPS *(unbuffed PoB)* | Attack Speed | Life | Block | Res (F/C/L/Ch) | Phys Max Hit | Total EHP |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Old live Lv 69 *(w/ `Giant's Blood` on)* | `1,031` | `6.36` | `1,830` | `0%` | `69 / 75 / 75 / 10` | `2,427` | `5,608` |
| Refund `Giant's Blood` only *(1 pt)* | `1,031` | `6.36` | `2,063` | `0%` | `69 / 75 / 75 / 10` | `2,674` | `6,322` |
| **Single 2H + `Stone of Lazhwar` + `Lay Siege` (`100%` Mana)** | **`1,380`** *(+34%)* | `6.36` | `2,014` | **`50%`** | `75 / 75 / 75 / 10` | `2,600` | **`12,500`** |
| **Mid-combat (`70%` Mana) + `Defender's Resolve`** | **`1,333`** *(+29%)* | `6.36` | `2,014` | **`44%`** | `75 / 75 / 75 / 10` | `2,600` | **`11,160`** |
| *`Lazhwar` + `Legionstride` boots (`70%` Mana)* | `1,380` | `6.36` | `1,793` | `50%` | `59 / 61 / 66 / 10` | `2,316` | `9,178` *(worse + 0% MS)* |

---

## Low-Gold Transition Checklist (Lv 66–69)

1. **Refund `Giant's Blood` immediately** *(if allocated)*: Keeps full Strength Life (`+233` Life on Lv 69 `WillSwords`) and removes the 3× STR/DEX penalty on both `Weapon1` and `Hiltless` (`33 STR / 24 DEX` normal req).
2. **Equip `Stone of Lazhwar` (~1 Regal)** on `Amulet1`.
3. **Solve Mana-on-Block Sustain (~1 Exalted)**: Socket a **`Greater Mind Rune`** (`Leeches 7% of Physical Damage as Mana`) into your `Weapon1` 2H Sword (later move Mana Leech onto `Ring2` so `Weapon1` can run 2× `Greater Iron Rune`).
4. **Cover Lost Amulet Spirit & Resistances**:
   - **Spirit**: `Stone of Lazhwar` has no Spirit, so keep **`+35–50` Spirit on `BodyArmour1`** (`100` Campaign + `35` Body Armour = `135` Spirit) and **turn off `Overwhelming Presence`** so `Herald of Blood` (`Vitality II` + `Cannibalism II`) + `War Banner` fit comfortably (`+5` Spirit unreserved).
   - **Resistances**: Put `Greater Desert Rune` (`+18%` Fire) / `Greater Glacial Rune` (`+18%` Cold) / `Storm Rune` (`+14%` Lightning) into Body Armour/Gloves as needed, and path into **`Inspiring Leader`** (`+25%` all Ele Res inside Banners).
5. **Stage 1 Passives `[66, 100]` (`84` main + `6` asc = `90` total)**:
   - Drops the 4-point `Giant's Blood` branch (`strength71`, `attributes6`, `strength70`, `passive_keystone_giants_blood`).
   - Adds **`jewel_slot1984`** + **`banners10` (`Inspiring Leader`)**, plus **`armour14`** → **`armour35` (`Sturdy Metal`: `80%` inc Armour from Body Armour)**.
   - Keeps **`duelist105 → duelist76 → duelist52` (`Greatsword`) → `jewel_slot1995` → `shield5` (`Lay Siege`)** and **`strength24_ → marauder_brute_notable2` (`Relentless`) → `block7_` → `block15` (`Defender's Resolve`)**.
6. **3rd Ascendancy**: **`Righteous Bastion`** (`Gain Guard for 4 seconds equal to 25% of Damage Blocked`).

> [!TIP] Boots Choice
> **Do not equip `Legionstride` boots** — you lose too much Life, Armour, and Movement Speed. Keep high-Armour `30–35%` MS rare boots; only add the socket-bound **`Legacy of Legionstride`** rune (`+10%` flat Block, ~1–3 div) as a late-endgame chase upgrade.

---

## Stage 2: Levels 80–100 Endgame (`+35` main + `2` asc = `127` total)

- **Main Tree (`+35` pts → `119` main)**:
  1. **`Rivers of Blood`** (`6` pts) + **`jewel_slot1980`**.
  2. **`Tempered Defences` cluster** (`6` pts: `strength71` → `attributes6` → `armour47` → `armour46` → `armour48` → `armour49`: `+55%` inc Armour and **`+30%` of Armour also applies to Elemental Damage**).
  3. **`Thrill of the Fight`** (`5` pts: `strength70` → `glory13` → `glory11` → `glory12` → `glory16`: up to `+60%` Attack Damage for 6s after placing a Banner).
  4. **`Vigilance`** (`8` pts: `12%` inc Block, `10` Life on Block, `+2%` maximum Block Chance).
  5. **`Hunker Down`** (`9` pts: `20` Life on Block, `+2%` maximum Block Chance = **`54%` Block cap**, `80%` less Knockback on Blocked Hits).
- **Skills & 4th Ascendancy (`+2` pts → `8` asc)**:
  - **Upgrade `Cyclone` 6-Link**: Once your Weapon or Ring covers Life Leech, swap `Life Leech II` → **`Heft`** (`Cyclone` + `Rapid Attacks II` + `Brutality II` + `Deep Cuts II` + `Close Combat II` + **`Heft`**).
  - **Enable `Wind Dancer`** once Body Armour + quest Spirit comfortably cover `Herald of Blood` + `War Banner` + `Wind Dancer`.
  - Allocate `Armour and Evasion` → **`Honourbound`** so you have **both** `Righteous Bastion` (Block + Guard) **and** `Honourbound` (Valour Armour/Evasion + `Wave of Justice`). *(Or swap `Honourbound` for `Glorious Entrance` / `Liberator's Chariot` if you prefer automated Banner Blood Ground.)*

---

## Summon Squire Endgame Setup

Your Squire continues to cast **`Intimidate`**, **`Bloodhound's Mark`**, and **`Haemorrhage`** (up to 20 Impales + Maim) via **`Summon Squire`** (add **`Loyalty`** early and upgrade to **`Romira's Requital`** for `10%` hit redirect + `200%` Recoup of redirected damage):

- **Weapon**: `Sadist's Mercy` (more Glory for `War Banner`) or high-pDPS 2H Sword.
- **Helm**: `Leer Cast` (`50%` inc Damage aura) or `Blood Price` (bossing) or `Corona of the Red Sun` (sustain).
- **Body**: `Kaom's Heart` (`+1000–1500` Life, zero downside on Squire) or `Belly of the Beast`.
- **Gloves**: `Lochtonial Caress` (`10–15%` Skill Speed + Charge sharing) or AS/Accuracy/Chaos Res rare.
- **Boots**: `30–35%` Movement Speed + Life + Chaos Res rare (or `Trampletoe`).
