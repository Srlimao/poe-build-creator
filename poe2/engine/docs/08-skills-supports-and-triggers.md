---
title: 08 - PoE2 Skills, Supports, Spirit, and Triggers
tags:
  - poe2
  - pob
  - skills
  - supports
  - spirit
  - triggers
updated: 2026-11-26
---

# 08 — Skills, Supports, Spirit, and Triggers

## 1. Active Skills & `statSets` (`Modules/CalcActiveSkill.lua:80-171`)

- PoE2 skills support multiple **Stat Sets** (`grantedEffect.statSets`), allowing a single gem (e.g. primary swing vs slam aftershock, or crossbow bolt vs reload) to expose distinct `baseFlags`, `constantStats`, and `levels` (`CalcActiveSkill.lua:80, 124, 167-171`).
- **`calcs.createActiveSkill` (`CalcActiveSkill.lua:144`)** merges active skill stat sets with eligible support gems and item/rune modifiers.

## 2. Support Compatibility (`Modules/CalcTools.lua:81-133`)

`calcLib.canGrantedEffectSupportActiveSkill` enforces:
1. Active skill is not marked `cannotBeSupported`; `supportGemsOnly` supports require `gemData`.
2. `excludeSkillTypes` evaluates to `false`.
3. `requireSkillTypes` evaluates to `true` using PoB2's **postfix (RPN) boolean stack** (`OR`, `AND`, `NOT`) at `CalcTools.lua:81-105`. This is the exact logic mirrored in `poe2-query skill supports-for`.
4. Note PoE2 support gem tiers (`I`, `II`, `III`, `Lineage`) and weapon-type restrictions (`weaponTypes`).

## 3. Spirit Reservation (`CalcPerform.lua:3320`, `CalcDefence.lua:74, 177`)

- Persistent Buffs, Auras, Heralds, Companion/Minion skills, and Meta/Trigger gems reserve **Spirit** (`spiritReservationFlat` / `spiritReservationPercent`) instead of Mana.
- `output.Spirit`, `output.SpiritReserved`, and `output.SpiritUnreserved` track total and available Spirit (`CalcPerform.lua:1402`, `CalcDefence.lua:177`).
- Campaign Quest Rewards (e.g. Act 1 King In The Mists `+30 to Spirit`) and Sceptres / Body Armour / Amulets provide base Spirit.

## 4. Meta Skills & Server-Tick Quantization (`Modules/CalcTriggers.lua:113, 161, 253, 571`)

- Cooldowns and trigger intervals round **up** to `ServerTickTime = 0.033s` (`ServerTickRate = 30.303 Hz`, `Data.lua:240-241`).
- Triggered spells and Meta skills (e.g. Cast on Freeze/Shock/Crit/Minion Death) resolve cooldown & energy generation in `CalcTriggers.lua`.

> [!WARNING] Patch 1.0.0 Delta
> - **Energy Generation**: `% of enemy Ailment Threshold` Energy generation is capped at **100%** (max base Energy = target `Monster Power`); `Cast on Critical` hidden energy multiplier removed.
> - **Zero-Cost Triggered Skills**: Inherently triggered skills/supports with `0 Mana Cost` now have **no Cost** (preventing added Life/Mana/Rage costs from applying).
> - **Totems, Banners & Ancestral Boost**: Totems now spend player skill costs and share player cooldowns/charges/infusions; Banners are limited to **1 per type** at **100 Glory**; Ancestrally boosted strikes create **2 Ancestors** dealing **50% Less Damage**.
> - **Support Compatibility**: Supports no longer assume attacks hit enemies (affecting `Hollow Form` and Trap throwing skills); triggered supports adapt to Spell or Attack damage matching the supported skill. See [1.0.0 Mechanics Delta](../../patch-notes/1.0.0-mechanics-delta.md).
