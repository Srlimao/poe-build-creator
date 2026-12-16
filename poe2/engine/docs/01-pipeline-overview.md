---
title: 01 - PoB2 Calculation Pipeline Overview
tags:
  - poe2
  - pob
  - pipeline
updated: 2026-11-26
---

# 01 — PoB2 Calculation Pipeline Overview

PoB2's calculation engine is orchestrated by `Modules/Calcs.lua`, which loads `CalcSetup`, `CalcPerform`, `CalcActiveSkill`, `CalcDefence`, `CalcOffence`, `CalcTriggers`, and `CalcMirages`.

```mermaid
flowchart LR
    Init["calcs.initEnv<br/>(CalcSetup.lua:842)"] --> Perform["calcs.perform<br/>(CalcPerform.lua:1193)"]
    Perform --> Keystones["Merge Keystones<br/>(CalcPerform.lua:147, 1201)"]
    Keystones --> Pools["calcs.doActorLifeManaSpirit<br/>(CalcPerform.lua:3320)"]
    Pools --> Def["calcs.defence<br/>(CalcPerform.lua:3456)"]
    Def --> EHP["calcs.buildDefenceEstimations<br/>(CalcDefence.lua:2222)"]
    EHP --> Off["calcs.offence<br/>(CalcPerform.lua:3517)"]
    Off --> Full["calcs.calcFullDPS<br/>(Calcs.lua:270)"]
```

## Key Entry Points

- **`calcs.buildOutput(build, mode)`** (`Calcs.lua:518`): Top-level entry for `MAIN` (sidebar) and `CALCS` (breakdown tab). Calls `initEnv`, runs `calcs.perform`, and evaluates `FullDPS` via `calcs.calcFullDPS` (`Calcs.lua:270`).
- **`calcs.initEnv(build, mode, override, specEnv)`** (`CalcSetup.lua:842`): Builds `env.modDB` (player), `env.enemyDB` (enemy), passive node modifiers (including two-pass radius jewels and Weapon Set passives), Config tab inputs (`CalcSetup.lua:1032`), equipped items + socketed Runes/Soul Cores (`CalcSetup.lua:1505`), Charms (`env.charms`), and `activeSkillList`.
- **`calcs.perform(env, skipEHP)`** (`CalcPerform.lua:1193`): Merges keystones, initializes minions, applies enemy modifiers, calculates Life/Mana/Spirit pools and Spirit/Mana reservations (`CalcDefence.lua:74, 177`), then executes `calcs.defence` and `calcs.offence`.
- **`calcs.getMiscCalculator(build)`** (`Calcs.lua:92`): Returns a fast `calcFunc(override, useFullDPS)` closure used for node/item/gem delta comparisons.

## Constants Reference (`Modules/Data.lua:239-275`)

- `ServerTickTime = 0.033` s (`ServerTickRate = 1 / 0.033` ≈ `30.303` ticks/s)
- `AccuracyPerDexBase = 6`
- `ArmourRatio = 10` (`NegArmourDmgBonusCap = 100`)
- `DotDpsCap = 35791394` (`(2^31 - 1) / 60`)
