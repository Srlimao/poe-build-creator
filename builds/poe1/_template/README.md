---
title: Build Template
class: Marauder
ascendancy: Juggernaut
main_skill: Ground Slam
patch: "3.30"
archetype: melee-slam
budget_tier: league-start
tags:
  - poe1
  - build
  - template
updated: 2026-12-24
---

# Build Name

## Concept & Scaling Vectors

- **Main Skill**: Describe primary damage skill and mechanics.
- **Offence Scaling**: Flat damage, conversion, crit/non-crit, speed, penetration/exposure, curses.
- **Defence Layers**: Life/ES pool, Armour/Evasion, Spell Suppression/Block, mitigation, recovery, ailment immunity.

## Key Uniques & Breakpoints

- Query uniques with `uv run --project poe1/tools poe-query unique "<name>" --json`.

## Verification Checklist

- [ ] Runs comfortably on a budget by default (unless a higher budget is explicitly specified)
- [ ] Uses one shared passive tree across progression (unless a big respec requires a separate `<Spec>`)
- [ ] Late-game progression pairs concrete **budget tier + character level** at every endgame stage
- [ ] All rare item mods validated with `poe-query mod check-item`
- [ ] All support gems verified with `poe-query skill supports-for`
- [ ] Passive tree pathing verified with `poe-query passive path`
- [ ] `poe-pob calc pob.xml --json` passes defensive & offensive targets
- [ ] [Progression Plan](progression.md) | [Config JSON](config.json) | [PoB XML](pob.xml) | [Share Code](share-code.txt)
