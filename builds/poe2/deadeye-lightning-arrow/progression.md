---
title: Deadeye Lightning Arrow — Level Progression (PoE2 1.0)
tags:
  - poe2
  - ranger
  - deadeye
  - leveling
  - progression
  - lightning-arrow
updated: 2026-12-12
---

# Deadeye Lightning Arrow — Level Progression Guide (PoE2 1.0)

This guide tracks every stage from **Act 1 Level 1** to **Level 90+ Endgame**. [deadeye-lightning-arrow.build](deadeye-lightning-arrow.build) uses **PoE2's official In-Game Build Planner JSON format** with non-duplicated progressive `level_interval` ranges (`[1, 100]`, `[23, 100]`, `[41, 100]`, `[66, 100]` for passives, plus staged skills, supports, and inventory slots — place it in `Documents\My Games\Path of Exile 2\BuildPlanner\` or open it in `Poe2Builder`). All 4 passive tree & ascendancy stages are also embedded in [pob.xml](pob.xml) via the PoB2 **Tree Spec** dropdown.

---

## 1. Passive Tree & Ascendancy Stages

| Stage | Level | Key Milestones | Points |
| :--- | :---: | :--- | :---: |
| **1. Act 1–2** | 1–22 | Start Ranger → `Honed Instincts` (+10% Proj Speed, +6% AS) → `Eagle Eye` & `Blur` (+4% MS, +20% EV) → `Catlike Agility` (+25% EV, +40% EV after Dodge Roll) → `Clean Shot` (+15% Pierce, +15% Proj Dmg) → `Siphon` (2% Mana on Kill, +25% Mana Leech). **1st Ascendancy**: `Gathering Winds` (Gain Tailwind on Skill use). | 18 + 2 Asc |
| **2. Act 3** | 23–40 | Path to `Master Fletching` (+20% Quiver bonuses) → `General Electric` (+40% Shock Chance, +5% Lightning AS) → `Spreading Shocks` (50% AoE Shock spread) → `Thunderstruck` (+50% Electrocute vs Shocked / +50% Shock vs Electrocuted) → `Essence of the Storm` (+5% Extra Lightning, +30% Shock Chance). **2nd Ascendancy**: `Projectile Proximity Specialisation`. | 49 + 4 Asc |
| **3. Act 4–6** | 41–68 | Grab `Surging Currents` (15% Lightning Pen) → `Feathered Fletching` (Projectile Speed scales Bow Damage!) → `Wrapped Quiver` (+20% Quiver bonuses) → `Enhanced Reflexes` (+20% EV, +5% EV as Deflection, +8% Dex) → `The Wild Cat` (+12% EV as Deflection, +40% EV while moving) → `Escape Velocity` & `Agile Succession`. **3rd Ascendancy**: `Endless Munitions` (+1 Projectile). | 83 + 6 Asc |
| **4. Endgame** | 69–90+ | Pick up `Coming Calamity` (+40% Lightning Dmg with `Herald of Thunder`) → `Electrocution` (Electrocuted enemies take 20% increased Damage) → `Primal Sundering` (12% Ele Pen) → `Catalysis` (+20% Ele Attack Dmg, 5% Phys taken as Ele) → `Staunch Deflection` & `Enduring Deflection` (+3% Prevented from Deflected Hits). **4th Ascendancy**: `Called Shots` (Auto-applies `Voltaic Mark`). | 107 + 8 Asc |

### Attribute Travel-Node Rule (Important!)
PoE2 highway **Attribute** nodes let you choose `+5 Strength`, `+5 Dexterity`, or `+5 Intelligence`.
- Allocate enough **Strength** (to ~100 total) for Red supports (`Elemental Armament II`, `Efficiency II`, `Cannibalism II`, `Vitality II`) and **Intelligence** (to ~100 total) for Blue supports (`Concentrated Area`, `Magnified Area II`, `Mark of Siphoning II`, `Clarity II`).
- Put all remaining Attribute travel nodes into **Dexterity** (target 200+ Dex for Lv 20 Bow skills & `Corsair Coat`).

### Amulet Distilled/Liquid Emotion Anoint
- **Recommended Endgame Anoint**: **`Lightning Rod`** (`30% chance for Lightning Damage with Hits to be Lucky`) — saves 12 travel points on the passive tree while giving massive average lightning hit scaling.
- **Budget Campaign Anoint**: **`Wrapped Quiver`** or **`Echoing Thunder`** until you farm endgame emotions.

---

## 2. Level-by-Level Skill & Support Unlocks

### Act 1 (Levels 1–16)
- **Lv 1 (Tier 1)**:
  - **`Lightning Arrow`**: `Rapid Attacks I` + `Elemental Armament I` (or `Pierce I` early until `Clean Shot` is allocated).
  - **`Lightning Rod`**: `Multishot I` + `Concentrated Area` (place 3–6 rods under bosses/rares, then spam `Lightning Arrow` to detonate them rapidly).
