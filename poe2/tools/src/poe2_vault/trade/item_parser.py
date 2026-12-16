"""Convert PoE2 Trade API item payloads into PoB2 raw item text and handle Trade2 URLs."""

from __future__ import annotations

import base64
import gzip
import json
import re
import urllib.parse
from dataclasses import dataclass
from typing import Any

_MARKUP_RE = re.compile(r"\[(?:[^|\]]+\|)?([^\]]+)\]")
_SUM_WEIGHT_RE = re.compile(r"Sum:\s*([-+]?\d+(?:\.\d+)?)")
_URL_RE = re.compile(r"^https?://(?:www\.)?pathofexile\.com/trade2/search/(.+)$")


@dataclass
class TradeListing:
    """Normalized PoE2 Trade API listing with PoB2 raw item text."""

    item_id: str
    name: str
    type_line: str
    rarity: str
    price_amount: float | None
    price_currency: str | None
    price_type: str | None
    seller: str
    whisper: str
    indexed: str
    weight: float
    item_string: str
    raw: dict[str, Any]


def escape_ggg_string(text: str) -> str:
    """Strip PoE2 `[Key|Display]` markup down to `Display`."""
    return _MARKUP_RE.sub(r"\1", text)


def _format_mod_line(entry: Any) -> str:
    if isinstance(entry, str):
        return escape_ggg_string(entry)
    if isinstance(entry, dict):
        prefix = "".join(f"{{{flag}}}" for flag, active in (entry.get("flags") or {}).items() if active)
        desc = escape_ggg_string(str(entry.get("description") or entry.get("text") or ""))
        return f"{prefix}{desc}"
    return ""


def _parse_pseudo_weight(item: dict[str, Any]) -> float:
    pseudo_mods = item.get("pseudoMods") or []
    if not pseudo_mods:
        return 0.0
    first = pseudo_mods[0]
    line = first.get("description") or "" if isinstance(first, dict) else str(first)
    match = _SUM_WEIGHT_RE.search(line)
    return float(match.group(1)) if match else 0.0


def trade_entry_to_listing(entry: dict[str, Any]) -> TradeListing:
    """Convert one Trade2 `/api/trade2/fetch` result entry into a `TradeListing`."""
    item = entry.get("item") or {}
    listing = entry.get("listing") or {}
    price = listing.get("price") or {}
    account = listing.get("account") or {}

    rarity = str(item.get("rarity") or "RARE").upper()
    name = str(item.get("name") or "")
    type_line = str(item.get("typeLine") or item.get("baseType") or "")

    props: dict[str, str] = {}
    for prop in item.get("properties") or []:
        pname = escape_ggg_string(str(prop.get("name") or ""))
        vals = prop.get("values") or []
        if vals and vals[0]:
            props[pname] = str(vals[0][0])

    lines: list[str] = [f"Rarity: {rarity}"]
    if name:
        lines.append(name)
    if type_line:
        lines.append(type_line)

    for prop_key, label in (
        ("Charm Slots", "Charm Slots"),
        ("Spirit", "Spirit"),
        ("Armour", "Armour"),
        ("Evasion Rating", "Evasion"),
        ("Energy Shield", "Energy Shield"),
    ):
        if prop_key in props:
            lines.append(f"{label}: {props[prop_key]}")

    if item.get("ilvl"):
        lines.append(f"Item Level: {item['ilvl']}")
    if "Quality" in props:
        q_clean = props["Quality"].lstrip("+").rstrip("%")
        lines.append(f"Quality: {q_clean}")
    if item.get("sockets"):
        lines.append("Sockets: " + " ".join("S" for _ in item["sockets"]))
    for req in item.get("requirements") or []:
        if str(req.get("name") or "") == "Level" and (req.get("values") or []):
            lines.append(f"LevelReq: {req['values'][0][0]}")
    if "Radius" in props:
        lines.append(f"Radius: {props['Radius']}")
    if "Limited to" in props:
        lines.append(f"Limited to: {props['Limited to']}")

    enchant_mods = item.get("enchantMods") or []
    rune_mods = item.get("runeMods") or []
    implicit_mods = item.get("implicitMods") or []
    explicit_mods = item.get("explicitMods") or []

    lines.append(f"Implicits: {len(enchant_mods) + len(rune_mods) + len(implicit_mods)}")
    for mod in enchant_mods:
        lines.append(f"{{enchant}}{_format_mod_line(mod)}")
    for mod in rune_mods:
        lines.append(f"{{enchant}}{{rune}}{_format_mod_line(mod)}")
    for mod in implicit_mods:
        lines.append(_format_mod_line(mod))
    for mod in explicit_mods:
        lines.append(_format_mod_line(mod))

    if item.get("mirrored"):
        lines.append("Mirrored")
    if item.get("doubleCorrupted"):
        lines.append("Twice Corrupted")
    elif item.get("corrupted"):
        lines.append("Corrupted")
    if item.get("sanctified"):
        lines.append("Sanctified")

    raw_amount = price.get("amount")
    return TradeListing(
        item_id=str(entry.get("id") or ""),
        name=name,
        type_line=type_line,
        rarity=rarity,
        price_amount=float(raw_amount) if raw_amount is not None else None,
        price_currency=str(price["currency"]) if price.get("currency") else None,
        price_type=str(price["type"]) if price.get("type") else None,
        seller=str(account.get("name") or ""),
        whisper=str(listing.get("whisper") or ""),
        indexed=str(listing.get("indexed") or ""),
        weight=_parse_pseudo_weight(item),
        item_string="\n".join(lines),
        raw=entry,
    )


