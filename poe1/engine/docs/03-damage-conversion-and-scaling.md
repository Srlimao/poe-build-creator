---
title: 03 - Damage Conversion and Scaling
tags:
  - poe1
  - pob
  - conversion
  - damage
updated: 2026-11-25
---

# 03 — Damage Conversion and Scaling

PoB computes hit & base damage in `Modules/CalcOffence.lua` following PoE1's strict one-way conversion chain.

## 1. Conversion Sequence (`CalcOffence.lua:34`)

```text
Physical -> Lightning -> Cold -> Fire -> Chaos
```

Damage can **only** convert forward along `dmgTypeList = {"Physical", "Lightning", "Cold", "Fire", "Chaos"}` (`CalcOffence.lua:78-82`).

## 2. Conversion Normalization (`CalcOffence.lua:1965-2014`)

For each source damage type `damageType` (`1..4`):
1. PoB separates **Skill conversions** (`Skill<Src>DamageConvertTo<Dst>`) from **Global conversions** (`<Src>DamageConvertTo<Dst>`, `ElementalDamageConvertTo...`, `NonChaosDamageConvertTo...`).
2. **If `skillTotal > 100%`**: Skill conversions scale down proportionally (`100 / skillTotal`), and all global conversions from that source are zeroed (`CalcOffence.lua:1982-1990`).
3. **Else if `globalTotal + skillTotal > 100%`**: Skill conversions take priority; global conversions scale down by `(100 - skillTotal) / globalTotal` (`CalcOffence.lua:1991-1998`).
4. Each destination conversion percent is rounded to whole percent (`CalcOffence.lua:2003`), and remaining un-converted fraction is `dmgTable.mult = 1 - min(convertedTotal / 100, 1)` (`CalcOffence.lua:2009`).
5. **Gain as Extra** (`<Src>DamageGainAs<Dst>`, `NonChaosDamageGainAsChaos`, etc.) is **not** capped at 100% and adds directly to `conversionTable[src][dst] = (conversion + add) / 100` (`CalcOffence.lua:2006`).

## 3. Recursive `calcDamage` (`CalcOffence.lua:70-141`)

Crucial PoE1 rule: **Converted damage inherits the `dmgTypeFlags` of every damage type it passed through** (`typeFlags = bor(typeFlags, dmgTypeFlags.flags[damageType])`, `CalcOffence.lua:73`).

- For example, Physical converted to Cold -> Fire benefits from `PhysicalDamage`, `ColdDamage`, `FireDamage`, `ElementalDamage`, and generic `Damage` **combined additively into a single `inc` and `more` sum** (no double-dipping of the same modifier!).
- Formula at each stage (`CalcOffence.lua:111-135`):
  $$\text{Min}_{\text{type}} = ((\text{BaseMin} \times \text{inc} \times \text{more}) \times \text{moreMin}_{\text{generic}} + \text{addMin}_{\text{from\_prev}}) \times \text{moreMin}_{\text{type}} \times \text{incMin}_{\text{type}}$$
- Converted paths retain fractional values until reaching the final un-converted type (`CalcOffence.lua:136-140`).
