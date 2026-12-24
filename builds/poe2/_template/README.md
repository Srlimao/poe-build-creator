---
title: PoE2 Build Template
class: Warrior
ascendancy: Titan
main_skill: Rolling Slam
patch: "1.0"
archetype: melee-slam
budget_tier: league-start
tags:
  - poe2
  - build
  - template
updated: 2026-12-24
---

# PoE2 Build Name

## Concept & Scaling Vectors

- **Main Skill**: Describe primary damage skill, `statSet`, and combo/payoff mechanics.
- **Offence Scaling**: Flat damage, single-step conversion (scales with final type only), crit/accuracy/Resolute Technique, speed, penetration/exposure/curses, Armour Break.
- **Defence Layers**: Life/ES pool, Armour (`ArmourRatio = 10`) / Evasion / Deflection, Block, Elemental & Chaos Resistances, Charms, Spirit reservation budget.

## Key Uniques, Runes & Breakpoints

- Query uniques with `uv run --project poe2/tools poe2-query unique "<name>" --json`.
- Query Runes/Soul Cores with `uv run --project poe2/tools poe2-query crafting augments "<query>" --json`.

## Verification Checklist

- [ ] Runs comfortably on a budget by default (unless a higher budget is explicitly specified)
- [ ] Uses one shared passive tree across progression (unless a big respec requires a separate `<Spec>` / closed interval)
- [ ] Late-game progression pairs concrete **budget tier + character level** at every endgame stage
- [ ] All rare item mods validated with `poe2-query mod check-item`
- [ ] All support gems verified with `poe2-query skill supports-for`
- [ ] Passive tree pathing verified with `poe2-query passive path`
- [ ] `poe2-pob calc pob.xml --json` passes defensive & offensive targets (including Spirit)
- [ ] [Progression Plan](progression.md) | [Config JSON](config.json) | [PoB XML](pob.xml) | [Share Code](share-code.txt)
