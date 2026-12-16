---
title: 08 - Skills, Supports, and Triggers
tags:
  - poe1
  - pob
  - skills
  - supports
  - triggers
updated: 2026-11-25
---

# 08 — Skills, Supports, and Triggers

## 1. Active Skill Construction (`Modules/CalcActiveSkill.lua`)

- **`calcs.createActiveSkill` (`CalcActiveSkill.lua:83`)**: Combines the active gem/skill effect with all eligible support gems in its socket group (plus item-granted supports such as "Socketed Gems are Supported by...").
- **`calcs.mergeSkillInstanceMods` (`CalcActiveSkill.lua:53`)**: Reads `level` interpolation tables, `qualityStats` (including `MatchingSocketQualityBonus` / Ashes / Dialla's), and `statMap` entries to inject concrete PoB mods into `activeSkill.skillModList`.

## 2. Support Compatibility (`Modules/CalcTools.lua:61-161`)

`calcLib.canGrantedEffectSupportActiveSkill` checks in order:
1. Neither skill has `unsupported` / `cannotBeSupported`, and `supportGemsOnly` supports do not apply to item-granted non-gem skills unless flagged.
2. `excludeSkillTypes` must evaluate to `false`.
3. Weapon-type restrictions (`grantedEffect.weaponTypes`) must match the skill or equipped weapons (Varunastra counts as all 1H melee weapon types).
4. `requireSkillTypes` is evaluated as a **postfix (RPN) boolean stack** (`OR`, `AND`, `NOT`) against `effectiveSkillTypes` (`CalcTools.lua:61-82`). This is the exact logic mirrored in `poe-query skill supports-for`.

## 3. Triggers & Cooldown Breakpoints (`Modules/CalcTriggers.lua`)

- **`calcs.triggers` (`CalcTriggers.lua:1626`)**: Evaluates Cast On Critical Strike (CoC), Cast while Channelling (CwC), Cast when Damage Taken (CwDT), Mjölner, Cospri's Malice, Poet's Pen, Asenath's, Manaforged Arrows, etc.
- **Server-Tick Quantization**: Because PoE processes cooldowns on fixed `0.033s` (`30.303 Hz`) server ticks (`Data.lua:237-238`), effective trigger cooldown rounds **up** to the next multiple of `0.033s`.
- **CoC Trigger Rate**: Bounded by `min(sourceHitRate * critChance * hitChance, 1 / quantizedCooldown) / linkedTriggeredSpells`. Crossing Cooldown Recovery Rate thresholds (`14%` and `52%` ICDR for 0.15s base CoC) drops effective cooldown from `6` ticks (`0.198s`, `5.05/s`) -> `5` ticks (`0.165s`, `6.06/s`) -> `4` ticks (`0.132s`, `7.57/s`) -> `3` ticks (`0.099s`, `10.10/s`).
- For `SpellCastTimeAddedToCooldownIfTriggered` skills (e.g. Trigger a Socketed Spell craft), `processAddedCastTime` (`CalcTriggers.lua:45`) adds the triggered spell's cast time onto cooldown before ICDR scaling.
