---
title: Solved Exile Integration Workflow
tags:
  - docs
  - solved-exile
  - workflow
  - pob
updated: 2026-12-10
---

# Solved Exile Workflow

[Solved Exile](https://app.solvedexile.com) (`PoE 1` & `PoE 2`) is a browser-based / Chrome PWA build planner powered by a proprietary Rust calculation engine (`e4` / browser WASM) and Path of Building Community data. Because its backend APIs are closed-source and protected, this vault integrates with Solved Exile via **standard PoB XML / share-code round-trips** and **local folder linking**.

For agent-driven UI automation, see the workspace skill at [`.agents/skills/solved-exile/SKILL.md`](../.agents/skills/solved-exile/SKILL.md).

---

## 1. CLI Round-Trip Commands

Both `poe-pob` (PoE 1) and `poe2-pob` (PoE 2) include helpers for copying codes into Solved Exile and saving exported codes back into `builds/`:

```powershell
# Encode a vault build and copy the share code straight to the Windows clipboard
uv run --project poe1/tools poe-pob encode builds/poe1/<slug>/pob.xml --copy
uv run --project poe2/tools poe2-pob encode builds/poe2/<slug>/pob.xml --copy

# Save a build code (from argument, file, pobb.in URL, or clipboard) into a build folder
uv run --project poe1/tools poe-pob save-code --clipboard -d builds/poe1/<slug>
uv run --project poe2/tools poe2-pob save-code --clipboard -d builds/poe2/<slug>
```

`save-code` decodes the share code, writes `pob.xml` and a normalized `share-code.txt` in the target directory, and prints a build summary (level, class/ascendancy, tree node count, skill groups, and items).

---

## 2. Desktop PWA Local Folder Link

In the Solved Exile PWA (`https://app.solvedexile.com/poe1` or `/poe2`):

1. Click **`Import`** in the top banner.
2. Expand **`Bring in your builds folder`**.
3. Click **`Choose Builds folder`** and select `d:\Apps\PoeBuildCreator\builds\`.

Solved Exile uses the browser File System Access API (read-only) to list all vault `.xml` builds directly from disk.

---

## 3. Direct Agent Connection to Your Installed PWA (`chrome-devtools` MCP)

The agent can attach directly to your running Solved Exile Chrome PWA window (preserving your login, cloud builds, IndexedDB, and PTR state):

1. Global MCP config (`C:\Users\will_\.gemini\config\mcp_config.json`) runs `npx -y chrome-devtools-mcp@latest --autoConnect --channel=stable`.
2. In Chrome, open `chrome://inspect/#remote-debugging` and turn on remote debugging (approve the one-time **Allow** prompt when the agent connects).
3. The agent uses `chrome-devtools` (`list_pages`, `take_snapshot`, `click`, `fill`) directly on your open `app.solvedexile.com` tab, falling back to the built-in `browser` subagent if remote debugging is off.

---

## 4. Verified PoE2 Round-Trip Notes (2026-12-10 Smoke Test)

Tested against `builds/poe2/_smoke-test/share-code.txt` (`Lv 90 Warrior / Titan`):

- **Import & Export Compatibility:** Solved Exile imported the vault's `<PathOfBuilding2>` XML (`treeVersion="0_5"`, `targetVersion="0_1"`) cleanly and exported via **`Share build` -> `More export options` -> `BUILD CODE` -> `Show code`** without requiring sign-in. `poe2-pob decode`, `poe2-pob inspect`, and `poe2-pob calc` all processed the Solved Exile export without error.
- **Multi-Stage Skills (`StatSet`):** Multi-hit PoE2 skills such as `Rolling Slam` (`Rolling Slam` wrapper / `First Slam` / `Second Slam`) and `Boneshatter` (`Initial Strike` / `Shockwave`) expose per-stage **Stat set** selectors in Solved Exile's **Stats** and **Calcs** panels. Solved Exile persists `<StatSetIndex>` / `<StatSetCalcsIndex>` tags in the exported XML (e.g. `index="3"` for `Rolling Slam` Second Slam).
- **Engine Differences:** Because Solved Exile runs its own Rust engine and newer patch data (including `1.0 PTR` / warcry & support mechanics), headline DPS numbers can differ from local headless `poe2-pob calc` (for example, `Rolling Slam` Second Slam reported `3,940.9` Full DPS in Solved Exile vs `2,687.92` Total DPS in local `poe2-pob calc` on the same exported XML, while defensive stats — `1,876` Life, `155` Spirit, `2,358` Armour, `4,214` EHP — matched).
