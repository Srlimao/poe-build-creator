---
title: 02 - PoB Mod System and Flags
tags:
  - poe1
  - pob
  - mods
  - flags
updated: 2026-11-25
---

# 02 — Mod System and Flags

PoB represents every modifier from passives, items, gems, flasks, and configs as structured mod tables stored in `ModStore` (`Classes/ModStore.lua`), `ModList` (`Classes/ModList.lua`), and `ModDB` (`Classes/ModDB.lua`).

## Modifier Aggregation Types

In `Modules/CalcTools.lua:16-39`:
- **`BASE`**: Summed flatly (`modStore:Sum("BASE", cfg, ...)`).
- **`INC`**: Summed additively into a single multiplier: `1 + modStore:Sum("INC", cfg, ...) / 100`.
- **`MORE`**: Multiplied sequentially: `modStore:More(cfg, ...)`.
- **`OVERRIDE`**: Replaces computed/base value (`modStore:Override(cfg, ...)`).
- **`FLAG`**: Boolean state (`modStore:Flag(cfg, ...)`).
- **`LIST` / `CHANCE` / `MAX` / `MIN`**: Structured payloads, probability sums, or bounds.

Combined scaling helper (`CalcTools.lua:16-18`):
```lua
function calcLib.mod(modStore, cfg, ...)
    return (1 + (modStore:Sum("INC", cfg, ...)) / 100) * modStore:More(cfg, ...)
end
```

## `ModFlag` Bitmask (`Data/Global.lua:103-135`)

Every mod carries `flags` (bitmask) that must **all** match `cfg.flags` (`band(cfg.flags, mod.flags) == mod.flags`):
- **Modes**: `Attack (0x01)`, `Spell (0x02)`, `Hit (0x04)`, `Dot (0x08)`, `Cast (0x10)`
- **Sources**: `Melee (0x100)`, `Area (0x200)`, `Projectile (0x400)`, `Ailment (0x800)`, `MeleeHit (0x1000)`, `Weapon (0x2000)`
- **Weapons**: `Axe`, `Bow`, `Claw`, `Dagger`, `Mace`, `Staff`, `Sword`, `Wand`, `Unarmed`, `WeaponMelee`, `WeaponRanged`, `Weapon1H`, `Weapon2H`

## `KeywordFlag` Bitmask (`Data/Global.lua:136-215`)

By default, `MatchKeywordFlags` (`Data/Global.lua:190`) matches **ANY** bit (`band(keywordMasked, modMasked) ~= 0`), unless `KeywordFlag.MatchAll (0x40000000)` is set:
- Elements & Categories: `Aura`, `Curse`, `Warcry`, `Movement`, `Physical`, `Fire`, `Cold`, `Lightning`, `Chaos`, `Vaal`, `Bow`, `Arrow`
- Skill Delivery: `Trap`, `Mine`, `Totem`, `Minion`, `Attack`, `Spell`, `Hit`, `Ailment`, `Brand`
- Ailments / DoTs: `Poison`, `Bleed`, `Ignite`, `PhysicalDot`, `LightningDot`, `ColdDot`, `FireDot`, `ChaosDot`

## Scaling & Precision (`Classes/ModStore.lua:56-91`)

`ModStore:ScaleAddMod(mod, scale)` scales numeric mod values (e.g. Aura Effect, Curse Effect, Flask Effect), respecting `unscalable` tags and `data.highPrecisionMods` rounding rules.
