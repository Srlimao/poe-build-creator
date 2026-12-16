---
title: 06 - Resistance, Penetration, and Enemy Mitigation
tags:
  - poe1
  - pob
  - resistance
  - penetration
updated: 2026-11-25
---

# 06 — Resistance, Penetration, and Enemy Mitigation

Computed per damage type in `Modules/CalcOffence.lua:3565-3656` (with enemy baseline setup in `CalcSetup.lua` & `ConfigOptions.lua`).

## 1. Enemy Base Resistances & Boss Presets

From `ConfigOptions.lua` & `Data/Misc.lua`:
- **Standard Enemy (`None`)**: `0%` Elemental / `0%` Chaos Res.
- **Standard Boss (`Boss`)**: `40%` Ele / `25%` Chaos, `33%` less Curse Effect (`0.67x`).
- **Guardian / Pinnacle (`Pinnacle`)**: `50%` Ele / `30%` Chaos, `66%` less Curse Effect (`0.34x`).
- **Uber Pinnacle (`Uber`)**: `50%` Ele / `30%` Chaos, `66%` less Curse Effect (`0.34x`), plus `70%` less Damage Taken (`0.3x` multiplier).

## 2. Resistance Reduction vs Penetration (`CalcOffence.lua:3573-3643`)

1. **Resist Modification (applies to BOTH Hits and DoTs)**:
   - Base Enemy Res + Curses (scaled by `CurseEffect` & boss curse penalty) + Exposure (`-10%` to `-18%+`, non-stacking highest per element) + Scorch (`-1%` to `-30%`).
2. **Penetration (applies ONLY to Hits, never DoTs)**:
   - Subtracted directly from enemy resist: `effectiveResist = resist - pen` (`CalcOffence.lua:3640`).
   - Can push effective enemy resistance deep into negative values (increasing hit damage above `1.0x`), whereas ignoring resistance (e.g. Inquisitor Inevitable Judgement) forces `effectiveResist = 0` (`useRes = false`) and **cannot** benefit from penetration or negative res.
3. **Resistance Inversion (`CalcOffence.lua:3614-3642`)**:
   - With `HitsInvertEleResChance` / `HitsInvertChaosResChance` (e.g. Elemental Mastery 25%), inverted resist is `-resist` (capped by enemy max res), blended by inversion probability, and **then** reduced by penetration.
4. **Enemy `DamageTaken` Multipliers**:
   - Shock, Intimidate (`10%` Attack), Unnerve (`10%` Spell), Wither (`6%` Chaos per stack up to 15 = `90%`), Maim, and Covered in Ash (`20%` Fire) combine additively into `takenInc` (`1 + takenInc / 100`) and multiply by `takenMore` (`CalcOffence.lua:3629`).

## 3. Enemy Physical Mitigation (`CalcOffence.lua:3566-3571`)

- `resist = min(max(0, enemyBasePDR + armourReduction), EnemyPhysicalDamageReductionCap)`
- **Overwhelm** (`EnemyPhysicalDamageReduction` negative mods) reduces enemy PDR before cap/ignore checks; `IgnoreEnemyPhysicalDamageReduction` forces `resist = 0`.
