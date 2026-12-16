---
name: solved-exile
description: >-
  Use Solved Exile (https://app.solvedexile.com) via the browser subagent to
  import, edit, calculate, or cross-verify Path of Exile 1 and 2 builds through
  its live UI and PoB XML / share-code round-trip. Activate when the user asks
  to use Solved Exile, when desktop PoB lags a patch/mechanic, or for features
  such as Timeless Hunt or Compare.
---

# Solved Exile Workflow

Use Solved Exile (`https://app.solvedexile.com`) through its live browser UI as a complementary or fallback engine alongside `poe-pob` / `poe2-pob`.

## Boundaries (Required)

- **UI & PoB Exchange Only:** Always interact through the live web UI (either via the `chrome-devtools` MCP server attached to the user's running Chrome PWA or via the `browser` subagent) and exchange builds using standard PoB XML (`<PathOfBuilding>` / `<PathOfBuilding2>`) or share codes.
- **No Private API Scraping:** Never reverse-engineer or call Solved Exile's private `/api/*`, `e4`, `calc.solvedexile.com`, `engine-edge.solvedexile.com`, or `data.solvedexile.com` endpoints directly.
- **Browser Subagent Model (Fallback):** When using `browser` instead of `chrome-devtools`, invoke it with `Model: "flash"`, leave it idle after finishing (do not kill it) so follow-ups on the same tab can reuse its `conversationId`, and verify all claimed stats/URLs against `BROWSER_HOST_FACTS`.

---

## Primary Path: Attached Chrome PWA (`chrome-devtools` MCP)

When `chrome-devtools` MCP is active and the user has enabled `chrome://inspect/#remote-debugging` in Chrome:

1. Call `list_pages` via `chrome-devtools` and find the open `https://app.solvedexile.com/...` page (`pageId`).
2. Call `take_snapshot(pageId=...)` to inspect the live UI tree (note: the user's PWA may be in Portuguese, e.g., `Início`, `Árvore`, `Items`, `Skills`, `Config`, `Cálculos`, `Comércio`, `Comparar`, `Compartilhar build`, `Estatísticas do Build`).
3. Use `click` / `fill` / `navigate_page` with `pageId` and snapshot `uid`s to import, edit skills/items/tree, or read stats directly from the user's signed-in PWA window (including PTR routes like `/poe2/ptr`).
4. If `list_pages` fails to connect or no `app.solvedexile.com` page is open, fall back to the `browser` subagent (`Model: "flash"`).

---

## Verified URLs

- **PoE 1:** `https://app.solvedexile.com/poe1`
- **PoE 2:** `https://app.solvedexile.com/poe2` (or `/poe2/ptr` for 1.0 PTR)

---

## Step 1: Prepare Share Code from the Vault

Generate a PoB share code from any vault build before opening the browser:

```powershell
# PoE1
uv run --project poe1/tools poe-pob encode builds/poe1/<slug>/pob.xml

# PoE2
uv run --project poe2/tools poe2-pob encode builds/poe2/<slug>/pob.xml
```

(Pass `-c` / `--copy` when copying directly for manual paste.)

---

## Step 2: Import into Solved Exile (Verified UI Flow)

1. Navigate to `https://app.solvedexile.com/poe2` (or `/poe1`). If a top patch banner (such as `1.0 PTR available`) is in the way, click **`Collapse 1.0 PTR`** (or equivalent collapse button).
2. Click **`Import`** in the top banner to open the Import modal (`My builds` | **`Import`** | `Library`).
3. Confirm the game toggle (**`Path of Exile 1`** / **`Path of Exile 2`**) matches the build.
4. Under **`Paste a build`**:
   - Set **`Import to`** radio to **`New build`** (or `Add to this build` / `Replace this build`).
   - Paste the share code into **`PoB import code`**.
   - Click **`Import as new build`**.
5. *(For user's desktop PWA)*: Expanding **`Bring in your builds folder`** inside the Import modal reveals **`Choose Builds folder`** (File System Access picker), **`ZIP or XML files`**, and **`Files are loadouts of one build`**. Pointing it at `d:\Apps\PoeBuildCreator\builds\` lets the user open vault `.xml` builds straight from disk.
6. If the user asks to import live GGG characters or use cloud/account features requiring login, pause and ask the user to sign in inside the browser pane, then resume via `send_message`.

---

## Step 3: Edit Skills & Read Calculated Numbers

- **Skills Tab:** Click **`Skills`** in the bottom **`Build sections`** bar (`Home`, `Tree`, `Items`, `Skills`, `Config`, `Calcs`, `Trade`, `Builds`).
  - Click **`Add group`** -> **`Gem picker`** (`Cut skill gem`) -> pick active skill -> **`Cut support gem`** -> pick supports -> **`Close gem picker`**.
- **Stats Panel:** Click **`Open build stats panel`** (bottom summary bar) or **`Open stats panel`** (top-left icon) to open the **`Stats`** dialog:
  - Switch **`Active skill`** combobox to compare different skills (`Rolling Slam`, `Hammer of the Gods`, `Boneshatter`, etc.).
  - When a skill has multiple hit stages, select the desired **`Stat set`** radio button (e.g., `First Slam` vs `Second Slam` on `Rolling Slam`, or `Initial Strike` vs `Shockwave` on `Boneshatter`) because the wrapper stat set can display `0` DPS.
- **Calcs Tab:** Click **`Calcs`** in **`Build sections`** to inspect detailed breakdowns across `Damage`, `Resources`, `Defences`, and `Other` (supports `Mode`: `Effective DPS`, `In Combat`, `Buffed`, `Unbuffed`, plus `Stat set` selection).

---

## Step 4: Export Back to the Vault

1. Click **`Share build`** in the top banner to open the **`Share`** modal.
2. Click **`More export options`** (no sign-in required for offline export):
   - **`BUILD CODE` -> `Show code`** displays the full PoB share code in a textarea (or use **`Copy build code`**).
   - **`FILE` -> `Download .xml`** exports `<BuildName>.xml`.
3. Save the exported build back into the vault using `save-code`:

```powershell
# PoE1
uv run --project poe1/tools poe-pob save-code "<exported_code>" -d builds/poe1/<slug>

# PoE2
uv run --project poe2/tools poe2-pob save-code "<exported_code>" -d builds/poe2/<slug>
```

*(Note on round-trip `StatSetIndex`: Solved Exile writes explicit `<StatSetIndex>` / `<StatSetCalcsIndex>` tags onto skills like `Rolling Slam` and `Boneshatter`. Verify `poe2-pob inspect` and `poe2-pob calc` after importing back if comparing headless PoB2 numbers.)*
