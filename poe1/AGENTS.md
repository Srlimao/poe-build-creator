---
title: PoE1 Build Creator Playbook
tags:
  - poe1
  - agents
  - build-creator
updated: 2026-12-24
---

# PoE1 Build Creator Playbook (`AGENTS.md`)

Use this playbook whenever designing, auditing, optimizing, or converting a Path of Exile 1 build.

## 1. Golden Rules

1. **Zero Guessing**: Never invent unique item lines, gem tags, passive node IDs, mod tiers, or DPS numbers from memory.
2. **Query First**: Use `uv run --project poe1/tools poe-query ... --json` for all lookups.
3. **Validate Mod Legality**: Every rare item you propose MUST pass `poe-query mod check-item` (valid base tags, `required_level <= ilvl`, max 3 prefixes + 3 suffixes, no duplicate mod groups).
4. **Verify Support Compatibility**: Every support gem MUST be verified against the active skill via `poe-query skill supports-for`.
5. **Verify Live Math**: Generate `pob.xml` with `poe-pob build-xml` and verify actual DPS/EHP via `poe-pob calc <file> --json` against PoB's real Lua calculation engine.
6. **Budget-First Default & Progression Structure**:
   - **Budget-First by Default**: Unless the user explicitly specifies a higher budget or chase-item focus, builds must run fine on a budget (accessible rares, cheap/optional uniques, no mandatory chase gear). Place expensive upgrades in higher late-game budget tiers.
   - **Single Shared Passive Tree Unless Big Respecs**: Keep one consistent passive tree across progression (growing additively with level or reusing the exact same `<Spec>` across late-game tiers). Only split into separate tree specs for **big respecs** (e.g., leveling-to-endgame pivot, CI / Low-Life / Crit / Keystone overhaul, Cluster Jewel restructuring, or build-defining unique swap).
   - **Late-Game Progression by Budget & Level**: Progress campaign/early stages by character level, and progress late-game stages (maps → pinnacle/uber) by **both budget and level** together.

---

## 2. 8-Step Build Creation Workflow

1. **Define Archetype & Targets**:
   - Pick active skill, damage vector (Hit, Crit, Impale, Ignite, Bleed, Poison, Minion, Totem/Trap/Mine), target content (`None`, `Boss`, `Pinnacle`, `Uber`), and budget tier (**default: budget / league-start viable** unless the user specifies otherwise).
   - Consult [PoB Engine Docs](engine/docs/README.md) for scaling mechanics (conversion order, ailment base damage, penetration vs exposure, reservation, triggers).
2. **Class, Ascendancy, Bandit & Pantheon**:
   - Inspect classes/ascendancies in [classes_ascendancies.json](data/processed/passives/classes_ascendancies.json) and query bandits/pantheons via `poe-query world pantheons` / `poe-query world bandits`.
3. **Skill Links & Aura Stack**:
   - Query active skill stats (`poe-query skill search "<skill>" --json`) and valid supports (`poe-query skill supports-for "<skill>" --json`).
   - Check trigger breakpoints or reservation limits in [08-skills-supports-and-triggers.md](engine/docs/08-skills-supports-and-triggers.md).
4. **Passive Tree, Clusters, Tattoos & Anoints**:
   - Find keystones/notables/masteries (`poe-query passive search "<query>" --json`).
   - Compute exact shortest travel paths (`poe-query passive path --from <id_or_name> --to <id_or_name> --json`).
   - Query cluster jewel enchants/notables (`poe-query cluster "<query>" --json`) and oil anoints (`poe-query crafting anoints "<notable>" --json`).
   - Keep **one shared passive tree** (additive points across progression) unless a **big respec** requires a separate tree spec.
5. **Build-Enabling Uniques & Optimal Bases**:
   - Query exact unique text & variants (`poe-query unique "<name>" --json`).
   - Pick optimal rare bases (`poe-query base "<query>" --slot <slot> --json`).
   - For the default budget baseline, prioritize affordable uniques and rare bases; keep expensive or chase uniques in higher late-game budget tiers.
6. **Legal Rare Affixes & Crafting Paths**:
   - Search valid mods for a base/ilvl (`poe-query mod search "<stat>" --base "<base>" --ilvl 84 --json`).
   - Validate the full mod list (`poe-query mod check-item --base "<base>" --ilvl 84 --mods "mod1;mod2;..." --json`).
   - Check Essence, Fossil, and Crafting Bench options (`poe-query crafting essences|fossils|bench "<query>" --json`).
