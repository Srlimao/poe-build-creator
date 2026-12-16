---
title: 02 - PoB2 Mod System and Flags
tags:
  - poe2
  - pob
  - mods
  - flags
updated: 2026-11-26
---

# 02 — Mod System and Flags

PoB2 stores every modifier from passives, items, runes/soul cores, gems, charms, and configs as structured mod tables inside `ModStore` (`Classes/ModStore.lua`), `ModList` (`Classes/ModList.lua`), and `ModDB` (`Classes/ModDB.lua`).

## Modifier Aggregation Types (`Modules/CalcTools.lua:16-59`)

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

## `ModFlag` & `KeywordFlag` Bitmasks (`Data/Global.lua:231-320`)

- **`ModFlag`** (`Data/Global.lua:231`): Every mod carries a `flags` bitmask requiring all bits to match `cfg.flags`: modes (`Attack`, `Spell`, `Hit`, `Dot`, `Cast`), sources (`Melee`, `Area`, `Projectile`, `Ailment`), and PoE2 weapon classes (including Crossbow, Spear, Flail, Quarterstaff, Talisman, etc.).
- **`KeywordFlag`** (`Data/Global.lua:270`): `MatchKeywordFlags(keywordFlags, modKeywordFlags)` (`Data/Global.lua:317`) matches ANY overlapping bit unless `KeywordFlag.MatchAll` is set, covering skill keywords (`Aura`, `Curse`, `Warcry`, `Physical`, `Fire`, `Cold`, `Lightning`, `Chaos`, `Totem`, `Minion`, `Poison`, `Bleed`, `Ignite`, etc.).
