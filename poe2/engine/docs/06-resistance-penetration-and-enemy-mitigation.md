---
title: 06 - PoE2 Resistance, Penetration, and Enemy Mitigation
tags:
  - poe2
  - pob
  - resistance
  - penetration
updated: 2026-11-26
---

# 06 — Resistance, Penetration, and Enemy Mitigation

Computed per damage type in `Modules/CalcOffence.lua:466-475, 4285-4395` (with enemy baseline presets in `Modules/ConfigOptions.lua`).

## 1. Enemy Presets (`ConfigOptions.lua`)

- **Standard Enemy (`None`)**: Level-matched, `0%` default Elemental/Chaos res unless overridden.
- **Standard Boss (`Boss`)**: `Unique` + `RareOrUnique`, `-50%` MORE `CurseEffectOnSelf`, `-50%` MORE `ExposureEffectOnSelf`, `+500%` MORE `PoiseThreshold`.
- **Guardian / Pinnacle (`Pinnacle`)**: `50%` Ele Res, `0%` Chaos Res, level `82+`, `-50%` MORE Curse & Exposure effect.
- **Uber Pinnacle (`Uber`)**: Same as Pinnacle plus `-70%` MORE `DamageTaken` (`0.3x` multiplier).

## 2. Penetration Floor vs Curses & Exposure (`CalcOffence.lua:466-475, 4287-4388`)

```lua
local calcPenResist = function(resist, minPen, pen)
    return resist > minPen and m_max(resist - pen, minPen) or resist
end
```

- **Penetration (`minPen = 0` by default, `CalcOffence.lua:4288`)**: Penetration **cannot reduce enemy resistance below `0%`** in PoE2 (unless modified by `PenetrationMinimum`), and if resistance is already negative, penetration leaves it unchanged!
- **Curses & Exposure**: Applied to `resist` *before* `calcPenResist` and **can** push enemy resistance below `0%` (scaling both hits and ailments/DoTs).

## 3. Enemy Armour & Armour Break (`CalcOffence.lua:4293-4317`, `CalcDefence.lua:57-65`)

- Enemy armour mitigation uses `calcs.armourReductionF(enemyArmour, rawDamage)` with `ArmourRatio = 10` (`Data.lua:261`).
- With `CanArmourBreakBelowZero` (`CalcOffence.lua:4295-4298`), Armour Break can push enemy armour negative (increasing Physical damage taken up to `NegArmourDmgBonusCap = 100%`, `Data.lua:262`).

> [!WARNING] Patch 1.0.0 Delta
> - **Exposure**: Now applies **-30%** to Elemental Resistances by default (previously `-20%`).
> - **Armour Break / Sundered Armour**: Base duration is now **15s** (previously `12s`); **Fully Broken Armour** and **Sundered Armour** each grant **25%** increased Physical Damage taken (previously `20%`).
> - **Impale**: Default limit reduced to **20 stacks** (previously `60`); hits that can inflict Impale cannot extract Impale; extracting Impale from a Poisoned target deals a `1.5m` unscalable secondary Physical explosion. See [1.0.0 Mechanics Delta](../../patch-notes/1.0.0-mechanics-delta.md).
