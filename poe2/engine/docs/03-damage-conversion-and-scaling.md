---
title: 03 - PoE2 Damage Conversion and Scaling
tags:
  - poe2
  - pob
  - conversion
  - damage
updated: 2026-11-26
---

# 03 — Damage Conversion and Scaling

PoE2 uses a fundamentally different conversion pipeline from PoE1 in `Modules/CalcOffence.lua`.

## 1. Conversion Normalization (`CalcOffence.lua:70-103`)

- `processDamageConversion(skillModList, skillCfg, fromType, skill)` collects skill-level conversions (`Skill<Src>DamageConvertTo<Dst>`) and global conversions (`<Src>DamageConvertTo<Dst>`).
- **Priority & Clamping**: Skill conversions take priority; if total conversion from a source exceeds `100%`, values scale down proportionally to sum to `100%`.
- **Gain as Extra** (`CalcOffence.lua:4102-4125`): `<Src>DamageGainAs<Dst>` and `Skill<Src>DamageGainAs<Dst>` are stored in `activeSkill.gainTable` and add directly without capping at 100%.

## 2. Single-Step Base Summation (No Double-Dipping) (`CalcOffence.lua:4128-4190`)

Unlike PoE1's recursive multi-stage `calcDamage`, PoE2 resolves **all** conversions and Gains-as-Extra at the base-damage stage **before** percentage scaling:

1. Compute unscaled `output[damageType.."MinBase"]` / `MaxBase` from weapon/skill + flat added damage (`CalcOffence.lua:4128-4138`).
2. Compute `convertedMin, convertedMax = calcConvertedDamage(...)` (`CalcOffence.lua:141, 4164`) and `gainedMin, gainedMax = calcGainedDamage(...)` (`CalcOffence.lua:4165`).
3. Sum into `output[damageType.."SummedMinBase"] = baseMin * convMult + convertedMin + gainedMin` (`CalcOffence.lua:4168-4171`).
4. Run `calcDamage(activeSkill, output, cfg, breakdown, damageType, 0)` (`CalcOffence.lua:178-223, 4215`) on each final `damageType`:
   - `typeFlags = bor(typeFlags, dmgTypeFlags.flags[damageType])` (`CalcOffence.lua:181`) — **only the final damage type's modifiers apply**!
   - Physical converted to Fire scales with `FireDamage` / `ElementalDamage` / generic `Damage`, **NOT** with `% increased Physical Damage`.
   - Formula (`CalcOffence.lua:221-222`):
     $$\text{Min}_{\text{type}} = \text{round}(\text{SummedMinBase} \times \text{inc} \times \text{more} \times \text{moreMin}_{\text{type}})$$
