"""Preserve and resolve slim self-contained PoB2 headless calculation engine snapshots."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from poe2_vault.paths import BUILDS_POE2_ROOT, ENGINE_SNAPSHOTS_ROOT, POB_SRC_ROOT
from poe2_vault.sync.pob_fetcher import _detect_versions

_CORE_ENGINE_FILES = (
    "HeadlessWrapper.lua",
    "Launch.lua",
    "GameVersions.lua",
    "Modules/CalcOffence.lua",
    "Modules/CalcDefence.lua",
    "Modules/CalcPerform.lua",
    "Modules/ModParser.lua",
)


def _sanitize_id(raw: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", raw).strip("_") or "snapshot"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _dir_size_mb(root: Path) -> float:
    total = sum(f.stat().st_size for f in root.rglob("*") if f.is_file())
    return round(total / 1_000_000, 2)


def _registry_path(snapshots_root: Path) -> Path:
    return snapshots_root / "snapshots.json"


def _read_registry(snapshots_root: Path) -> dict[str, Any]:
    reg_path = _registry_path(snapshots_root)
    if reg_path.is_file():
        data = json.loads(reg_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    return {"latest": None, "snapshots": []}


def list_engine_snapshots(snapshots_root: Path = ENGINE_SNAPSHOTS_ROOT) -> list[dict[str, Any]]:
    """Return metadata for all preserved PoB2 calculation engine snapshots."""
    reg = _read_registry(snapshots_root)
    rows = reg.get("snapshots") or []
    return [r for r in rows if isinstance(r, dict) and (snapshots_root / str(r.get("id", "")) / "src" / "HeadlessWrapper.lua").is_file()]


def save_engine_snapshot(
    pob_src: Path = POB_SRC_ROOT,
    snapshots_root: Path = ENGINE_SNAPSHOTS_ROOT,
    verify: bool = True,
) -> dict[str, Any]:
    """Copy minimal PoB2 calculation engine runtime + Lua tables into a self-contained snapshot."""
    src_dir = pob_src / "src"
    if not (src_dir / "HeadlessWrapper.lua").is_file():
        raise FileNotFoundError(f"HeadlessWrapper.lua not found in {src_dir}; run `poe2-sync` first.")

    versions = _detect_versions(pob_src)
    pob_ver = versions.get("pob_version", "unknown")
    tree_ver = versions.get("latest_tree_version", "0_5")
    commit = versions.get("commit", "local")
    snapshot_id = _sanitize_id(f"{pob_ver}-{tree_ver}-{commit}")

    dest = snapshots_root / snapshot_id
    dest_src = dest / "src"
    dest_rt = dest / "runtime" / "lua"
    if dest.exists():
        shutil.rmtree(dest)
    dest_src.mkdir(parents=True, exist_ok=True)
    dest_rt.mkdir(parents=True, exist_ok=True)

    for folder in ("Modules", "Classes", "Data"):
        src_folder = src_dir / folder
        if src_folder.is_dir():
            shutil.copytree(src_folder, dest_src / folder, dirs_exist_ok=True)

    for lua_file in src_dir.glob("*.lua"):
        shutil.copy2(lua_file, dest_src / lua_file.name)

    for manifest_src in (pob_src / "manifest.xml", src_dir / "manifest.xml"):
        if manifest_src.is_file():
            shutil.copy2(manifest_src, dest / "manifest.xml")
            break

    rt_src = pob_src / "runtime" / "lua"
    if rt_src.is_dir():
        shutil.copytree(rt_src, dest_rt, dirs_exist_ok=True)

    tree_root = src_dir / "TreeData"
    if tree_root.is_dir():
        for sub in sorted(tree_root.iterdir()):
            if not sub.is_dir():
                continue
            copied_any = False
            for fname in ("tree.lua", "tree.json"):
                tf = sub / fname
                if tf.is_file():
                    dest_sub = dest_src / "TreeData" / sub.name
                    dest_sub.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(tf, dest_sub / fname)
                    copied_any = True
            if copied_any and (sub / "legion").is_dir():
                shutil.copytree(sub / "legion", dest_src / "TreeData" / sub.name / "legion", dirs_exist_ok=True)

    checksums: dict[str, str] = {}
    for rel in _CORE_ENGINE_FILES:
        fpath = dest_src / rel
        if fpath.is_file():
            checksums[rel] = _sha256_file(fpath)

    verified = False
    smoke_check: dict[str, Any] = {}
    smoke_xml = BUILDS_POE2_ROOT / "_smoke-test" / "pob.xml"
    if verify and smoke_xml.is_file():
        from poe2_vault.pob.headless_runner import calculate_build

        res = calculate_build(smoke_xml.read_text(encoding="utf-8"), name="SnapshotVerify", pob_src=dest)
        dps = float((res.get("offence") or {}).get("CombinedDPS", 0))
        life = float((res.get("defence") or {}).get("Life", 0))
        ehp = float((res.get("defence") or {}).get("TotalEHP", 0))
        if dps <= 0 or life <= 0:
            raise RuntimeError(f"Snapshot verification failed: DPS={dps}, Life={life}")
        verified = True
        smoke_check = {"CombinedDPS": dps, "Life": life, "TotalEHP": ehp}

    entry: dict[str, Any] = {
        "id": snapshot_id,
        "pob_version": pob_ver,
        "tree_version": tree_ver,
        "commit": commit,
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "size_mb": _dir_size_mb(dest),
        "verified": verified,
        "smoke_check": smoke_check,
        "checksums": checksums,
        "path": str(dest),
    }

    snapshots_root.mkdir(parents=True, exist_ok=True)
    reg = _read_registry(snapshots_root)
    existing = [r for r in (reg.get("snapshots") or []) if isinstance(r, dict) and r.get("id") != snapshot_id]
    existing.append(entry)
    reg = {"latest": snapshot_id, "snapshots": existing}
    _registry_path(snapshots_root).write_text(json.dumps(reg, indent=2), encoding="utf-8")
    return entry


def resolve_engine_root(
    engine: str = "auto",
    pob_src: Path = POB_SRC_ROOT,
    snapshots_root: Path = ENGINE_SNAPSHOTS_ROOT,
) -> Path:
    """Resolve PoB2 calculation engine path (`auto|live|snapshot|<snapshot_id>`)."""
    mode = (engine or "auto").strip()
    live_ready = (pob_src / "src" / "HeadlessWrapper.lua").is_file()

    if mode == "live":
        if not live_ready:
            raise FileNotFoundError(f"Live PoB2 engine not found at {pob_src}; run `poe2-sync` or pass `--engine snapshot`.")
        return pob_src

    snapshots = list_engine_snapshots(snapshots_root)
    verified_snaps = [s for s in snapshots if s.get("verified")]
    pick_snap = (verified_snaps or snapshots)[-1] if snapshots else None

    if mode == "snapshot":
        if not pick_snap:
            raise FileNotFoundError(f"No PoB2 engine snapshot found under {snapshots_root}; run `poe2-pob engine-snapshot`.")
        return snapshots_root / str(pick_snap["id"])

    if mode == "auto":
        if live_ready:
            return pob_src
        if pick_snap:
            return snapshots_root / str(pick_snap["id"])
        raise FileNotFoundError(f"Neither live PoB2 ({pob_src}) nor snapshot ({snapshots_root}) is available.")

    candidate = snapshots_root / mode
    if (candidate / "src" / "HeadlessWrapper.lua").is_file():
        return candidate
    explicit = Path(mode)
    if (explicit / "src" / "HeadlessWrapper.lua").is_file():
        return explicit
    raise FileNotFoundError(f"Unknown engine snapshot '{mode}' under {snapshots_root}.")
