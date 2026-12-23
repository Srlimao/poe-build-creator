---
name: poe2-trade-favorites
description: >-
  Create, update, prune, and live-verify localized Path of Exile 2 in-game Trade
  Market favorite searches under LocalSave/TradeMarketSearch*.data, and query
  live PoE2 Trade2 listings using PoE2TradeClient. Use whenever the user asks to
  add, update, clear, or test Trade Market favorite searches, check live PoE2
  item prices, or build Trade2 stat/socket/unique filters.
---

# PoE2 Trade Market Favorites & Live Trade2 Queries

Use this runbook when managing in-game PoE2 Trade Market favorite searches or running live Trade2 price checks.

## 1. LocalSave Path & Slot Safety Rules

- **Directory:** `C:\Users\will_\OneDrive\Documents\My Games\Path of Exile 2\LocalSave\`
- **Never modify or delete** `CXRecent.data` or pre-existing user-created searches (such as `TradeMarketSearch0.data` and `TradeMarketSearch1.data`) unless the user explicitly names them.
- **Contiguous indices:** When clearing completed searches, delete trailing files or shift active searches down so files remain contiguous (`TradeMarketSearch0.data` .. `TradeMarketSearchN.data`) with no index gaps.
- **Client locale:** Check `ETrade\search_query_save.json` or `poe2_production_Config.ini` if locale is uncertain. The current PoE2 client is **`pt-BR`**, so `name` and `type` fields in `TradeMarketSearch*.data` MUST use official `pt-BR` strings from `https://br.pathofexile.com/api/trade2/data/items`.

## 2. File Encoding & JSON Schema

- **NEVER use PowerShell `Set-Content -Encoding UTF8`** (adds UTF-8 BOM + trailing CRLF).
- Always write compact UTF-8 JSON with **no BOM and no trailing newline** via Python using a PowerShell single-quoted here-string:

```powershell
@'
import json
from pathlib import Path

payload = {
    "query": {
        "status": {"option": "securable"},
        "stats": [{"type": "and", "filters": [], "disabled": False}],
        "filters": {},
    },
    "sort": {"price": "asc"},
    "display_name": "WS: Example",
    "item_type_disabled": False,
}
s = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
Path(r"C:\Users\will_\OneDrive\Documents\My Games\Path of Exile 2\LocalSave\TradeMarketSearch2.data").write_bytes(s.encode("utf-8"))
'@ | uv run --project poe2/tools python -
```

- Every filter entry and filter group should include `"disabled": false`.
- Use floating-point numeric values in `TradeMarketSearch*.data` (`"min": 3.0`, `"max": -4.0`) to match the client's serialized format.

## 3. Resolving Official Stat IDs & `pt-BR` Item Names

- **Stats:** `GET https://www.pathofexile.com/api/trade2/data/stats` (never guess `explicit.stat_*` hashes).
- **`pt-BR` items & uniques:** `GET https://br.pathofexile.com/api/trade2/data/items` (match exact `name` and `type` strings).
- **Known Trade2 filter gotchas:**
  - **Negative-sign stats:** `explicit.stat_2267564181` (*Require # fewer enemies to be Surrounded* on `Constricting Command`) uses **negative** numbers — set `"max": -4.0` (not `"min": 4.0`).
  - **Rune sockets:** Place under `query.filters.equipment_filters.filters.rune_sockets` (e.g. `{"min": 3.0, "disabled": false}`). Leave `corrupted` unset/Any when searching for over-socketed corrupted uniques (3S chests/2H swords, 2S helms).
  - **Status field:** Use `"securable"` in in-game `TradeMarketSearch*.data` (matches client saves) and `"available"` when querying live listings via `PoE2TradeClient`.

## 4. Python `PoE2TradeClient` Signature

```python
from poe2_vault.trade.client import PoE2TradeClient

client = PoE2TradeClient()
res = client.search_and_fetch(
    "Conquerors of Wraeclast",
    {"query": {...}, "sort": {"price": "asc"}},
    max_items=5,  # NOT limit= or max_results=
)
# Returns TradeSearchResult dataclass (not a dict):
# res.total -> int
# res.listings -> list[TradeListing] (.price_amount, .price_currency, .name, .type_line, .raw)
```

## 5. Mandatory Verification Before Reporting Done

1. Confirm only the intended `TradeMarketSearch*.data` files exist (no gaps, untouched user files match original byte sizes).
2. Confirm every written file has `bom=False`, `trailing_nl=False`, and parses cleanly via `json.loads`.
3. Live-POST each written query (`{"query": d["query"], "sort": d["sort"]}`) to `https://br.pathofexile.com/api/trade2/search/poe2/Conquerors%20of%20Wraeclast` with `time.sleep(1.5)` between requests. Verify **HTTP 200** and **`total > 0`** on every search.