7. **Flasks, Tinctures, Jewels & Boss Config**:
   - Query flask/tincture/jewel/abyss mod pools (`poe-query mod search ... --type flask|tincture|jewel`).
   - Select PoB boss preset (`poe-query world bosses --json`).
8. **Compile XML, Calculate Headlessly & Iterate**:
   - Copy `builds/poe1/_template/` to `builds/poe1/<slug>/`.
   - Write `config.json`, compile `pob.xml` (`poe-pob build-xml`), run `poe-pob calc pob.xml --json`.
   - Structure `progression.md` and multi-stage PoB loadouts with campaign stages by **level** and late-game stages by **budget + level**, reusing the same passive tree unless a big respec occurs.
   - Iterate until offensive/defensive benchmarks pass, then export `share-code.txt` (`poe-pob encode pob.xml`).

---

## 3. Offensive & Defensive Benchmark Checklist

| Metric | League-Start Target | Pinnacle / Uber Target |
| :--- | :--- | :--- |
| **Life + ES Pool** | >= 4,000 Life (or 5,500+ ES/Hybrid) | >= 5,000+ Life or strong mitigation + 4.5k+ |
| **Elemental Res** | 75% / 75% / 75% (+30% overcap ideal) | 75%+ (80–90% max res for Uber/T17) |
| **Chaos Res** | >= 0% to 35% | >= 75% |
| **Avoidance / Mitigation** | Armour/Evasion + 1 Guard Skill | Spell Suppression 100% or Block/Max-Res |
| **Phys Max Hit Taken** | >= 12,000 | >= 25,000+ |
| **Elemental Max Hit** | >= 25,000 | >= 50,000+ |
| **Recovery** | Leech / Regen / Life-on-hit | Net positive sustain under DoT |
| **Immunities** | Freeze/Chill + Corrupted Blood + Bleed | Elemental Ailments + Stun + CB |
| **Accuracy (Attacks)** | >= 98%–100% | 100% (or Resolute Technique / Hits Can't Be Evaded) |
| **Mana / Reservation** | Unreserved Mana >= 1.5x skill cost | Comfortable sustain under curses/no-regen |

---

## 4. CLI Quick Reference

```powershell
# Sync / rebuild local data & SQLite index
uv run --project poe1/tools poe-sync

# Items & Uniques
uv run --project poe1/tools poe-query unique "Mageblood" --json
uv run --project poe1/tools poe-query base "Body Armour" --min-level 75 --json

# Mods & Item Legality
uv run --project poe1/tools poe-query mod search "maximum Life" --base "Astral Plate" --ilvl 84 --json
uv run --project poe1/tools poe-query mod check-item --base "Vaal Regalia" --ilvl 84 --mods "+(80-89) to maximum Energy Shield;+(42-45)% to Fire Resistance" --json

# Skills & Support Compatibility
uv run --project poe1/tools poe-query skill search "Boneshatter" --json
uv run --project poe1/tools poe-query skill supports-for "Fireball" --json

# Passives, Pathing & Clusters
uv run --project poe1/tools poe-query passive search "Resolute Technique" --json
uv run --project poe1/tools poe-query passive path --from "Marauder" --to "Resolute Technique" --json
uv run --project poe1/tools poe-query cluster "Fire Damage" --json

# Crafting & World
uv run --project poe1/tools poe-query crafting anoints "Whispers of Doom" --json
uv run --project poe1/tools poe-query crafting bench "Life" --json
uv run --project poe1/tools poe-query world bosses --json

# PoB XML / Share-Code / Inspection / Headless Verification
# (list, inspect, calc, decode, encode accept .xml files, pob.txt, folders, local PoB build names, or pobb.in URLs)
uv run --project poe1/tools poe-pob list
uv run --project poe1/tools poe-pob inspect "boneshatter bleed" --json
uv run --project poe1/tools poe-pob build-xml builds/poe1/_smoke-test/config.json -o builds/poe1/_smoke-test/pob.xml
uv run --project poe1/tools poe-pob calc builds/poe1/_smoke-test/pob.xml --json
uv run --project poe1/tools poe-pob encode builds/poe1/_smoke-test/pob.xml
uv run --project poe1/tools poe-pob decode builds/poe1/_smoke-test/share-code.txt
```
