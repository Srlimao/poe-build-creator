"""Extract PoE2 crafting datasets: essences, liquid emotions, augments (runes/soul cores), and tags."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from poe2_vault.extract.lua_loader import create_pob_lua_runtime, eval_lua_file
from poe2_vault.paths import POB_SRC_ROOT, PROCESSED_ROOT, RAW_REPOE_ROOT


def _copy_repoe(raw_repoe: Path, filename: str) -> Any:
    path = raw_repoe / filename
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def extract_crafting(
    pob_src: Path = POB_SRC_ROOT,
    raw_repoe: Path = RAW_REPOE_ROOT,
    out_root: Path = PROCESSED_ROOT,
    use_pob: bool = True,
) -> dict[str, int]:
    """Extract PoE2 essences, liquid emotions, augments, item classes, and tags."""
    out_dir = out_root / "crafting"
    out_dir.mkdir(parents=True, exist_ok=True)
    data_dir = pob_src / "src" / "Data"
    has_pob = use_pob and (data_dir / "Global.lua").is_file()
    lua = create_pob_lua_runtime(pob_src) if has_pob else None

    essences = eval_lua_file(lua, data_dir / "Essence.lua") if lua and (data_dir / "Essence.lua").is_file() else {}
    (out_dir / "essences.json").write_text(json.dumps(essences, indent=2), encoding="utf-8")

    emotions = eval_lua_file(lua, data_dir / "LiquidEmotions.lua") if lua and (data_dir / "LiquidEmotions.lua").is_file() else {}
    (out_dir / "liquid_emotions.json").write_text(json.dumps(emotions, indent=2), encoding="utf-8")

    repoe_augments = _copy_repoe(raw_repoe, "augments.json")
    (out_dir / "augments.json").write_text(json.dumps(repoe_augments, indent=2), encoding="utf-8")

    item_classes = _copy_repoe(raw_repoe, "item_classes.json")
    tags = _copy_repoe(raw_repoe, "tags.json")
    tag_details = _copy_repoe(raw_repoe, "tag_details.json")
    (out_dir / "item_classes_tags.json").write_text(
        json.dumps({"item_classes": item_classes, "tags": tags, "tag_details": tag_details}, indent=2),
        encoding="utf-8",
    )

    return {
        "essences": len(essences) if isinstance(essences, dict) else 0,
        "liquid_emotions": len(emotions) if isinstance(emotions, dict) else 0,
        "augments": len(repoe_augments) if isinstance(repoe_augments, dict) else 0,
    }