def build_trade_url(league: str, query_id: str, realm: str = "poe2") -> str:
    """Build a clickable `pathofexile.com/trade2/search/...` URL."""
    encoded_league = urllib.parse.quote(league, safe="-._~")
    parts = ["https://www.pathofexile.com/trade2/search"]
    if realm and realm != "pc":
        parts.append(realm)
    parts.append(encoded_league)
    parts.append(query_id)
    return "/".join(parts)


def encode_trade_url(query_table: dict[str, Any], league: str, realm: str = "poe2") -> str:
    """Encode an inner Trade2 `query` dict into a clickable Trade2 search URL (PoB2 B64Gzip)."""
    inner = query_table["query"] if "query" in query_table and isinstance(query_table["query"], dict) else query_table
    compressed = gzip.compress(json.dumps(inner, separators=(",", ":")).encode("utf-8"))
    b64 = base64.urlsafe_b64encode(compressed).decode("ascii")
    return build_trade_url(league, b64, realm=realm)


def decode_trade_url(url: str) -> tuple[str, str, dict[str, Any]]:
    """Decode a Trade2 search URL containing a base64+gzip query ID into `(realm, league, payload)`."""
    m = _URL_RE.match(url.strip())
    if not m:
        raise ValueError(f"Invalid PoE2 trade search URL: {url}")
    segments = [urllib.parse.unquote(seg) for seg in m.group(1).split("/") if seg]
    if len(segments) == 2:
        realm, league, query_id = "pc", segments[0], segments[1]
    elif len(segments) == 3:
        realm, league, query_id = segments[0], segments[1], segments[2]
    else:
        raise ValueError(f"Unsupported PoE2 trade URL path structure: {url}")

    padded = query_id.replace("-", "+").replace("_", "/")
    padded += "=" * ((4 - len(padded) % 4) % 4)
    decoded = gzip.decompress(base64.b64decode(padded)).decode("utf-8")
    query_obj = json.loads(decoded)
    if not isinstance(query_obj, dict):
        raise ValueError("Decoded trade URL payload is not a JSON object.")

    stats = query_obj.get("stats")
    sort: dict[str, str] = {"price": "asc"}
    if isinstance(stats, list):
        for idx, grp in enumerate(stats):
            if isinstance(grp, dict) and grp.get("type") == "weight":
                if idx != 0:
                    stats[0], stats[idx] = stats[idx], stats[0]
                sort = {"statgroup.0": "desc"}
                break
    return realm, league, {"query": query_obj, "sort": sort}
