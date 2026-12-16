---
title: 01 - PoB Calculation Pipeline Overview
tags:
  - poe1
  - pob
  - pipeline
updated: 2026-11-25
---

# 01 — Calculation Pipeline Overview

PoB's calculation engine is orchestrated by `Modules/Calcs.lua`, which loads `CalcSetup`, `CalcPerform`, `CalcActiveSkill`, `CalcDefence`, `CalcOffence`, `CalcTriggers`, and `CalcMirages` (`Calcs.lua:14-22`).

```mermaid
flowchart LR
    Init["calcs.initEnv<br/>(CalcSetup.lua:487)"] --> Perform["calcs.perform<br/>(CalcPerform.lua:1309)"]
    Perform --> Keystones["Merge Keystones<br/>(CalcPerform.lua:1315)"]
    Keystones --> Minions["Init Minions / Guardians<br/>(CalcPerform.lua:1318-1352)"]
    Minions --> Enemy["Apply Enemy Modifiers<br/>(CalcPerform.lua:1381-1394)"]
    Enemy --> Res["Life / Mana Reservation<br/>& Buffs / Charges"]
    Res --> Def["calcs.defence<br/>(CalcDefence.lua:653)"]
    Def --> EHP["calcs.buildDefenceEstimations<br/>(CalcDefence.lua:1702)"]
    EHP --> Off["calcs.offence<br/>(CalcOffence.lua:348)"]
    Off --> Trig["calcs.triggers / mirages<br/>(CalcTriggers.lua:1626, CalcMirages.lua:60)"]
    Trig --> Full["calcs.calcFullDPS<br/>(Calcs.lua:149)"]
```

## Key Entry Points

- **`calcs.buildOutput(build, mode)`** (`Calcs.lua:403`): Top-level entry for `MAIN` (sidebar) and `CALCS` (breakdown tab). Calls `initEnv`, runs `calcs.perform`, then computes `FullDPS` via `calcs.calcFullDPS` (`Calcs.lua:411`) and checks skill resource cost warnings (`Calcs.lua:426-452`).
- **`calcs.initEnv(build, mode, override, specEnv)`** (`CalcSetup.lua:487`): Builds `env.modDB` (player), `env.enemyDB` (enemy), passive node modifiers (two-pass radius jewels at `CalcSetup.lua:159-207`), Bandit mods (`CalcSetup.lua:663-672`), Pantheon mods (`CalcSetup.lua:674-685`), Config tab inputs (`CalcSetup.lua:692`), equipped items, and `activeSkillList`.
- **`calcs.perform(env, skipEHP)`** (`CalcPerform.lua:1309`): Evaluates keystones, minions, enemy modifiers, reservations, buffs/charges, `calcs.defence`, `calcs.offence`, triggers, and mirages in deterministic order.
- **`calcs.getMiscCalculator(build)`** (`Calcs.lua:89`): Returns a fast `calcFunc(override, useFullDPS)` closure used for node/item/gem delta comparisons and trade weight searching.

## Constants Reference (`Modules/Data.lua:236-304`)

- `ServerTickTime = 0.033` s (`ServerTickRate = 1 / 0.033` ≈ `30.303` ticks/s)
- `DotDpsCap = 35791394` (`(2^31 - 1) / 60`, game's per-minute signed 32-bit cap)
- `MaxEnemyLevel = 85`
