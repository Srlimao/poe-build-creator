---
name: poe2-build-planner
description: >-
  Author, troubleshoot, and strictly validate Path of Exile 2 In-Game Build Planner (.build) JSON files.
  Use whenever creating, editing, or fixing a PoE2 .build file, mapping 1.0+ skills/supports from RePoE,
  or generating cumulative passive tree snapshots for Poe2Builder and PoE2's BuildPlanner directory.
---

# PoE2 In-Game Build Planner (`.build`) Workflow

Follow [PoE2 Build Planner Format](../../../docs/poe2-build-planner-format.md) whenever authoring or fixing `.build` files.

## 1. Non-Negotiable Schema & Tree Rules

1. **Internal Ascendancy ID**: Use internal IDs (`"Duelist2"`, `"Ranger1"`, `"Mercenary1"`), never display names (`"Knight"`, `"Deadeye"`).
2. **Exclude Unallocatable Tree Nodes**: Never include class starts, ascendancy starts, `isMastery`, `isProxy`, `isOnlyImage`, or `"root"` in `passives`—and **exclude `isMastery` and `"root"` from pathfinding adjacency** so shortest paths never route through Mastery hubs or jump across `"root"`.
3. **Non-Duplicated Progressive `level_interval` Ranges**: Emit each passive node ID **once** with an open-ended progressive range (`[1, 100]`, `[16, 100]`, `[34, 100]`, `[56, 100]`) rather than repeating the same node ID across multiple disjoint brackets. Only use a closed `[min, max]` range for nodes that are actually respecced out at level `max + 1`.
4. **Blended Level Transitions & Early Passive Stages**: Open passive stage brackets **~4–6 levels early** so campaign quest passive points never outrun the planner, and **blend every skill, support, and gear `level_interval` transition by 2–3 levels** (e.g., outgoing `[..., 23]` overlapping incoming `[20, ...]`) so both old and new highlights stay visible during swaps.
5. **Valid `Inventories` IDs Only**: Only use `Weapon1`, `Offhand1`, `Weapon2`, `Offhand2`, `Helm1`, `BodyArmour1`, `Gloves1`, `Boots1`, `Amulet1`, `Ring1`, `Ring2`, `Ring3`, `Belt1`, and `Flask1` (with optional `slot_x`, or document flasks/charms in `Belt1`). **Never** emit `Flask2` or `Charm1`–`Charm6`.
6. **Markup Safety**: Keep `<tag>{...}` braces balanced and **never** use bare `<` or `>` (such as `->`) outside `<tag>{...}` in `additional_text`.
7. **No Meta Gems in `skills`**: Omit `SkillGemMeta*` / `SkillGemAscendanyMeta*` and ascendancy-granted companion/meta skills (e.g. `Summon Squire`) from top-level `skills`; document their links in `additional_text` and `progression.md`.
8. **Single Shared Passive Tree Rule**: Keep one consistent, unified passive tree across progression—use additive progressive `level_interval` brackets for campaign leveling without respecs, and a single unified `[endgame_start, 100]` tree across all late-game budget/level tiers. Only split passive tree variants or use closed `[min, max]` respec ranges when there is a **big respec** (such as a major leveling pivot, keystone overhaul, or build-defining unique swap).
9. **Budget-First & Late-Game Budget + Level Progression**: Default builds to budget-viable gear unless the user explicitly specifies otherwise. Across late-game `inventory_slots` / `additional_text` notes and the accompanying `progression.md`, pair **budget tier and character level** at every endgame stage.

## 2. Skill & Support Verification (RePoE Fallback)

- Verify exact `BaseItemTypes` IDs (watching `/Gem/` vs `/Gems/`) in `poe2/data/raw/repoe/base_items.json`.
- When `poe2-query skill` lags a new patch, query `poe2/data/raw/repoe/{skills,skill_gems,base_items,keywords}.json` via targeted Python scripts (never read raw multi-MB JSONs directly into context) and evaluate RPN `allowed_types` / `excluded_types` against `active_skill.types`.

## 3. Mandatory Verification

Run strict validation and confirm **0 errors and 0 warnings**:

```powershell
uv run --project poe2/tools poe2-pob validate-build <file.build> --json --strict
```
