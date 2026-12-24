---
title: PoE2 Build Creator Playbook
tags:
  - poe2
  - agents
  - build-creator
updated: 2026-12-24
---

# PoE2 Build Creator Playbook (`AGENTS.md`)

Use this playbook whenever designing, auditing, optimizing, or converting a Path of Exile 2 build.

## 1. Golden Rules

1. **Zero Guessing**: Never invent unique item lines, gem tags, passive node IDs, mod tiers, or DPS numbers from memory.
2. **Query First**: Use `uv run --project poe2/tools poe2-query ... --json` for all lookups.
   - When `poe2-query skill` lags a newly released patch, query `poe2/data/raw/repoe/{skills,skill_gems,base_items,keywords}.json` via targeted Python scripts (never read raw multi-MB JSONs directly into context).
3. **Validate Mod Legality**: Every rare item you propose MUST pass `poe2-query mod check-item` (valid base tags, `required_level <= ilvl`, max 3P/3S on gear, 2P/2S on jewels, 1P/1S on flasks/charms, no duplicate mod groups).
   - For **jewels**, always verify base weight tags (`strjewel` Ruby vs `dexjewel` Emerald vs `intjewel` Sapphire) in `mods.data_json` before recommending affixes (e.g., `increased Accuracy Rating` rolls on Emerald, not Ruby).
   - For **1.0.0 Bloodmarked (`of Blood`) affixes**, also check `poe2/engine/pob-src/src/Data/ModBloodmarked.lua` when legacy `mods` searches come up empty.
4. **Verify Support Compatibility**: Every support gem MUST be verified against the active skill via `poe2-query skill supports-for` (respecting support tiers `I`/`II`/`III` and PoE2 `SkillType` rules).
   - When a support grants a **secondary triggered skill** (e.g., `Sevira's Devotion` → `TriggeredBloodNovaPlayer`), verify support compatibility against **both** the parent active skill and the granted skill's `types`.
5. **Verify Live Math & 1.0.0 Deltas**: Generate `pob.xml` (`<PathOfBuilding2>`) with `poe2-pob build-xml` and verify actual DPS/EHP/Spirit via `poe2-pob calc <file> --json` against PoB2's real Lua calculation engine (`0.27.0-1_0`). Always cross-check **1.0.0** changes via `poe2-query patch`, `poe2-query patch audit-build <file> --json`, and [1.0.0 Mechanics Delta](patch-notes/1.0.0-mechanics-delta.md), and account for **conditional combat states vs hideout tooltips** (e.g. `Surrounded` debuffs such as `Frantic Fighter`'s `-30%` Accuracy, `Stone of Lazhwar` Block, `Couture of Crimson` Overflow Life).
6. **Validate `.build` JSON (In-Game Build Planner)**: Whenever creating or editing a PoE2 `.build` file, follow [PoE2 Build Planner Format](../docs/poe2-build-planner-format.md) and `.agents/skills/poe2-build-planner/SKILL.md`:
   - Exclude `isMastery`, `isProxy`, `isOnlyImage`, start nodes, and `"root"` from both `passives` and pathfinding adjacency.
   - Use only valid `Inventories` IDs (`Weapon1`, `Offhand1`, `Weapon2`, `Offhand2`, `Helm1`, `BodyArmour1`, `Gloves1`, `Boots1`, `Amulet1`, `Ring1`–`Ring3`, `Belt1`, `Flask1`—never `Flask2` or `Charm1`–`Charm6`).
   - Avoid bare `<` or `>` (like `->`) outside `<tag>{...}` markup in `additional_text`.
   - Open passive stage brackets ~4–6 levels early (for quest passive points), keep **one unified passive tree** across progression unless there is a **big respec**, and **blend every skill, support, and gear transition by 2–3 levels** (overlapping outgoing/incoming `level_interval` ranges).
   - Validate strictly (`0` errors, `0` warnings) with `uv run --project poe2/tools poe2-pob validate-build <file.build> --json --strict`.
