---
title: 07 - Defences and EHP
tags:
  - poe1
  - pob
  - defence
  - ehp
updated: 2026-11-25
---

# 07 — Defences and EHP

Implemented in `Modules/CalcDefence.lua` (`calcs.defence` at line `653`, `calcs.buildDefenceEstimations` at line `1702`).

## 1. Armour & Physical Mitigation (`CalcDefence.lua:69-79, 114-127`)

$$\text{ArmourDR\%} = \frac{\text{Armour}}{\text{Armour} + 5 \times \text{RawDamage}} \times 100$$

- Capped together with Endurance Charges (`4%` PDR per charge) and flat PDR at `DamageReductionCap` (`90%`, `Data.lua:243`).
- `ArmourAppliesTo<Element>DamageTaken` (e.g. Juggernaut Unbreakable / Transcendence) applies a fraction of effective armour after resistances (`effDamage = damage * resMult`, `CalcDefence.lua:114-125`).

## 2. Evasion, Block & Spell Suppression

- **Evasion (`CalcDefence.lua:60-66`)**: Uses the same PoE1 entropy curve against enemy accuracy; capped at `95%` (`Data.lua:247`).
- **Block / Spell Block (`Data.lua:249`)**: Default cap `75%` (up to `90%` via max block mods); checked after evasion.
- **Spell Suppression (`Data.lua:250-251`)**: Chance cap `100%`; base prevented spell damage is `40%` (increased by mods like Inveterate / Prevented Spell Damage).

## 3. Damage Taken As Conversion (`CalcDefence.lua:86-145`)

`calcs.applyDmgTakenConversion` shifts incoming hit damage using `SourceDamageTakenAsTarget` (e.g. Physical taken as Fire/Chaos) **before** applying target resistances, armour, and `DamageTaken` modifiers. Total shift > 100% is clamped so original type takes `max(1 - totalTakenAs / 100, 0)`.

## 4. Maximum Hit Taken & Effective Hit Pool (`CalcDefence.lua:1702+`, `Data.lua:282-295`)

- **`<Type>MaximumHitTaken`**: Binary-searches or solves for the largest single incoming raw hit of `Physical`, `Fire`, `Cold`, `Lightning`, or `Chaos` that your active pools (Life + Ward + Mind over Matter Mana + Energy Shield + Guard/Frost Shield/Aegis + Damage Taken As) can survive in one hit.
- **`TotalEHP`**: Simulates repeated incoming hits of the configured enemy damage profile (`ehpCalcMaxIterationsToCalc = 50`, `Data.lua:293`) incorporating `ConfiguredNotHitChance` (Evasion, Dodge, Avoidance), Block, Suppression, Mitigation, Recovery on hit/block, and Pool sizes (`CalcDefence.lua:1715-1735`).
