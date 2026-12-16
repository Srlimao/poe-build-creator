---
title: 04 - Hits, Crit, Accuracy, and Speed
tags:
  - poe1
  - pob
  - crit
  - accuracy
  - speed
updated: 2026-11-25
---

# 04 — Hits, Crit, Accuracy, and Speed

## 1. Accuracy & Hit Chance (`CalcDefence.lua:60-66`, `CalcOffence.lua:2216-2297`)

- Player Accuracy: $\text{Accuracy} = \max(0, \lfloor \text{Base} \times (1 + \text{INC}/100) \times \text{MORE} \rfloor)$ (`CalcOffence.lua:2224`), where base Dexterity contributes `2` Accuracy per Dex (`Data.lua:239`).
- PoB's PoE1 Hit Chance formula (`CalcDefence.lua:60-66`):
  $$\text{AccuracyHitChance} = \text{clamp}\!\left(\text{round}\!\left(\frac{\text{Accuracy}}{\text{Accuracy} + (\text{Evasion} / 5)^{0.9}} \times 125\right),\, 5,\, 100\right)$$
- Final Hit Chance accounts for enemy Block (`CalcOffence.lua:2276`):
  $$\text{HitChance} = \text{AccuracyHitChance} \times \left(1 - \frac{\text{enemyBlockChance}}{100}\right)$$
- Spells, `CannotBeEvaded` (e.g. Resolute Technique / Hits Can't Be Evaded), and `CannotEvade` force `AccuracyHitChance = 100%` (`CalcOffence.lua:2257-2258`).
- **Precise Technique**: Checks `Accuracy > Life` per weapon pass (`CalcOffence.lua:2296-2297`).

## 2. Attack & Cast Speed (`CalcOffence.lua:2300+`, `CalcPerform.lua:1157`)

- Local weapon attack speed modifiers apply to weapon `AttackRate`; global Attack/Cast Speed `INC`/`MORE` and **Action Speed** (`calcs.actionSpeedMod` in `CalcPerform.lua:1157`) multiply effective skill speed (`output.Speed = 1 / output.Time`).
- `Repeats` (Multistrike / Spell Echo) modify effective hit rate and mana cost per cycle.

## 3. Critical Strikes

- **Base Crit**: Weapon `CritChanceBase` + flat `+<x>% to Critical Strike Chance` (e.g. Increased Critical Strikes Support, Assassin, Brittle).
- **Effective Crit Chance**: Clamped `[0%, 100%]` (or `5%`–`100%` depending on cap/overrides), with Lucky Crit calculating $1 - (1 - c)^2$ and Unlucky calculating $c^2$.
- **Crit Multiplier**: Base `150%` (`+50%` extra damage on crit), scaled by enemy crit damage reduction / extra damage taken from crits.

## 4. Impale (`CalcOffence.lua:1645-1650`, `Data.lua:268`)

- Base stored physical damage: `ImpaleStoredDamageBase = 0.1` (`10%` of pre-mitigation physical hit damage).
- Base Impale duration: `impaled_debuff_base_duration_ms / 1000` (server-tick quantized via `ServerTickRate`), consumed on subsequent hits up to max Impale stacks (default 5).
