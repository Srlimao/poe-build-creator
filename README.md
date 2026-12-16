---
title: PoE Build Creator Vault
tags:
  - moc
  - poe1
  - poe2
  - build-creator
updated: 2026-11-25
---

# PoE Build Creator Vault

Agent-first, Obsidian-compatible Path of Exile workspace for researching mechanics, validating item mod legality, planning passive trees, and verifying live Path of Building (PoB) DPS and EHP numbers.

## Quickstart

```powershell
# PoE1
uv run --project poe1/tools poe-sync
uv run --project poe1/tools poe-query unique "The Anvil" --json
uv run --project poe1/tools poe-pob calc builds/poe1/_smoke-test/pob.xml --json

# PoE2
uv run --project poe2/tools poe2-sync
uv run --project poe2/tools poe2-query skill supports-for "Rolling Slam" --json
uv run --project poe2/tools poe2-pob calc builds/poe2/_smoke-test/pob.xml --json
```

### PoE2 Character Pull, Trade Search & Local Gear Mentor

First-time setup on a fresh clone (downloads PoB2 source, RePoE2, and builds the local SQLite index):

```powershell
uv run --project poe2/tools poe2-sync
uv run --project poe2/tools poe2-pob api-auth
```

Then use any of the live tools:

```powershell
# Pull your characters from Path of Exile 2
uv run --project poe2/tools python poe2/scripts/pull_characters.py --list
uv run --project poe2/tools python poe2/scripts/pull_characters.py "<CharacterName>" --calc

# Search Trade2 and rank upgrades with headless PoB2
uv run --project poe2/tools python poe2/scripts/trade_search.py --help

# Launch the local Gear Mentor dashboard (add --lan for local network access)
uv run --project poe2/tools python poe2/scripts/mentor.py
uv run --project poe2/tools python poe2/scripts/mentor.py --lan --autostart
```

## Navigation

- [Agent Rules & Routing](AGENTS.md)
- [PoE1 Hub](poe1/README.md) | [PoE1 Build Creator Playbook](poe1/AGENTS.md) | [PoE1 Engine Docs](poe1/engine/docs/README.md) | [PoE1 Data](poe1/data/README.md) | [PoE1 Tools](poe1/tools/README.md)
- [PoE2 Hub](poe2/README.md) | [PoE2 Build Creator Playbook](poe2/AGENTS.md) | [PoE2 1.0 Upgrade Checklist](poe2/1.0-upgrade-checklist.md) | [PoE2 Engine Docs](poe2/engine/docs/README.md) | [PoE2 Data](poe2/data/README.md) | [PoE2 Tools](poe2/tools/README.md)
- [Builds Workspace](builds/README.md) | [PoE1 Template](builds/poe1/_template/README.md) | [PoE2 Template](builds/poe2/_template/README.md)
- [Vault Architecture](docs/vault-architecture.md)
