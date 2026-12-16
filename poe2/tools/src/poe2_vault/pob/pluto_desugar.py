"""Rewrite PoB2 Pluto / SimpleGraphic Lua extensions to LuaJIT 2.1 syntax."""

from __future__ import annotations

import re
from typing import Any

_COMPOUND_RE = re.compile(
    r"(\b[A-Za-z_][A-Za-z0-9_.]*(?:\[[^\]]+\])?)\s*(\+=|-=|\.\.=)\s*(.+?)(?=\s*(?:\belseif\b|\belse\b|\bend\b|--|$))"
)
_LAMBDA_RE = re.compile(r"\|([A-Za-z0-9_,\s]*)\|\s*->\s*([^\n}]+?)(?=\s*(?:}|$))")
_LUA_TOKEN_RE = re.compile(
    r"--\[(=*)\[.*?\]\1\]|--[^\n]*|\[(=*)\[.*?\]\2\]|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|\b(?:function|for|while|repeat|until|if|do|end|continue)\b",
    re.S,
)


def _desugar_continues(code: str) -> str:
    """Rewrite Pluto `continue` statements inside loops into LuaJIT `goto` + trailing label."""
    if not re.search(r"(?<![:\w.])continue(?![\w.])", code):
        return code

    stack: list[dict[str, Any]] = []
    edits: list[tuple[int, int, str]] = []
    label_id = 0
    for m in _LUA_TOKEN_RE.finditer(code):
        tok = m.group(0)
        if tok.startswith(("--", '"', "'", "[")):
            continue
        if tok in {"for", "while", "repeat"}:
            stack.append({"kind": "loop", "label": None})
        elif tok in {"function", "if"}:
            stack.append({"kind": "block"})
        elif tok == "do":
            if not stack or stack[-1]["kind"] != "loop":
                stack.append({"kind": "block"})
        elif tok == "continue":
            prev = code[max(0, m.start() - 6):m.start()]
            nxt = code[m.end():m.end() + 2]
            if prev.endswith("::") or nxt.startswith("::") or re.search(r"\bgoto\s+$", prev):
                continue
            for frame in reversed(stack):
                if frame["kind"] == "loop":
                    if frame["label"] is None:
                        label_id += 1
                        frame["label"] = f"_pluto_cont_{label_id}"
                    edits.append((m.start(), m.end(), f"goto {frame['label']}"))
                    break
        elif tok in {"end", "until"}:
            if stack:
                frame = stack.pop()
                if frame["kind"] == "loop" and frame.get("label"):
                    edits.append((m.start(), m.start(), f"::{frame['label']}:: "))

    if not edits:
        return code
    out: list[str] = []
    cur = 0
    for start, end, repl in sorted(edits, key=lambda e: (e[0], e[1])):
        out.append(code[cur:start])
        out.append(repl)
        cur = end
    out.append(code[cur:])
    return "".join(out)


def _find_lhs_start(line: str, pos: int) -> int:
    i = pos - 1
    depth = 0
    while i >= 0:
        ch = line[i]
        if ch == "]":
            depth += 1
        elif ch == "[":
            if depth == 0:
                break
            depth -= 1
        elif depth == 0 and not (ch.isalnum() or ch in "._"):
            break
        i -= 1
    return i + 1


def _desugar_safe_nav(line: str) -> str:
    """Rewrite Pluto `lhs?.field` and `lhs?.[expr]` outside quoted strings."""
    i = 0
    quote: str | None = None
    while i < len(line) - 1:
        ch = line[i]
        if quote:
            if ch == "\\" and i + 1 < len(line):
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ('"', "'"):
            quote = ch
            i += 1
            continue
        if line[i:i + 2] == "?.":
            lhs_start = _find_lhs_start(line, i)
            lhs = line[lhs_start:i]
            if lhs:
                rhs_start = i + 2
                if rhs_start < len(line) and line[rhs_start] == "[":
                    depth = 1
                    j = rhs_start + 1
                    while j < len(line) and depth > 0:
                        if line[j] == "[":
                            depth += 1
                        elif line[j] == "]":
                            depth -= 1
                        j += 1
                    if depth == 0:
                        inner = line[rhs_start + 1:j - 1]
                        repl = f"({lhs} and {lhs}[{inner}])"
                        line = line[:lhs_start] + repl + line[j:]
                        i = lhs_start + len(repl)
                        continue
                m_id = re.match(r"[A-Za-z_][A-Za-z0-9_]*", line[rhs_start:])
                if m_id:
                    ident = m_id.group(0)
                    repl = f"({lhs} and {lhs}.{ident})"
                    line = line[:lhs_start] + repl + line[rhs_start + len(ident):]
                    i = lhs_start + len(repl)
                    continue
        i += 1
    return line


def desugar_pob2_lua(code: str) -> str:
    """Rewrite PoB2 SimpleGraphic/Pluto extensions (`+=`, `-=`, `..=`, `?.`, `|x|->`, `continue`) to LuaJIT."""
    code = _desugar_continues(code)
    if "+=" not in code and "-=" not in code and "..=" not in code and "?." not in code and "->" not in code:
        return code

    def _repl(m: re.Match[str]) -> str:
        lhs, op, rhs = m.group(1), m.group(2)[:-1], m.group(3).strip()
        return f"{lhs} = {lhs} {op} ({rhs})"

    out_lines = []
    for line in code.splitlines(keepends=True):
        stripped = line.lstrip()
        if not stripped.startswith("--"):
            if "->" in line:
                line = _LAMBDA_RE.sub(r"function(\1) return \2 end", line)
            if "?." in line:
                line = _desugar_safe_nav(line)
            if "+=" in line or "-=" in line or "..=" in line:
                line = _COMPOUND_RE.sub(_repl, line)
        out_lines.append(line)
    return "".join(out_lines)
