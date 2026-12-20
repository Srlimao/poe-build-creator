"""Tests for PoB2 dirty-repo sync recovery, version detection, and update_pob2.py CLI."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from poe2_vault.paths import VAULT_ROOT
from poe2_vault.pob.pluto_desugar import desugar_pob2_lua
from poe2_vault.sync.pob_fetcher import _detect_versions, sync_pob_source


def _git(cwd: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout.strip()


def test_sync_pob_source_resets_dirty_repo_and_preserves_headless_user(tmp_path: Path) -> None:
    remote = tmp_path / "remote.git"
    work = tmp_path / "work"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
    subprocess.run(["git", "clone", str(remote), str(work)], check=True, capture_output=True)
    _git(work, "config", "user.email", "test@example.com")
    _git(work, "config", "user.name", "Test")
    _git(work, "checkout", "-b", "dev")

    (work / "manifest.xml").write_text('<PoBVersion><Version number="0.24.0"/></PoBVersion>', encoding="utf-8")
    (work / "src").mkdir(parents=True)
    (work / "src" / "GameVersions.lua").write_text('treeVersionList = { "0_5", "1_0" }', encoding="utf-8")
    _git(work, "add", ".")
    _git(work, "commit", "-m", "v0.24.0")
    _git(work, "push", "-u", "origin", "dev")

    local_clone = tmp_path / "pob-src"
    subprocess.run(["git", "clone", "--depth", "1", "--branch", "dev", str(remote), str(local_clone)], check=True, capture_output=True)

    # Simulate dirty overlay + preserved .headless_user/
    (local_clone / "manifest.xml").write_text('<PoBVersion><Version number="0.25.0"/></PoBVersion>', encoding="utf-8")
    (local_clone / "src" / "stale_untracked.lua").write_text("-- leftover", encoding="utf-8")
    headless_file = local_clone / ".headless_user" / "Settings.xml"
    headless_file.parent.mkdir(parents=True, exist_ok=True)
    headless_file.write_text("<Settings/>", encoding="utf-8")

    pre = _detect_versions(local_clone)
    assert pre["dirty"] == "true"
    assert pre["branch"] == "dev"

    # Advance remote to 0.26.0
    (work / "manifest.xml").write_text('<PoBVersion><Version number="0.26.0"/></PoBVersion>', encoding="utf-8")
    _git(work, "add", "manifest.xml")
    _git(work, "commit", "-m", "v0.26.0")
    _git(work, "push", "origin", "dev")

    after = sync_pob_source(use_local=False, branch="dev", reset_dirty=True, pob_src=local_clone, repo_url=str(remote))
    assert after["pob_version"] == "0.26.0"
    assert after["latest_tree_version"] == "1_0"
    assert after["dirty"] == "false"
    assert after["source_mode"] == "github:dev"
    assert not (local_clone / "src" / "stale_untracked.lua").exists()
    assert headless_file.read_text(encoding="utf-8") == "<Settings/>"


def test_update_pob2_check_json_cli() -> None:
    res = subprocess.run(
        ["uv", "run", "--project", "poe2/tools", "python", "poe2/scripts/update_pob2.py", "--check", "--json"],
        cwd=VAULT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode in (0, 2), res.stderr
    payload = json.loads(res.stdout)
    assert "before" in payload
    assert "sources" in payload
    assert "has_updates" in payload


def test_pluto_desugar_safe_method_call_and_spaced_continue_label() -> None:
    import lupa.luajit21 as lj

    lua_src = '\n'.join([
        'local function normalize(tradeName)',
        '  return (tradeName and (tradeName:match("^(.-)%s+%d+$") or tradeName))?.:lower()',
        'end',
        'local function loop_test()',
        '  local sum = 0',
        '  for i = 1, 3 do',
        '    if i == 2 then goto continue end',
        '    sum = sum + i',
        '    :: continue ::',
        '  end',
        '  return sum, normalize("Headhunter 12"), normalize(nil)',
        'end',
        'return loop_test()',
    ])
    desugared = desugar_pob2_lua(lua_src)
    assert ":: continue ::" in desugared
    lua = lj.LuaRuntime(unpack_returned_tuples=True)
    res = lua.execute(desugared)
    assert res[0] == 4
    assert res[1] == "headhunter"
    assert res[2] is None
