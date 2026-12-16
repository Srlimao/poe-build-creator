---
title: PoE2 Calculation Engine Reference
tags:
  - poe2
  - pob
  - engine
  - moc
updated: 2026-11-26
---

# Path of Building 2 Calculation Engine Docs

Extracted directly from the mirrored PoB2 Community Lua source (`poe2/engine/pob-src/src/`, currently **v0.23.1 / Tree 0_5**). See [source-index.json](source-index.json) for a machine-readable map of every function and section line number.

> [!WARNING] Patch 1.0.0 Delta Active
> Official PoE2 **1.0.0** patch notes are integrated in [PoE2 1.0.0 Mechanics Delta](../../patch-notes/1.0.0-mechanics-delta.md) and queryable via `poe2-query patch`. Until PoB2 `1.0` releases, `poe2-pob calc` evaluates the `0.5` (`0.23.1`) formulas documented below.

## Chapters

1. [Pipeline Overview](01-pipeline-overview.md) — `Calcs.lua`, `CalcSetup.lua`, `CalcPerform.lua`, Spirit & Weapon Sets.
2. [Mod System and Flags](02-mod-system-and-flags.md) — `ModStore`, `ModDB`, `ModFlag`, `KeywordFlag`, stacking semantics.
3. [Damage Conversion and Scaling](03-damage-conversion-and-scaling.md) — PoE2 single-step conversion (`SummedMinBase`), Gain-as-Extra, and `calcDamage`.
4. [Hits, Crit, Accuracy, and Speed](04-hits-crit-accuracy-and-speed.md) — Distance accuracy falloff, Crit, Attack/Cast/Reload speed.
5. [DoT and Ailments](05-dot-and-ailments.md) — `calcMinMaxUnmitigatedAilmentSourceDamage`, Ignite/Bleed/Poison, `DotDpsCap`, Poise/Freeze/Electrocute thresholds.
6. [Resistance, Penetration, and Enemy Mitigation](06-resistance-penetration-and-enemy-mitigation.md) — Penetration `minPen = 0` floor, Curses/Exposure, Armour Break below zero.
7. [Defences and EHP](07-defences-and-ehp.md) — Armour (`ArmourRatio = 10`), Evasion, Deflection, Block, Chaos 2x vs ES, Max Hit & `TotalEHP`.
8. [Skills, Supports, and Triggers](08-skills-supports-and-triggers.md) — `statSets`, `CalcActiveSkill.lua`, postfix `SkillType` matching, Spirit reservation, and `CalcTriggers.lua`.
