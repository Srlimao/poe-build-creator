---
title: Smoke Test - Ground Slam Juggernaut
class: Marauder
ascendancy: Juggernaut
main_skill: Ground Slam
patch: "3.30"
archetype: melee-slam
budget_tier: mid-game
tags:
  - poe1
  - build
  - smoke-test
updated: 2026-11-25
---

# Smoke Test Build — Ground Slam Juggernaut

Automated end-to-end verification build demonstrating the full PoE1 vault workflow:
1. Passive tree pathing verified via `poe-query passive path` (Marauder -> Resolute Technique, Barbarism, Heart of the Warrior, Butchery + Juggernaut Unflinching/Unstoppable/Unbreakable).
2. Active & support gems verified via `poe-query skill supports-for "Ground Slam"` (`Brutality`, `Melee Physical Damage`, `Impale`, `Maim`).
3. Unique (`The Anvil`) and rare items (`Vaal Axe`, `Astral Plate`, `Titan Greaves`, `Two-Stone Ring`) validated via `poe-query unique` and `poe-query mod check-item`.
4. Compiled via `poe-pob build-xml` -> [pob.xml](pob.xml), verified headlessly via `poe-pob calc`, and exported to [share-code.txt](share-code.txt).

See [progression.md](progression.md) and [config.json](config.json).
