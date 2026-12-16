---
title: Witch Lich Essence Drain / Contagion Starter (Medium Gear)
tags:
  - poe2
  - witch
  - lich
  - chaos-dot
  - starter
  - solved-exile
updated: 2026-12-11
---

# Witch Lich Essence Drain / Contagion Starter (Medium Gear)

A bare-bones, campaign-complete **Level 80 Witch (Lich)** Chaos DoT starter geared with **ilvl 75 medium-tier rares** (no uniques, jewels, or mirror-tier affixes).

## Core Playstyle & Rotation

- **Clear:** Cast **Contagion** (`Magnified Area II` + `Prolonged Duration I` + `Unleash`), then **Essence Drain** (`Swift Affliction II` + `Considered Casting` + `Deliberation` + `Chaos Mastery`). When a cursed enemy dies, **Contagion** spreads Chaos DoTs and **Rupture the Soul** provides 33% chance for Chaos explosions. *(Optional clear swap: swap `Deliberation` for `Chain II` on Essence Drain while mapping.)*
- **Single-Target / Bosses:** Drop **Despair** (`Cursed Ground` + `Heightened Curse` + `Decaying Hex`), summon **Dark Effigy** totems (`Overabundance I` + `Prolonged Duration I` + `Chaos Mastery`), and keep **Essence Drain** + **Contagion** active.
- **Defenses & Spirit:** **Eternal Life** + **Soulless Form** + **Eldritch Empowerment** (~4.5k ES + 1.7k Life), backed by **Withering Presence**, **Blasphemy (Temporal Chains)**, and **Convalescence** with `68` Spirit unreserved.
- **Attribute Travel Nodes:** In-game and in Solved Exile, set the `+5 to any Attribute` travel nodes to **Intelligence** (plus **Strength**/**Dexterity** only if needed for non-Int supports). Gear already supplies `128` Int without travel node choices.

---

## Verified PoB2 `0_5` Stats (`poe2-pob calc`)

> Target preset: `Boss` (`Level 80 Witch / Lich`, `Essence Drain` StatSet `2 — Damage over Time`).

| Metric | Value |
| :--- | :--- |
| **Essence Drain DoT DPS** | `9,205.33` |
| **Full DPS (ED + Contagion)** | `10,002.42` |
| **Cast Speed** | `1.66` / sec |
| **Mana Cost (ED)** | `105` |
| **Life / Energy Shield** | `1,697` Life / `4,458` ES (`6,155` combined) |
| **Mana** | `576` (`100%` unreserved) |
| **Spirit** | `198` total / `130` reserved / `68` unreserved |
| **Elemental Resistances** | `75%` Fire (`+30%`) / `75%` Cold (`+35%`) / `75%` Lightning (`+35%`) |
| **Chaos Resistance** | `69%` |
| **Max Hit Taken (Phys / Ele / Chaos)** | `6,650` / `26,601` / `13,463` |
| **Total EHP** | `14,588.87` |
| **Intelligence** | `128` (clears `Flowing Raiment` 121 Int req) |

---

## PoE2 `1.0.0` Patch Deltas (`poe2-query patch audit-build`)

Headless `poe2-pob calc` evaluates PoB2 `0.23.1` (`0_5`). When importing into Solved Exile (`1.0` / PTR) or playing on patch `1.0.0`, keep these changes in mind:

- **Essence Drain & Contagion (`Decay` Buff):** Both now inflict **Decay** (`8.3–227.4` Decay/s on ED at Lv 3–20; `1–47` Decay/s on Contagion at Lv 1–20), and ED scales harder at higher gem levels.
- **Dark Effigy:** Mana cost reduced by **70%**.
- **Withered:** Reworked to **5% increased Damage over Time Taken** per stack (up to 10 stacks).
- **Support Gems:** `Swift Affliction I/II` also grant `30% more Damaging Ailment magnitude`; `Decaying Hex` applies a non-damaging Debuff inflicting Decay over Time; `Heightened Curse` moved to Tier 5.
- **Convalescence:** Removed from the Witch page of the Spirit gemcutting menu in `1.0.0` (still usable if cut via uncut Spirit gem / cross-class, or leave the `68` Spirit unreserved).
- **Wand / Focus Crafting (`1.0.0`):** `+Level of Spell/Chaos Spell Skills` moved from Suffix to Prefix with lower caps (`+3` all / `+4` specific on Wands, `+1` on Foci), and spell/chaos damage prefixes became `% more` damage.
- **Passive Tree (`1.0.0`):** Tree `0_5` node IDs may shift slightly under the `1.0.0` passive tree layout.

---

## Importing into Solved Exile

1. **Share Code (Fastest):** Copy the contents of [share-code.txt](share-code.txt), open `https://app.solvedexile.com/poe2` (or `/poe2/ptr`), click **Import -> Paste a build -> Import to: New build**, paste into **PoB import code**, and click **Import as new build**.
2. **XML File / Local Folder:** Upload [pob.xml](pob.xml) via **Import -> ZIP or XML files**, or point **Bring in your builds folder -> Choose Builds folder** to `d:\Apps\PoeBuildCreator\builds\`.

## Build Files

- [config.json](config.json) — Declarative PoB2 build specification
- [pob.xml](pob.xml) — Compiled `<PathOfBuilding2>` XML (`StatSetIndex=2` pre-set on Essence Drain)
- [share-code.txt](share-code.txt) — Base64+zlib PoB2 / Solved Exile import code
