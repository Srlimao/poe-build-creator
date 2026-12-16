---
title: 07 - PoE2 Defences and EHP
tags:
  - poe2
  - pob
  - defence
  - ehp
updated: 2026-11-26
---

# 07 — Defences and EHP

Implemented in `Modules/CalcDefence.lua` (`calcs.defence` at line `790`, `calcs.buildDefenceEstimations` at line `2222`).

## 1. Armour & Physical Mitigation (`CalcDefence.lua:57-65`, `Data.lua:261-262`)

$$\text{ArmourDR\%} = \frac{\text{Armour}}{\text{Armour} + 10 \times \text{RawDamage}} \times 100$$

- PoE2 uses `ArmourRatio = 10` (twice the armour needed vs PoE1's `5x` for the same mitigation on a given hit).
- Armour-applies-to-elemental mods (`ArmourAppliesTo<Element>DamageTaken`, `CalcDefence.lua:396-402`) and Soul Cores (e.g. `+40% of Armour also applies to Cold/Lightning Damage`) mitigate elemental hits using effective armour.

## 2. Evasion, Deflection & Block (`CalcDefence.lua:41-55`, `Data.lua:250-256`)

- **Monster Hit Chance vs Player Evasion (`CalcDefence.lua:41-47`)**:
  $$\text{MonsterHitChance} = \text{clamp}\!\left(\text{round}\!\left(\left(1 - \frac{0.95 \times \text{Evasion}}{\text{Evasion} + 4 \times \text{Accuracy}}\right) \times 100\right),\, 5,\, 100\right)$$
- **Deflection (`CalcDefence.lua:49-55`)**:
  $$\text{DeflectChance} = \text{clamp}\!\left(100 - \text{round}\!\left(\frac{\text{Accuracy}}{\text{Accuracy} + \text{Deflection} \times 0.12} \times 150 - 50\right),\, 0,\, 95\right)$$
  Reduces incoming deflected hit damage by `DeflectEffect` (`Data.lua:256`).
- **Block (`Data.lua:253`)**: Default cap up to `BlockChanceCap = 90%`; shields and active block interact directly with enemy hits.

## 3. Energy Shield & Chaos Damage (`CalcDefence.lua:592`)

```lua
local esDamageTypeMultiplier = damageType == "Chaos" and not modDB:Flag(nil, "ChaosNotDoubleESDamage") and 2 or 1
```
- **Chaos deals 2x damage to Energy Shield** by default in PoE2 (`esDamageTypeMultiplier = 2`), before reaching Life (unless Chaos Inoculation or `ChaosNotDoubleESDamage` is active).

## 4. Maximum Hit Taken & `TotalEHP` (`CalcDefence.lua:2222, 3416, 3798`)

- **`<Type>MaximumHitTaken`**: Solves for the largest single incoming hit of `Physical`, `Fire`, `Cold`, `Lightning`, or `Chaos` survivable across active pools (`reducePoolsByDamage`, `CalcDefence.lua:473`).
- **`TotalEHP` (`CalcDefence.lua:3416`)**: `TotalNumberOfHits * totalEnemyDamageIn` simulated over repeated hits (`ehpCalcMaxIterationsToCalc`, `CalcDefence.lua:2134`) combining Evasion, Deflection, Block, Mitigation, Recovery, and Pools.

> [!WARNING] Patch 1.0.0 Delta
> - **Charm Slots**: Maximum Charm Slots increased from **3 to 6**.
> - **Corrupted Blood**: Reworked into a debuff capped at **50% maximum Life** that removes stacks equal to Life lost to double incoming Life loss (excess Life recovery harmlessly removes stacks).
> - **Keystone / Pool Updates**: Added **Embrace the Night** (`Nightguard` damage reservation pool in place of Spirit) and reworked **Pain Attunement** / **Unwavering Stance** / **Dance with Death**; Flask passives buffed 2–2.5x. See [1.0.0 Mechanics Delta](../../patch-notes/1.0.0-mechanics-delta.md).
