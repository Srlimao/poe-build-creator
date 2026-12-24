---
title: PoE2 In-Game Build Planner (.build) JSON Format Guide
tags:
  - poe2
  - build-planner
  - json
  - guide
updated: 2026-12-24
---

# PoE2 In-Game Build Planner (`.build`) JSON Format Guide

Path of Exile 2's in-game **Build Planner** reads `.build` files formatted as **Version 1 JSON** (not Path of Building XML). You can author, edit, or inspect `.build` files directly, load them in [Poe2Builder](https://poe2builder.com), and validate them with this vault's built-in tester.

---

## 1. Where to Put `.build` Files

- **Windows**: `C:\Users\<YourName>\Documents\My Games\Path of Exile 2\BuildPlanner\`
- **SteamOS / Linux**: `/home/deck/.local/share/Steam/steamapps/compatdata/2315204395/pfx/drive_c/users/steamuser/Documents/My Games/Path of Exile 2/BuildPlanner/`

Once placed in `BuildPlanner\`, PoE2's file watcher detects the `.build` file automatically and displays passive tree guidance, gem crafting highlights, and inventory slot hints in-game.

> [!NOTE] `.build` vs `pob.xml` / `share-code.txt`
> - Use **`*.build`** (JSON) for PoE2's in-game Build Planner and Poe2Builder.
> - Use **`pob.xml`** / **`share-code.txt`** for Path of Building 2 and `poe2-pob calc`.

---

## 2. Root JSON Schema

```json
{
  "name": "Build Name",
  "author": "Author Name",
  "description": "Short build summary.",
  "ascendancy": "Ranger1",
  "passives": [ ... ],
  "skills": [ ... ],
  "inventory_slots": [ ... ]
}
```

| Field | Type | Required | Notes |
| :--- | :--- | :---: | :--- |
| `name` | `string` | Yes | Display name in the Build Planner UI. |
| `author` | `string` | No | Optional creator credit. |
| `description` | `string` | No | Optional build overview text. |
| `ascendancy` | `string` | No | **Internal ID** (e.g. `"Ranger1"`), NOT the display name (`"Deadeye"`). |
| `passives` | `array` | No | Array of string IDs or `BuildPassive` objects. |
| `skills` | `array` | No | Array of skill ID strings or `BuildSkill` objects. |
| `inventory_slots` | `array` | No | Array of `BuildInventorySlot` objects. |

### Ascendancy Internal IDs

| Class | Base ID | Ascendancies (Internal ID → Name) |
| :--- | :--- | :--- |
| **Witch** | `Witch` | `Witch1` Infernalist, `Witch2` Blood Mage, `Witch3` Lich, `Witch3b` Abyssal Lich |
| **Ranger** | `Ranger` | `Ranger1` Deadeye, `Ranger3` Pathfinder |
| **Duelist** | `Duelist` | `Duelist1` Master at Arms, `Duelist2` Knight |
| **Shadow** | `Shadow` | `Shadow1` Assassin, `Shadow2` Infiltrator |
| **Warrior** | `Warrior` | `Warrior1` Titan, `Warrior2` Warbringer, `Warrior3` Smith of Kitava |
| **Sorceress** | `Sorceress` | `Sorceress1` Stormweaver, `Sorceress2` Chronomancer, `Sorceress3` Disciple of Varashta |
| **Huntress** | `Huntress` | `Huntress1` Amazon, `Huntress2` Spirit Walker, `Huntress3` Ritualist |
| **Mercenary** | `Mercenary` | `Mercenary1` Tactician, `Mercenary2` Witchhunter, `Mercenary3` Gemling Legionnaire |
| **Monk** | `Monk` | `Monk1` Martial Artist, `Monk2` Invoker, `Monk3` Acolyte of Chayula |
| **Druid** | `Druid` | `Druid1` Oracle, `Druid2` Shaman |

---

## 3. `passives` & Level Progression Rules

Each entry in `passives` is either a `PassiveSkills` string `id` (from [poe2/data/raw/ggg_tree/data.json](../poe2/data/raw/ggg_tree/data.json)) or an object:

```json
{
  "id": "attributes36",
  "level_interval": [1, 22],
  "weapon_set": 0,
  "additional_text": "<m>{<red>{Strength +5 is recommended}}"
}
```

- **`id`** *(required)*: String ID from `PassiveSkills` (e.g. `"projectiles15"`, `"AscendancyRanger1Notable3"`). Never use numeric PoB hashes (like `"50459"`), and **exclude** class start (`"ranger596"`), ascendancy start (`"AscendancyRanger1Start"`), and unallocatable `isMastery` / `isProxy` / `isOnlyImage` nodes.
- **`level_interval`** *(optional)*: `[min, max]` (e.g. `[1, 22]`) or a single `uint` (treated as `[N, 100]`).
- **`weapon_set`** *(optional)*: `0` (global), `1` (Weapon Set I), or `2` (Weapon Set II).
- **`additional_text`** *(optional)*: Hover tooltip shown in-game (use on generic `Attribute` highway nodes to specify `+5 Strength`, `+5 Intelligence`, or `+5 Dexterity`).

> [!IMPORTANT] Always Use Non-Duplicated Progressive `level_interval` Ranges
> In PoE2's in-game Build Planner, each passive node ID should appear **once** with an open-ended progressive interval (`[1, 100]`, `[23, 100]`, `[41, 100]`, `[66, 100]`). Do **not** repeat the same passive node ID across multiple disjoint brackets (`[1, 22]` and `[23, 40]`), because duplicate node entries can overwrite earlier brackets in-game and hide early passive highlights.
>
> - `[1, 100]`: Stage 1 nodes (connected to start; active for all levels 1–100)
> - `[16, 100]`: Stage 2 nodes (opened ~4–6 levels early for quest skill points)
> - `[34, 100]`: Stage 3 nodes (opened ~4–6 levels early for quest skill points)
> - `[56, 100]`: Stage 4 nodes (opened ~4–6 levels early for quest skill points)
> - Only use a closed `[min, max]` range (e.g. `[1, 35]`) for a node that you intend to **respec out of** at level `max + 1`.
> - **Keep the passive tree shared/unified across progression**: use additive progressive intervals for campaign leveling and a single unified endgame tree across all late-game tiers unless there is a **big respec** (only then use closed `[min, max]` ranges or a separate endgame tree variant).
> - **Always blend skill, support, and gear transitions by 2–3 levels** (e.g., outgoing `[..., 23]` overlapping incoming `[20, ...]`) so both old and new items/gems stay visible during swaps.

---

## 4. `skills` & `support_skills`

Each entry in `skills` uses exact `BaseItemTypes` metadata IDs from [poe2/data/raw/repoe/base_items.json](../poe2/data/raw/repoe/base_items.json) (watch `/Gem/` vs `/Gems/` — e.g. `SkillGemLightningArrow` is under `Gems/`, while `SkillGemLightningRod` is under `Gem/`):

```json
{
  "id": "Metadata/Items/Gems/SkillGemLightningArrow",
  "level_interval": [1, 100],
  "additional_text": "<yellow>{Main Clear & Rod Detonator}",
  "support_skills": [
    { "id": "Metadata/Items/Gems/SupportGemPrimalArmament", "level_interval": [1, 22] },
    { "id": "Metadata/Items/Gems/SupportGemPrimalArmamentTwo", "level_interval": [23, 100] }
  ]
}
```

- **Meta gems are not supported** by the Build Planner (`SkillGemMeta*` / `SkillGemAscendanyMeta*` — omit them from `skills` and mention them in `additional_text` on the socketed skill instead).
- `support_skills` accepts either bare ID strings or `{ "id", "level_interval", "additional_text" }` objects.

---

## 5. `inventory_slots`

Valid `inventory_id` values (PoE2 `Inventories` table):
- Weapons & Offhands: `Weapon1`, `Offhand1`, `Weapon2`, `Offhand2`
- Armour: `Helm1`, `BodyArmour1`, `Gloves1`, `Boots1`
- Jewellery & Belt: `Amulet1`, `Ring1`, `Ring2`, `Ring3`, `Belt1`
- Flasks & Charms: `Flask1` (pinpoint individual flasks/charms with optional `slot_x`, or document them in `Belt1` — never use `Flask2` or `Charm1`–`Charm6`)

Optional fields: `level_interval`, `unique_name` (exact name from `Words` / `uniques.json`, e.g. `"Headhunter"`), and `additional_text` (rare base + stat priority list).

Default builds should target **budget-viable gear** unless a higher budget is specified, and late-game gear progression in `inventory_slots` / `additional_text` (and accompanying `progression.md`) should pair **budget tier and character level** at each endgame stage.

---

## 6. Official Markup Syntax

`additional_text` supports PoE2's inline markup:
- **Font styles & sizes**: `<r>{...}` (regular), `<b>{...}` (bold), `<i>{...}` (italic), `<u>{...}` (underline), `<s>{...}` (small), `<m>{...}` (medium), `<l>{...}` (large)
- **Colours**: `<red>{...}`, `<orange>{...}`, `<yellow>{...}`, `<green>{...}`, `<blue>{...}`, `<indigo>{...}`, `<violet>{...}`, `<black>{...}`, `<white>{...}`, `<grey>{...}`, `<bronze>{...}`, `<silver>{...}`, `<gold>{...}`, `<rgb(255, 255, 255)>{...}`
- Avoid bare `<` or `>` (such as `->`) outside `<tag>{...}` markup in `additional_text`.

---

## 7. Validating & Testing a `.build` File

Run the vault's `.build` JSON validator before copying a file to `BuildPlanner\`:

```powershell
# Human-readable validation report
uv run --project poe2/tools poe2-pob validate-build builds/poe2/deadeye-lightning-arrow/deadeye-lightning-arrow.build