- **Lv 6 (Tier 3)**:
  - **`Stormcaller Arrow`** *(optional leveling bridge)*: Great for early Act 1–2 bosses before `Electrocuting Arrow` unlocks; embeds an arrow that calls a Lightning Bolt after 1.5s with high Shock chance.
- **Lv 11 (Act 1 — King In The Mists, Freythorn: `+30 Spirit`)**:
  - Enable **`Herald of Thunder`** (`30 Spirit`, Tier 4) linked with `Elemental Armament I` + `Magnified Area I`!
- **Lv 14 (Tier 5)**:
  - **`Electrocuting Arrow`**: Swap in for bosses (`Neural Overload` + `Rapid Attacks I`) to build Electrocute and gain **+20% Damage as Extra Lightning Damage** against attached targets (1.0.0 buff).
  - **`Barrage`**: Use before firing `Lightning Rod` on bosses to lay down multiple rod waves at once.

### Act 2 (Levels 17–30)
- **Act 2 Trial (1st Ascendancy)**: Take **`Gathering Winds`** for permanent **Tailwind** while attacking/moving.
- **Lv 22 (Tier 7)**:
  - **`Voltaic Mark`**: Self-cast on bosses/tanky rares until you unlock `Called Shots` at 4th Ascendancy. Link `Mark of Siphoning I` (`[22, 40]`) + `Prolonged Duration I` (`[22, 35]`).
- **Lv 26 (Tier 8)**:
  - **`Combat Frenzy`** (`30 Spirit`): Needs **60 total Spirit** (`+30` from Act 1 + `+30` Spirit chest/amulet, or wait until Act 3 Ignagduk). Grants Frenzy Charges whenever you **Electrocute** an enemy, supercharging `Barrage` repeats!
- **Wind Dancer** (`30 Spirit`, Tier 4): Run `Herald of Thunder` + `Wind Dancer` as soon as you hit 60 Spirit (swap `Combat Frenzy` in once you reach 90+ Spirit).

### Act 3 (Levels 31–45)
- **Lv 36 (Act 3 — Ignagduk, Azak Bog: `+30 Spirit` → 60 Base Spirit)**:
  - With a `+30+` Spirit `Solar Amulet` or Body Armour, run **`Herald of Thunder` + `Wind Dancer` + `Combat Frenzy`** simultaneously (`90 Spirit`).
- **Act 3 Trial (2nd Ascendancy)**: Take **`Projectile Proximity Specialisation`**.
- **Support Upgrades (Tier 2–3)**:
  - `Lightning Arrow`: `Elemental Armament II` + `Rapid Attacks II` + `Lightning Attunement` + `Innervate` + `Lightning Penetration` *(optional clear swap: use `Chain II` instead of `Lightning Penetration` in low-res maps)*.
  - `Lightning Rod`: `Multishot II` + `Concentrated Area` + `Elemental Armament II` + `Lightning Attunement` + `Lightning Penetration`.

### Act 4–6 & Early Maps (Levels 46–75)
- **Act 5 (Lythara, Kriar Village: `+40 Spirit` → 100 Base Spirit)**:
  - Base Spirit hits **100**! Upgrade `Combat Frenzy` with `Charge Profusion II`, `Wind Dancer` with `Clarity II` + `Precision II`, and `Herald of Thunder` with `Lightning Exposure` (`-30%` Lightning Res in 1.0.0).
- **3rd Ascendancy**: **`Endless Munitions`** (`+1` additional Projectile on every bow attack — doubles single-target `Lightning Rod` placement speed and boosts `Lightning Arrow` screen coverage).
- **4th Ascendancy**: **`Called Shots`** — socket `Voltaic Mark` + `Mark of Siphoning II` + `Prolonged Duration II` + `Eternal Mark` (plus `Magnified Area II` when socketed inside `Called Shots`, which grants AoE tags) to automate marking during mapping and bossing.

---

## 3. Campaign Quest Rewards Checklist

