---
title: PoE2 Automated Build Test Scripts
tags:
  - poe2
  - testing
  - build-planner
  - scripts
updated: 2026-12-13
---

# PoE2 Automated Build Test Scripts

Automated validation scripts for PoE2 In-Game Build Planner (`.build`) files, passive tree connectivity, point budgets, and RePoE 1.0+ support compatibility.

## Scripts Overview

| Script | Purpose |
| :--- | :--- |
| [`test_build_files.py`](test_build_files.py) | Checks JSON schema, internal ascendancy ID, `Inventories` slots, markup safety, level `1..100` + tab connectivity, point budgets (`<= 8` asc, `<= 123` total), max `5` simultaneous supports per skill, and RePoE RPN `allowed_types` compatibility. |
| [`test_tree_connectivity.py`](test_tree_connectivity.py) | Verifies every passive node connects back to the class/ascendancy start at every character level `1..100`, flags non-allocatable nodes (`isMastery`, `isProxy`, `isOnlyImage`, start nodes), and prints per-stage point totals and notables. |
| [`pull_characters.py`](pull_characters.py) | Authenticates via PoB2's PKCE OAuth2 flow (or reuses PoB2's `Settings.xml` token), pulls your PoE2 characters via `api.pathofexile.com/character/poe2`, and converts them into `pob.xml`, `share-code.txt`, and optional `calc.json` via headless PoB2. |
| [`trade_search.py`](trade_search.py) | PoE2 Trade2 search, stat ID lookup, Currency Exchange Divine rates, and PoB2 weighted upgrade finder + DPS/EHP ranking (`TradeQueryGenerator.lua` + headless PoB2). |
| [`mentor.py`](mentor.py) | Locally hosted (with optional `--lan`) PoE2 Gear Mentor web dashboard on a repeating timer: pulls character, runs diagnostics, scans 2 Trade2 pages per slot, and pings on upgrades. |
| [`update_pob2.py`](update_pob2.py) | Checks upstream PoB2 (`dev`/`master`), GGG tree, RePoE2, and engine snapshot status; pulls updates (cleanly resetting dirty local overlays while preserving `.headless_user`), rebuilds SQLite FTS5, and verifies a new engine snapshot. |
| [`run-tests.ps1`](run-tests.ps1) | PowerShell 5.1 runner that chains `.build` checks, optional tree reports, and `pytest`. |

---

## Quick Usage (from Repo Root)

### 1. Test All Vault `.build` Files
```powershell
uv run --project poe2/tools python poe2/scripts/test_build_files.py
```

### 2. Strictly Test a Single `.build` File (Fail on Warnings Too)
```powershell
uv run --project poe2/tools python poe2/scripts/test_build_files.py builds/poe2/knight-blood-cyclone/knight-blood-cyclone.build --strict
```

### 3. Inspect Passive Tree Connectivity & Stage Notables
```powershell
uv run --project poe2/tools python poe2/scripts/test_tree_connectivity.py builds/poe2/knight-blood-cyclone/knight-blood-cyclone.build
```

### 4. Test Your Local PoE2 `BuildPlanner` Folder
```powershell
uv run --project poe2/tools python poe2/scripts/test_build_files.py "$env:USERPROFILE\Documents\My Games\Path of Exile 2\BuildPlanner"
```

### 5. One-Command PowerShell Test Runner
```powershell
# All vault .build files + build-planner pytest suite
powershell -NoProfile -ExecutionPolicy Bypass -File poe2/scripts/run-tests.ps1

# Single build with --strict, tree connectivity table, and pytest
powershell -NoProfile -ExecutionPolicy Bypass -File poe2/scripts/run-tests.ps1 -Path builds/poe2/knight-blood-cyclone/knight-blood-cyclone.build -Strict -TreeReport
```

### 6. Pull Your Characters via PoB2 OAuth API
```powershell
# Check token status (auto-reads cached tokens or desktop PoB2 Settings.xml)
uv run --project poe2/tools python poe2/scripts/pull_characters.py --status

# Sign in via PoB2 PKCE OAuth2 browser flow (if not already authenticated in PoB2)
uv run --project poe2/tools python poe2/scripts/pull_characters.py --login

# List characters on your account
uv run --project poe2/tools python poe2/scripts/pull_characters.py --list

# Pull a single character into builds/poe2/_imported/<slug>/ and calculate DPS/EHP
uv run --project poe2/tools python poe2/scripts/pull_characters.py "MyCharacterName" --calc

# Pull all characters in a league
uv run --project poe2/tools python poe2/scripts/pull_characters.py --all --league "Standard" --calc
```

### 7. PoE2 Trade Search & PoB2 Upgrade Finder
```powershell
# List PoE2 Trade leagues and search Trade2 stat IDs
uv run --project poe2/tools python poe2/scripts/trade_search.py leagues
uv run --project poe2/tools python poe2/scripts/trade_search.py stats "maximum life" --category explicit

# Generate a weighted upgrade query & clickable Trade2 URL offline (no network call)
uv run --project poe2/tools python poe2/scripts/trade_search.py upgrade builds/poe2/_smoke-test/pob.xml --slot "Ring 1" --query-only --json

# Search Trade2 and rank upgrades by DPS/EHP % and Score/Divine
uv run --project poe2/tools python poe2/scripts/trade_search.py upgrade builds/poe2/_smoke-test/pob.xml --slot "Body Armour" --league "Standard" --max-price 5 --currency divine --sort value

# Direct Trade2 search (unique, stats, or pasted URL) with optional PoB2 scoring
uv run --project poe2/tools python poe2/scripts/trade_search.py search --league "Standard" --name "Kaom's Heart" --build builds/poe2/_smoke-test/pob.xml --slot "Body Armour"
```

### 8. Local / LAN PoE2 Gear Mentor
```powershell
# Launch on localhost (http://127.0.0.1:8765)
uv run --project poe2/tools python poe2/scripts/mentor.py

# Expose on your local network (e.g. tablet / second PC) and auto-start timer
uv run --project poe2/tools python poe2/scripts/mentor.py --lan --character "WillSwords" --league "Conquerors of Wraeclast" --autostart
```

### 9. Check & Update PoB2 + Data Index
```powershell
# Check upstream PoB2, GGG tree, RePoE2, and engine snapshot status (exit 2 if updates exist)
uv run --project poe2/tools python poe2/scripts/update_pob2.py --check

# Update PoB2 + RePoE2 + SQLite index + verified engine snapshot (if updates are available)
uv run --project poe2/tools python poe2/scripts/update_pob2.py

# Fast PoB2-only engine + snapshot update (or track stable `master` branch)
uv run --project poe2/tools python poe2/scripts/update_pob2.py --pob-only --branch master
```

---

## Related Docs
- [PoE2 Build Planner (`.build`) Format Guide](../../docs/poe2-build-planner-format.md)
- [PoE2 Build Creator Playbook](../AGENTS.md)
