---
title: 04 - PoE2 Hits, Crit, Accuracy, and Speed
tags:
  - poe2
  - pob
  - crit
  - accuracy
  - speed
updated: 2026-11-26
---

# 04 — Hits, Crit, Accuracy, and Speed

## 1. Accuracy, Distance Falloff & Hit Chance (`CalcDefence.lua:33-39`, `CalcOffence.lua:2770-2805`)

- **Accuracy Base**: Dexterity grants `AccuracyPerDexBase = 6` Accuracy per Dex (`Data.lua:242`).
- **Distance Falloff (`Data.lua:258-260`)**: Beyond `AccuracyFalloffStart = 20` units up to `AccuracyFalloffEnd = 90` units, projectile/ranged attack accuracy suffers up to `MaxAccuracyRangePenalty` before hit chance is computed.
- **PoE2 Hit Chance Formula (`CalcDefence.lua:33-39`)**:
  $$\text{HitChance} = \text{clamp}\!\left(\text{round}\!\left(\frac{\text{Accuracy} \times 1.25}{\text{Accuracy} + \text{Evasion} \times 0.3} \times 100\right),\, 5,\, 100\right)$$
- **Cannot Be Evaded**: Resolute Technique / `CannotBeEvaded` sets `AccuracyHitChance = 100%` (`CalcOffence.lua:2770`).

## 2. Critical Strikes (`CalcOffence.lua:4030-4041, 4253-4255`)

- PoB2 evaluates crit and non-crit passes (`for pass = 1, 2`, `CalcOffence.lua:4203`) and blends them via `CritEffect = 1 - c + c * CritMultiplier` (`CalcOffence.lua:4031`).
- **Base Crit & Crit Bonus**: Weapon/spell base crit chance is scaled by `% increased Critical Hit Chance` and flat crit modifiers; critical damage bonus scales `output.CritMultiplier`.

## 3. Attack, Cast & Reload Speed (`CalcOffence.lua:2710-2885`)

- Local weapon attack speed modifies weapon `AttackRate`; global Attack/Cast Speed `INC`/`MORE` and Action Speed multiply effective `output.Speed = 1 / output.Time`.
- Crossbows include base `ReloadTimeBase` (e.g. `0.75s–0.85s` in `Data/Bases/crossbow.lua`) alongside firing rate.

> [!WARNING] Patch 1.0.0 Delta
> - **Critical Scaling**: Almost all `% increased Critical Hit Chance` nodes were removed from the Passive Tree; **Critical Weakness** now grants `+1%` **Total** Critical Hit Chance (previously Base), lasts `8s`, and caps at `10` stacks (previously `20`).
> - **`Total Attack Time` Removed**: Skills previously using `Total Attack Time` now use **Added Attack Time**, letting global attack speed scale them normally.
> - **Dual Wielding**: Attacks hitting with both weapons in one use always use the average attack speed of both weapons (two separate hits). See [1.0.0 Mechanics Delta](../../patch-notes/1.0.0-mechanics-delta.md).
