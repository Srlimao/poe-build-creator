---
title: 05 - DoT and Ailments
tags:
  - poe1
  - pob
  - dot
  - ailments
updated: 2026-11-25
---

# 05 — DoT and Ailments

## 1. Base Ailment Source Damage (`CalcOffence.lua:143-154`)

Ailments (Ignite, Bleed, Poison) **do NOT scale with Hit Damage modifiers** (`Spell`, `MeleeHit`, `Area` hit-only mods). Instead, `calcAilmentSourceDamage` runs `calcDamage` with ailment/DoT-eligible `dotCfg` flags and multiplies by `conversionTable[damageType].mult` (the remaining un-converted fraction, unless mods allow other damage types to inflict that ailment).

## 2. Damaging Ailments (`Data.lua:261-267`, `CalcOffence.lua:4520-4700+`)

| Ailment | Base DPS % of Source Hit | Base Duration | Default Stack Limit | Key Multipliers |
| :--- | :--- | :--- | :--- | :--- |
| **Ignite** | `90%` (`IgnitePercentBase = 0.9`) | `4s` | `1` (unless `IgniteCanStack`) | Fire DoT Multi, Faster Ignites (`rateMod`), Enemy Fire Res / Exposure |
| **Bleed** | `70%` (`BleedPercentBase = 70%`) | `5s` | `1` (8 with Crimson Dance) | Phys DoT Multi, Moving target (`+200%` more), Aggravated |
| **Poison** | `30%` (`PoisonPercentBase = 0.30`) | `2s` | Unlimited (scales with APS * Duration) | Chaos DoT Multi, Faster Poisons, Wither (`EnemyChaosDamageTaken`) |

- **Perfect Agony (`CalcOffence.lua:4235-4242`)**: Sets `DotMultiplier` `OVERRIDE` for ailments inflicted by Critical Strikes equal to your Critical Strike Multiplier (`+ enemyDB SelfCritMultiplier`).
- **Hard Game Cap (`Data.lua:261`, `CalcOffence.lua:4644`)**: Every DoT DPS is capped at `DotDpsCap = 35,791,394` (`(2^31 - 1) / 60`).
- **Crit vs Non-Crit Weighted Average (`CalcOffence.lua:4620-4625`)**: For single/limited-stack ailments (Ignite/Bleed), over-hitting increases the probability that the active strongest stack came from a Crit (`1 - (1 - CritChance)^StackPotential`) and shifts the expected damage roll higher (`BleedRollAverage`).

## 3. Non-Damaging Ailments

Chill, Freeze, Shock, Scorch, Brittle, and Sap scale with `AilmentEffect` and the ratio of hit damage to enemy `monsterAilmentThresholdTable[enemyLevel]` (`Data/Misc.lua`), using PoE's `0.4` exponent scaling curve (`0.5 * (dmg / threshold)^0.4 * (1 + ailmentEffect)`), subject to minimum thresholds (e.g. 5% for Shock/Chill/Scorch/Brittle/Sap) and per-ailment caps.