1. **Act 1**: Beira (`+10% Cold Res`), King In The Mists (`+30 Spirit`), Candlemass (`+20 Life`), Crowbell (`+2 Weapon Set Points`), Una's Lute (`+2 Weapon Set Points`).
2. **Act 2**: Kabala & The Final Letter (`+4 Weapon Set Points`), Sisters of Garukhan (`+10% Lightning Res`), Medallion (`+1 Charm Slot` + Charm Charges/Duration).
3. **Act 3**: Blackjaw (`+10% Fire Res`), Ignagduk (`+30 Spirit`), Mighty Silverfist & Blood Sacrifice (`+4 Weapon Set Points`).
4. **Act 4**: Tribal Medicine (pick `Gain Deflection Rating equal to 12% of Evasion Rating`), Tawhoa's/Tasalio's Tests (`+5% Lightning/Cold Res` or `+5 Dex/Int`).
5. **Act 5–6 (1.0.0)**: Lythara (`+40 Spirit`), Molten Shrine (`5% increased maximum Life`), Oswin & Abominable Yeti (`+4 Weapon Set Points`). *(Note: Interludes and Qimah's Seven Pillars were removed in 1.0.0.)*

---

## 4. Gear, Bases & Rune Progression

### Bow Priority (Upgrade Every 10–15 Levels!)
1. **Campaign**: Any high-Physical or flat-Lightning rare Bow (`Shortbow` / `Heavy Bow` / `Cavalry Bow`). Socket **Storm Runes** (`Adds 1 to 30 Lightning Damage` with Greater Storm Rune) or **Iron Runes** (`18% increased Physical Damage` with Greater Iron Rune) — whichever gives more tooltip DPS on your current bow.
2. **Endgame (`ilvl 82`)**: **`Gemini Bow`** (`+50% Surpassing chance to fire an additional Arrow`).
   - **Prefixes**: `% increased Physical Damage` + `Adds Physical Damage` + `Adds Lightning Damage`.
   - **Suffixes**: `% increased Attack Speed` + `+4 to Level of all Projectile Skills` + `Gain Mana per enemy killed` (or Crit Chance if transitioning to Crit).

### Quiver Priority
- **`Volant Quiver`** (`(20-30)% increased Arrow Speed`) while leveling → **`Primed Quiver`** (`(7-10)% increased Attack Speed`) at Endgame.
- **Must-Have Mods**: `% increased Damage with Bow Skills`, `Adds Lightning damage to Attacks`, **`% increased Projectile Speed`** (scales Bow Damage 1:1 once you take `Feathered Fletching`!), `% increased Attack Speed`, `+1 to Level of all Projectile Skills`, and `+Dexterity`.

### Armour, Jewellery & Charms
- **Body Armour**: **`Corsair Coat`** (`5% increased Movement Speed` implicit) with `+maximum Life`, `% increased Evasion Rating`, **`+50+ Spirit`**, `Deflection Rating`, and Resistances.
- **Helmet / Gloves / Boots**: Pure Evasion (`Freebooter Cap`, `Polished Bracers`, `Drakeskin Boots`) with `35% Movement Speed` on Boots, `15% Attack Speed` + `Adds Lightning Damage` on Gloves, and capped Fire/Cold/Lightning/Chaos Res. Use **Greater Desert/Glacial/Storm Runes** in armour sockets to fix resists early, then **Greater Iron Runes** (`18% increased Evasion`) once capped.
- **Amulet**: **`Solar Amulet`** (`+15 Spirit` implicit) with `+Spirit`, `+maximum Life`, `+3 to Level of all Projectile Skills`, and All Elemental Resistances.
- **Rings**: **`Topaz Ring` / `Ruby Ring`** with `Adds Lightning damage to Attacks`, `+maximum Life`, `Leech Physical Attack Damage as Mana`, and Resistances.
- **Belt & Charms**: **`Fine Belt`** (`Has 3 Charm Slots` + Flask charges/sec). In **1.0.0**, you can equip up to **6 Charm Slots** total — prioritize **Thawing Charm** (Freeze), **Staunching Charm** (Bleed), **Stone Charm** (Stun), and **Grounding Charm** (Shock).

---

## 5. Combat Rotation

- **Mapping / Clear**:
  1. Shoot `Lightning Arrow` while moving — `Called Shots` auto-applies `Voltaic Mark`, `Herald of Thunder` chains screen-wide shock explosions + `-30%` Lightning Exposure, and `Combat Frenzy` keeps Frenzy Charges topped up.
- **Pinnacle Bossing**:
  1. Fire `Electrocuting Arrow` to attach an Electrocuting Rod (**+20% Extra Lightning Damage** & Electrocute buildup).
  2. Activate `Barrage` (consumes Frenzy Charges) → cast `Lightning Rod` to stack a dense cluster of rods under the boss.
  3. Hold `Lightning Arrow` — beams chain rapidly between the boss and all planted rods (`100ms` burst delay), triggering `Voltaic Mark` + `Electrocution` (+20% Damage Taken) for massive burst.

---

## 6. Links

- [Build Overview & Verified Benchmarks](README.md)
- [PoE2 In-Game Build Planner (.build)](deadeye-lightning-arrow.build)
- [PoB2 XML](pob.xml)
- [Declarative Config](config.json)
- [Share Code](share-code.txt)
