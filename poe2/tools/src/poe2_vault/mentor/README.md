---
title: PoE2 Gear Mentor Feature Slice
tags:
  - poe2
  - mentor
  - architecture
updated: 2026-12-16
---

# PoE2 Gear Mentor (`poe2_vault.mentor`)

Self-contained vertical feature slice for the locally hosted **PoE2 Gear Mentor** dashboard (`http://127.0.0.1:8765`, or `--lan` on `0.0.0.0`).

## Module Map

| File | Responsibility |
| :--- | :--- |
| `models.py` | Pydantic models for `MentorConfig`, `SlotConfig`, `GuardrailConfig`, `UpgradeAlert`, `DiagnosticItem`, `SlotStatus`, and `MentorState`. |
| `store.py` | Thread-safe atomic JSON persistence (`poe2/data/.mentor_state.json`) for config, deduplicated alerts, query cache, diagnostics, and gear/level diffs. |
| `diagnostics.py` | Character health & 1.0 parity diagnostics (uncapped res, Spirit, Life/ES pool, empty sockets, unparsed 1.0 gear/skills, character diffing). |
| `guardrails.py` | Zero-DPS auto-fallback, cross-currency Divine budget checks, and capped-res / Spirit protection guardrails. |
| `scanner.py` | Background timer loop + sequential 2-page Trade2 scanner + serialized LuaJIT lock + SSE pub/sub broadcaster. |
| `server.py` | FastAPI REST + SSE `/api/events` server, LAN IP detection, and Uvicorn runner. |
| `static/` | Dark-first DM Sans + Tailwind CSS UI (`index.html`, `app.js`, `render.js`). |

## SSE Event Contract (`/api/events`)

- `status`: Timer/scanning state update (`timer_running`, `scanning`, `current_step`, `next_scan_at`).
- `log`: Timestamped scan ticker entry.
- `character_updated`: Refreshed character telemetry, diagnostics, and diff history.
- `slot_updated`: Per-slot scan completion / skip status + Trade2 URL.
- `upgrade_alert`: Emitted ONLY for genuinely new, un-dismissed upgrades (triggers browser audio chime + desktop notification).
- `cycle_complete`: Cycle summary after scanning all enabled slots.
- `error`: Non-fatal cycle or slot error surfaced cleanly in the UI.

## Extending the Mentor

- **New Diagnostics**: Add a pure analyzer function returning `list[DiagnosticItem]` in `diagnostics.py` and include it in `run_character_diagnostics(...)`.
- **New Search Modes** (e.g., Buy Similar, Jewel Optimizer, Passive/Anoint Advisor): Add an analyzer module inside `mentor/` and call it from `scanner.py` / expose a route in `server.py`.