7. **Budget-First Default & Progression Structure**:
   - **Budget-First by Default**: Unless the user explicitly specifies a higher budget or chase-item focus, builds must run fine on a budget (accessible rares, cheap/optional uniques, no mandatory chase gear; verify live affordability via `poe2-pob trade-search` / `trade-rates` when pricing league builds). Place expensive upgrades in higher late-game budget tiers.
   - **Single Shared Passive Tree Unless Big Respecs**: Keep one consistent, unified passive tree across progression (`pob.xml` `<Spec>` trees, `progression.md`, and `.build` files)—growing additively with level or reusing the exact same tree across late-game tiers. Only split into separate tree specs or closed respec intervals for **big respecs** (e.g., leveling pivot, Giant's Blood / CI / Crit / Keystone overhaul, or build-defining unique swap).
   - **Late-Game Progression by Budget & Level**: Progress campaign/early stages by character level, and progress late-game stages (maps → pinnacle/uber) by **both budget and level** together.

---

## 2. 8-Step Build Creation Workflow

1. **Define Archetype & Targets**:
   - Pick active skill, damage vector (Hit, Crit, Ignite, Bleed, Poison, Minion, Slam, Crossbow), target content (`None`, `Boss`, `Pinnacle`, `Uber`), and budget tier (**default: budget-viable** unless the user explicitly specifies otherwise).
   - Consult [PoB2 Engine Docs](engine/docs/README.md) for PoE2 mechanics (single-step conversion without double-dipping, penetration floor at 0%, `ArmourRatio = 10`, Chaos 2x vs ES).
2. **Class, Ascendancy & Campaign Quest Rewards**:
   - Inspect classes/ascendancies in `poe2/data/processed/passives/classes_ascendancies.json` and query permanent Quest Rewards via `poe2-query world quests --json`.
3. **Skill Links & Spirit Budget**:
   - Query active skill stats & `statSets` (`poe2-query skill search "<skill>" --json`) and valid supports (`poe2-query skill supports-for "<skill>" --json`).
   - Verify Spirit costs of Persistent Buffs, Heralds, Minions, and Meta skills against total Spirit (`Sceptre` / `Solar Amulet` / Body Armour / Quest rewards).
4. **Passive Tree & Liquid Emotion Anoints**:
   - Find keystones/notables (`poe2-query passive search "<query>" --json`).
   - Compute exact shortest travel paths (`poe2-query passive path --from "<class_or_node>" --to "<node>" --json`).
   - Query Liquid Emotion anoints (`poe2-query crafting anoints "<notable>" --json` and `poe2-query crafting emotions`).
   - Keep **one shared passive tree** across progression unless a **big respec** (e.g., leveling pivot, Giant's Blood / CI / Crit / Keystone or build-defining unique overhaul) requires a separate tree spec.
5. **Build-Enabling Uniques, Optimal Bases & Socket Augments**:
   - Query exact unique text & variants (`poe2-query unique "<name>" --json`).
   - Pick optimal rare bases (`poe2-query base "<query>" --slot <slot> --json`).
   - Select Runes & Soul Cores for item sockets (`poe2-query crafting augments "<query>" --json`).
   - Default to affordable uniques, runes, and rare bases (checking live prices with `poe2-pob trade-search` when applicable) and move expensive chase uniques into higher late-game budget tiers.
6. **Legal Rare Affixes & Essence Crafting**:
   - Search valid mods for a base/ilvl (`poe2-query mod search "<stat>" --base "<base>" --ilvl 82 --json`).
   - Validate the full mod list (`poe2-query mod check-item --base "<base>" --ilvl 82 --mods "mod1;mod2;..." --json`).
   - Check Essence targets (`poe2-query crafting essences "<query>" --json`).
7. **Flasks, Charms, Jewels & Boss Config**:
   - Query flask/charm/jewel mod pools (`poe2-query mod search ... --type flask|charm|jewel`).
   - Select PoB2 boss preset (`poe2-query world bosses --json`).
8. **Compile XML, Calculate Headlessly & Iterate**:
   - Copy `builds/poe2/_template/` to `builds/poe2/<slug>/`.
   - Write `config.json`, compile `pob.xml` (`poe2-pob build-xml`), run `poe2-pob calc pob.xml --json`.
   - Structure `progression.md`, multi-stage PoB2 loadouts, and `.build` files with campaign stages by **level** and late-game stages by **budget + level**, keeping the passive tree unified unless there is a big respec.
   - Iterate until offensive/defensive/Spirit benchmarks pass, then export `share-code.txt` (`poe2-pob encode pob.xml`).

---

## 3. Offensive & Defensive Benchmark Checklist

| Metric | Campaign / Early Endgame | Pinnacle / Uber Target |
| :--- | :--- | :--- |
| **Life + ES Pool** | >= 2,200 Life (or 3,500+ ES/Hybrid) | >= 3,500+ Life or 6,000+ ES / strong mitigation |
| **Elemental Res** | 75% / 75% / 75% | 75%+ (+25% overcap ideal) |
| **Chaos Res** | >= 0% to 35% | >= 75% (critical: Chaos deals 2x vs ES) |
| **Mitigation / Avoidance** | Armour (`ArmourRatio = 10`) / Evasion / Block | High Armour + Phys-taken/Ele-Armour, Deflection, or Block |
| **Spirit Budget** | `SpiritUnreserved >= 0` | All persistent buffs / minions comfortably reserved |
| **Accuracy (Attacks)** | >= 95%–100% (watch distance falloff) | 100% (or Resolute Technique) |
| **Charms & Ailments** | Freeze/Stun/Bleed Charm coverage (up to 6 Charm slots in 1.0.0) | Full Freeze/Stun/Shock/Bleed mitigation (up to 6 Charm slots in 1.0.0) |

---

## 4. CLI Quick Reference

```powershell
# Sync / rebuild local data & SQLite index
# (--check-sources checks PoB2 GitHub, GGG skilltree-export, RePoE2, Trade2 API, engine snapshot)
# (--snapshot-engine saves a slim ~60MB verified headless PoB2 damage engine snapshot under poe2/engine/snapshots/)
# (--no-pob extracts bases/mods/skills/uniques/passives purely from RePoE2 + GGG skilltree-export)
uv run --project poe2/tools poe2-sync --check-sources
uv run --project poe2/tools poe2-sync --snapshot-engine

# Items, Uniques & Socket Augments
uv run --project poe2/tools poe2-query unique "Kaom's Heart" --json
uv run --project poe2/tools poe2-query base "Massive Greathammer" --json
uv run --project poe2/tools poe2-query crafting augments "Soul Core" --json

# Mods & Item Legality
uv run --project poe2/tools poe2-query mod search "maximum Life" --base "Conqueror Plate" --ilvl 82 --json
uv run --project poe2/tools poe2-query mod check-item --base "Conqueror Plate" --ilvl 82 --mods "+(175-189) to maximum Life;+(41-45)% to Fire Resistance" --json

# Skills & Support Compatibility
uv run --project poe2/tools poe2-query skill search "Rolling Slam" --json
uv run --project poe2/tools poe2-query skill supports-for "Rolling Slam" --json

# Passives, Pathing & Emotion Anoints
uv run --project poe2/tools poe2-query passive search "Resolute Technique" --json
uv run --project poe2/tools poe2-query passive path --from "Warrior" --to "Resolute Technique" --json
uv run --project poe2/tools poe2-query crafting anoints "Fast Acting Toxins" --json

# Crafting & World
uv run --project poe2/tools poe2-query crafting essences "Physical" --json
uv run --project poe2/tools poe2-query world quests --json
uv run --project poe2/tools poe2-query world bosses --json

# Patch 1.0.0 Notes & Build Audits
uv run --project poe2/tools poe2-query patch summary --json
uv run --project poe2/tools poe2-query patch search "Corrupted Blood" --json
uv run --project poe2/tools poe2-query patch entity "Alpha's Howl" --json
uv run --project poe2/tools poe2-query patch section "Warbringer" --json
uv run --project poe2/tools poe2-query patch audit-build builds/poe2/tactician-passive-aurabot/config.json --json

# PoB2 XML / Share-Code / Inspection / Headless Verification
uv run --project poe2/tools poe2-pob list
uv run --project poe2/tools poe2-pob inspect builds/poe2/_smoke-test/pob.xml --json
uv run --project poe2/tools poe2-pob build-xml builds/poe2/_smoke-test/config.json -o builds/poe2/_smoke-test/pob.xml
uv run --project poe2/tools poe2-pob calc builds/poe2/_smoke-test/pob.xml --json
uv run --project poe2/tools poe2-pob calc builds/poe2/_smoke-test/pob.xml --engine snapshot --json
uv run --project poe2/tools poe2-pob engine-list
uv run --project poe2/tools poe2-pob engine-snapshot
uv run --project poe2/tools poe2-pob encode builds/poe2/_smoke-test/pob.xml
uv run --project poe2/tools poe2-pob validate-build builds/poe2/deadeye-lightning-arrow/deadeye-lightning-arrow.build --json

# PoB2 OAuth API Character Pull (reuses PoB2 Settings.xml or caches PKCE OAuth tokens)
uv run --project poe2/tools poe2-pob api-auth --status
uv run --project poe2/tools poe2-pob api-auth
uv run --project poe2/tools poe2-pob api-chars --json
uv run --project poe2/tools poe2-pob api-pull "MyCharacterName" --calc --json
uv run --project poe2/tools poe2-pob api-pull --all --calc

# PoE2 Trade2 Search & PoB2 Upgrade Finder
uv run --project poe2/tools poe2-pob trade-leagues --json
uv run --project poe2/tools poe2-pob trade-stats "maximum life" --json
uv run --project poe2/tools poe2-pob trade-rates --league "Standard" --json
uv run --project poe2/tools poe2-pob trade-upgrade builds/poe2/_smoke-test/pob.xml --slot "Ring 1" --query-only --json
uv run --project poe2/tools poe2-pob trade-search --league "Standard" --name "Kaom's Heart" --build builds/poe2/_smoke-test/pob.xml --slot "Body Armour"

# Local / LAN PoE2 Gear Mentor Dashboard
uv run --project poe2/tools poe2-pob mentor
uv run --project poe2/tools poe2-pob mentor --lan --character "WillSwords" --league "Conquerors of Wraeclast" --autostart

# Ad-hoc Python & Headless PoB2 Tips (Windows PowerShell 5.1)
# - Always pipe Python via single-quoted here-string: @' ... '@ | uv run --project poe2/tools python -
# - Live Knight companion gear lives at character["squire"] in PoE2ApiClient.get_character(...)
# - import_character_json(raw) returns a dict containing XML; calculate_build(xml_text) takes no main_skill kwarg
```

---

## 5. PoE2 1.0 & Major Patch Updates

When **1.0** or a major patch drops:
1. Run `uv run --project poe2/tools poe2-sync --check-sources` to inspect upstream status across PoB2, GGG `poe2-skilltree-export`, RePoE2, Trade2 API, and your saved engine snapshot.
2. Run `uv run --project poe2/tools poe2-sync --snapshot-engine` (or `--no-pob` if PoB2 is lagging behind RePoE2 / GGG's tree JSON).
3. Run `uv run --project poe2/tools poe2-sync --audit` to detect new tree versions, new classes/ascendancies, new `Data/Mod*.lua` or `Data/Skills/*.lua` files, and >5 MB JSONs.
3. Follow [1.0-upgrade-checklist.md](1.0-upgrade-checklist.md) and finish with `uv run --project poe2/tools pytest poe2/tools/tests -v`.
