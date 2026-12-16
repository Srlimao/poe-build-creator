---
title: PoB Calculation Engine Reference
tags:
  - poe1
  - pob
  - engine
  - moc
updated: 2026-11-25
---

# Path of Building Calculation Engine Docs

Extracted directly from the mirrored PoB Community Lua source (`poe1/engine/pob-src/src/`, currently **v2.69.0 / PoE 3.30**). See [source-index.json](source-index.json) for a machine-readable map of every function and section line number.

## Chapters

1. [Pipeline Overview](01-pipeline-overview.md) — `Calcs.lua`, `CalcSetup.lua`, `CalcPerform.lua`, and execution order.
2. [Mod System and Flags](02-mod-system-and-flags.md) — `ModStore`, `ModDB`, `ModFlag`, `KeywordFlag`, stacking semantics, and `ModParser.lua`.
3. [Damage Conversion and Scaling](03-damage-conversion-and-scaling.md) — Conversion order, >100% normalization, Gain-as-Extra, and `calcDamage`.
4. [Hits, Crit, Accuracy, and Speed](04-hits-crit-accuracy-and-speed.md) — Accuracy vs Evasion, Crit chance/multi, Attack/Cast time, Impale.
5. [DoT and Ailments](05-dot-and-ailments.md) — `calcAilmentSourceDamage`, Ignite/Bleed/Poison, `DotDpsCap`, Perfect Agony, non-damaging ailment thresholds.
6. [Resistance, Penetration, and Enemy Mitigation](06-resistance-penetration-and-enemy-mitigation.md) — Enemy res, curses, exposure, penetration, inversion, armour reduction.
7. [Defences and EHP](07-defences-and-ehp.md) — Armour, Evasion, Block, Suppression, Damage Taken As, Max Hit Taken, and `TotalEHP`.
8. [Skills, Supports, and Triggers](08-skills-supports-and-triggers.md) — `CalcActiveSkill.lua`, postfix `SkillType` matching, reservation, and `CalcTriggers.lua`.
