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
            prev = code[max(0, m.start() - 10):m.start()]
            nxt = code[m.end():m.end() + 6]
            if prev.rstrip().endswith("::") or nxt.lstrip().startswith("::") or re.search(r"\bgoto\s+$", prev):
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


def _quoted_mask(text: str) -> list[bool]:
    """Return per-character mask indicating characters inside single/double-quoted strings."""
    mask = [False] * len(text)
    quote: str | None = None
    i = 0
    while i < len(text):
        ch = text[i]
        if quote:
            mask[i] = True
            if ch == "\\" and i + 1 < len(text):
                i += 1
                mask[i] = True
            elif ch == quote:
                quote = None
        elif ch in ('"', "'"):
            quote = ch
            mask[i] = True
        i += 1
    return mask


def _find_lhs_start(line: str, pos: int) -> int:
    quoted = _quoted_mask(line[:pos])
    i = pos - 1
    bracket_depth = 0
    paren_depth = 0
    while i >= 0:
        if quoted[i]:
            i -= 1
            continue
        ch = line[i]
        if ch == "]":
            bracket_depth += 1
        elif ch == "[":
            if bracket_depth == 0 and paren_depth == 0:
                break
            bracket_depth -= 1
        elif ch == ")":
            paren_depth += 1
        elif ch == "(":
            if paren_depth == 0 and bracket_depth == 0:
                break
            paren_depth -= 1
        elif bracket_depth == 0 and paren_depth == 0 and not (ch.isalnum() or ch in "._:"):
            break
        i -= 1
    return i + 1


def _find_balanced_end(line: str, open_idx: int, open_ch: str, close_ch: str) -> int:
    """Return index right after the matching `close_ch`, or -1 if unbalanced."""
    if open_idx >= len(line) or line[open_idx] != open_ch:
        return -1
    depth = 1
    quote: str | None = None
    j = open_idx + 1
    while j < len(line) and depth > 0:
        ch = line[j]
        if quote:
            if ch == "\\" and j + 1 < len(line):
                j += 2
                continue
            if ch == quote:
                quote = None
        elif ch in ('"', "'"):
            quote = ch
        elif ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
        j += 1
    return j if depth == 0 else -1


def _desugar_safe_nav(line: str) -> str:
    """Rewrite Pluto `lhs?.field`, `lhs?.[expr]`, `lhs?:method(...)`, and `lhs?.:method(...)`."""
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
        if line[i:i + 3] == "?.:" or line[i:i + 2] == "?:":
            op_len = 3 if line[i:i + 3] == "?.:" else 2
            lhs_start = _find_lhs_start(line, i)
            lhs = line[lhs_start:i]
            if lhs:
                rhs_start = i + op_len
                m_id = re.match(r"[A-Za-z_][A-Za-z0-9_]*", line[rhs_start:])
                if m_id:
                    ident = m_id.group(0)
                    arg_open = rhs_start + len(ident)
                    while arg_open < len(line) and line[arg_open].isspace():
                        arg_open += 1
                    arg_end = _find_balanced_end(line, arg_open, "(", ")")
                    if arg_end != -1:
                        args = line[arg_open + 1:arg_end - 1]
                        repl = f"((function(_v) return _v and _v:{ident}({args}) end)({lhs}))"
                        line = line[:lhs_start] + repl + line[arg_end:]
                        i = lhs_start + len(repl)
                        continue
        if line[i:i + 2] == "?.":
            lhs_start = _find_lhs_start(line, i)
            lhs = line[lhs_start:i]
            if lhs:
                rhs_start = i + 2
                is_call_or_paren = "(" in lhs
                if rhs_start < len(line) and line[rhs_start] == "[":
                    end_idx = _find_balanced_end(line, rhs_start, "[", "]")
                    if end_idx != -1:
                        inner = line[rhs_start + 1:end_idx - 1]
                        repl = (
                            f"((function(_v) return _v and _v[{inner}] end)({lhs}))"
                            if is_call_or_paren
                            else f"({lhs} and {lhs}[{inner}])"
                        )
                        line = line[:lhs_start] + repl + line[end_idx:]
                        i = lhs_start + len(repl)
                        continue
                m_id = re.match(r"[A-Za-z_][A-Za-z0-9_]*", line[rhs_start:])
                if m_id:
                    ident = m_id.group(0)
                    repl = (
                        f"((function(_v) return _v and _v.{ident} end)({lhs}))"
                        if is_call_or_paren
                        else f"({lhs} and {lhs}.{ident})"
                    )
                    line = line[:lhs_start] + repl + line[rhs_start + len(ident):]
                    i = lhs_start + len(repl)
                    continue
        i += 1
    return line


def desugar_pob2_lua(code: str) -> str:
    """Rewrite PoB2 SimpleGraphic/Pluto extensions (`+=`, `-=`, `..=`, `?.`, `?:`, `|x|->`, `continue`) to LuaJIT."""
    code = _desugar_continues(code)
    if "+=" not in code and "-=" not in code and "..=" not in code and "?." not in code and "?:" not in code and "->" not in code:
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
            if "?." in line or "?:" in line:
                line = _desugar_safe_nav(line)
            if "+=" in line or "-=" in line or "..=" in line:
                line = _COMPOUND_RE.sub(_repl, line)
        out_lines.append(line)
    return "".join(out_lines)
