"""Universal PoB build resolver: .xml, pob.txt, folder, build name, pobb.in URL, or raw code."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

import httpx

from poe1_vault.paths import BUILDS_POE1_ROOT, get_local_pob_builds_dir
from poe1_vault.pob.share_code_codec import decode_share_code

_POBBIN_RE = re.compile(r"^https?://(?:www\.)?pobb\.in/([A-Za-z0-9_-]+)(?:/raw)?/?$")
_DIR_CANDIDATES = ("pob.xml", "pob.txt", "share-code.txt")


def _fmt_mtime(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")


def list_available_builds() -> list[dict[str, str]]:
    """Discover builds in `builds/poe1/` and the user's local PoB `Builds/` directory."""
    entries: list[dict[str, str]] = []
    if BUILDS_POE1_ROOT.is_dir():
        for folder in sorted(BUILDS_POE1_ROOT.iterdir()):
            if not folder.is_dir() or folder.name == "_template":
                continue
            for fname in _DIR_CANDIDATES:
                cand = folder / fname
                if cand.is_file():
                    entries.append({
                        "name": folder.name,
                        "source": "vault",
                        "path": str(cand),
                        "modified": _fmt_mtime(cand),
                    })
                    break

    local_dir = get_local_pob_builds_dir()
    if local_dir is not None:
        for xml_file in sorted(local_dir.rglob("*.xml")):
            rel = xml_file.relative_to(local_dir).as_posix().removesuffix(".xml")
            entries.append({
                "name": rel,
                "source": "pob_local",
                "path": str(xml_file),
                "modified": _fmt_mtime(xml_file),
            })
    return entries


def _decode_text_payload(text: str) -> str:
    cleaned = text.lstrip("\ufeff").strip()
    if cleaned.startswith("<"):
        return cleaned
    return decode_share_code(cleaned)


def _resolve_dir(directory: Path) -> Path | None:
    for fname in _DIR_CANDIDATES:
        cand = directory / fname
        if cand.is_file():
            return cand
    xmls = sorted(directory.glob("*.xml"))
    if xmls:
        return xmls[0]
    return None


def load_pob_source(source: str) -> tuple[str, str]:
    """Resolve any PoB source (URL, dir, file, build name, XML, or share code) to `(xml_text, name)`."""
    raw = source.strip()
    if not raw:
        raise ValueError("Empty PoB source.")

    # 1. pobb.in URL
    m_url = _POBBIN_RE.match(raw)
    if m_url:
        build_id = m_url.group(1)
        resp = httpx.get(f"https://pobb.in/{build_id}/raw", timeout=20.0, follow_redirects=True)
        resp.raise_for_status()
        return _decode_text_payload(resp.text), f"pobb.in/{build_id}"

    # 2. Existing directory
    p = Path(raw).expanduser()
    if p.is_dir():
        target = _resolve_dir(p)
        if target is None:
            raise FileNotFoundError(f"No pob.xml, pob.txt, or share-code.txt found in directory: {p}")
        return _decode_text_payload(target.read_text(encoding="utf-8")), p.name

    # 3. Existing file (.xml, pob.txt, share-code.txt, etc.)
    if p.is_file():
        display = p.parent.name if p.stem.lower() in {"pob", "share-code"} else p.stem
        return _decode_text_payload(p.read_text(encoding="utf-8")), display

    # 4. Build name lookup across vault + local PoB Builds folder
    if not raw.startswith("<"):
        needle = raw.lower().removesuffix(".xml")
        builds = list_available_builds()
        exact = [
            b for b in builds
            if b["name"].lower() == needle or Path(b["path"]).stem.lower() == needle
        ]
        if len(exact) == 1:
            hit = Path(exact[0]["path"])
            return _decode_text_payload(hit.read_text(encoding="utf-8")), exact[0]["name"]
        if len(exact) > 1:
            vault_hits = [b for b in exact if b["source"] == "vault"]
            chosen = Path((vault_hits or exact)[0]["path"])
            return _decode_text_payload(chosen.read_text(encoding="utf-8")), (vault_hits or exact)[0]["name"]

        partial = [b for b in builds if needle in b["name"].lower()]
        if len(partial) == 1:
            hit = Path(partial[0]["path"])
            return _decode_text_payload(hit.read_text(encoding="utf-8")), partial[0]["name"]
        if len(partial) > 1:
            matches = ", ".join(f"{b['name']} ({b['source']})" for b in partial[:6])
            raise ValueError(f"Ambiguous build name '{source}'. Matches: {matches}")

    # 5. Raw XML or raw share code
    try:
        return _decode_text_payload(raw), "Build"
    except Exception as exc:
        raise FileNotFoundError(
            f"Could not resolve '{source}' as a PoB file, build name, pobb.in URL, XML, or share code."
        ) from exc
