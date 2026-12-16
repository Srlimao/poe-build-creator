---
title: Smoke Test - Rolling Slam Titan
class: Warrior
ascendancy: Titan
main_skill: Rolling Slam
patch: "0.5"
archetype: melee-slam
budget_tier: mid-game
tags:
  - poe2
  - build
  - smoke-test
updated: 2026-11-26
---

# Smoke Test Build — Rolling Slam Titan

Automated end-to-end verification build demonstrating the full PoE2 vault workflow:
1. Passive tree pathing verified via `poe2-query passive path` (`Warrior` -> `Resolute Technique` node `44017` + Titan ascendancy `Hulking Form`, `Stone Skin`, `Mysterious Lineage`).
2. Active & support gems verified via `poe2-query skill supports-for "Rolling Slam"` (`Heavy Swing`, `Brutality III`, `Fist of War III`, `Aftershock II`) plus `Herald of Ash` (Spirit buff).
3. Rare item bases and affixes checked via `poe2-query base` and `poe2-query mod search` / `poe2-query mod check-item` (`Massive Greathammer`, `Conqueror Plate`, `Stone Greaves`, `Solar Amulet`, `Iron Ring`).
4. Compiled via `poe2-pob build-xml` -> [pob.xml](pob.xml), verified headlessly via `poe2-pob calc`, and exported to [share-code.txt](share-code.txt).

See [progression.md](progression.md) and [config.json](config.json).