# Strict JSON output (fails on errors or warnings)
uv run --project poe2/tools poe2-pob validate-build builds/poe2/deadeye-lightning-arrow/deadeye-lightning-arrow.build --json --strict

# Convert a .build file into multi-stage PoB2 XML (<Spec>, <SkillSet>, <ItemSet>, <Notes>) + share code
uv run --project poe2/tools poe2-pob build-to-pob builds/poe2/knight-blood-cyclone/knight-blood-cyclone.build -o builds/poe2/knight-blood-cyclone/pob.xml --share-code builds/poe2/knight-blood-cyclone/share-code.txt --json

# Run the automated pytest suite (includes .build validator tests)
uv run --project poe2/tools pytest poe2/tools/tests -v
```

The validator checks:
1. JSON syntax (rejects PoB XML mistakenly saved as `.build`) and root fields.
2. Valid `ascendancy` internal ID (flags display names like `"Deadeye"` → `"Ranger1"`).
3. Valid `PassiveSkills` string IDs, no start nodes, balanced markup braces, and **graph connectivity at every character level `1..100`** plus per-interval snapshot warnings.
4. Valid `BaseItemTypes` gem/support IDs, rejecting unsupported Meta gems and active gems placed inside `support_skills`.
5. Valid `inventory_id` names and `unique_name` lookups.

---

## 8. Minimal Valid Example

```json
{
  "name": "Starter Electric Ranger",
  "author": "PoeBuildCreator",
  "ascendancy": "Ranger1",
  "passives": [
    { "id": "projectiles15", "level_interval": [1, 100] },
    { "id": "projectiles22", "level_interval": [1, 100] },
    { "id": "AscendancyRanger1Small3", "level_interval": [20, 100] },
    { "id": "AscendancyRanger1Notable3", "level_interval": [20, 100] }
  ],
  "skills": [
    {
      "id": "Metadata/Items/Gems/SkillGemLightningArrow",
      "level_interval": [1, 100],
      "support_skills": [
        { "id": "Metadata/Items/Gems/SupportGemPrimalArmament", "level_interval": [1, 100] }
      ]
    }
  ],
  "inventory_slots": [
    {
      "inventory_id": "Weapon1",
      "level_interval": [1, 100],
      "additional_text": "<yellow>{Gemini Bow}\n\n<grey>{1. Physical + Flat Lightning\n2. Attack Speed\n3. +Projectile Skills}"
    }
  ]
}
```
