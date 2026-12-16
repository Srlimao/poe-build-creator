---
title: 05 - PoE2 DoT and Ailments
tags:
  - poe2
  - pob
  - dot
  - ailments
updated: 2026-11-26
---

# 05 — DoT and Ailments

## 1. Base Ailment Source Damage (`CalcOffence.lua:4271, 5040, 5332`)

In PoE2, damaging ailments derive their base magnitude from the pre-mitigation **hit damage** (`calcMinMaxUnmitigatedAilmentSourceDamage` at `CalcOffence.lua:5040`, using stored pre-resist/pre-armour/pre-penetration hit values from `CalcOffence.lua:4271-4275`).

## 2. Damaging Ailments (`Data.lua:269-275`, `CalcOffence.lua:5332-5430`)

Constants are driven directly by `data.gameConstants`:
- **Bleed**: `BleedPercentBase = data.gameConstants["BleedingHitDamagePercentPerMinute"] / 60 / 100`, `BleedDurationBase = data.gameConstants["BaseBleedingDuration"]`.
- **Poison**: `PoisonPercentBase = data.gameConstants["PoisonHitDamagePercentPerMinute"] / 60 / 100`, `PoisonDurationBase = data.gameConstants["BasePoisonDuration"]`.
- **Ignite**: `IgnitePercentBase = data.gameConstants["IgniteHitDamagePercentPerMinute"] / 60 / 100`, `IgniteDurationBase = data.gameConstants["BaseIgniteDuration"]`.
- **Hard Game Cap (`Data.lua:269`, `CalcOffence.lua:5401, 6459`)**: All DoT DPS is capped at `DotDpsCap = 35,791,394` (`(2^31 - 1) / 60`).

## 3. Non-Damaging Ailments & Thresholds (`CalcOffence.lua:4969-4970, 5570, 5615`)

- `output.EnemyAilmentThreshold = data.monsterAilmentThresholdTable[env.enemyLevel] * calcLib.mod(enemyDB, nil, "EnemyAilmentThreshold")` (`CalcOffence.lua:4969-4970`).
- **Freeze / Electrocute / Heavy Stun (`CalcOffence.lua:5570, 5615`)**: Evaluated against `monsterPoiseThresholdTable` / `EnemyAilmentThreshold` using `data.defaultAilmentDamageTypes[ailment]["ScalesFrom"]`.
- **Shock / Chill**: Scale from hit damage relative to enemy ailment threshold and `AilmentMagnitude` / `AilmentEffect`.

> [!WARNING] Patch 1.0.0 Delta
> - **Bleed**: Base magnitude doubled to **30%** of pre-mitigation Physical hit/sec (was 15%); base duration on monsters increased to **8s** (was 5s).
> - **Poison**: Base duration increased to **4s** (was 2s); added **Necrotic Poison** (excluded from poison stack cap; Gas Clouds apply 1 Necrotic Poison while targets remain inside).
> - **Ignite**: Base duration increased to **5s** (was 4s); Wildfire/similar spread interval reduced to **0.5s** (was 1s).
> - **Withered & Decay**: Withered now grants **5% increased Damage over Time Taken** per stack (max 10, previously Chaos Damage Taken); added **Decay** debuff (`Contagion`, `Essence Drain`, `Profane Ritual`).
> - **Freeze / Pin Multi-Consume**: Consumable **1x** (Normal/Magic), **2x** (Rare), **3x** (Unique) before immobilisation is removed. See [1.0.0 Mechanics Delta](../../patch-notes/1.0.0-mechanics-delta.md).
