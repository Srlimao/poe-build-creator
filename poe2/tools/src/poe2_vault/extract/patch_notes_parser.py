"""Deduplicated HTML tree parser and Markdown writer for PoE2 patch notes."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from typing import Any


class PatchHTMLParser(HTMLParser):
    """Parse only the first `div.user-content` block into structured sections."""

    def __init__(self) -> None:
        super().__init__()
        self.cap = False
        self.done = False
        self.depth = 0
        self.in_h = 0
        self.h_buf: list[str] = []
        self.title = ""
        self.h2 = ""
        self.h3 = ""
        self.sections: list[dict[str, Any]] = []
        self.li_stack: list[dict[str, Any]] = []
        self.in_p = False
        self.p_buf: list[str] = []

    def _cur_sec(self) -> dict[str, Any]:
        if not self.sections:
            self.sections.append({"h2": "", "h3": "", "intros": [], "items": []})
        return self.sections[-1]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.done:
            return
        cls = dict(attrs).get("class") or ""
        if tag == "div" and "user-content" in cls.split() and not self.cap:
            self.cap, self.depth = True, 1
            return
        if not self.cap:
            return
        if tag == "div":
            self.depth += 1
        elif tag in ("h1", "h2", "h3", "h4"):
            self.in_h, self.h_buf = int(tag[1]), []
        elif tag == "li":
            self.li_stack.append({"parts": [], "children": []})
        elif tag == "p":
            if self.li_stack:
                self.li_stack[-1]["parts"].append(" ")
            else:
                self.in_p, self.p_buf = True, []
        elif tag == "br" and self.li_stack:
            self.li_stack[-1]["parts"].append(" ")

    def handle_endtag(self, tag: str) -> None:
        if not self.cap:
            return
        if tag == "div":
            self.depth -= 1
            if self.depth == 0:
                self.cap, self.done = False, True
        elif tag in ("h1", "h2", "h3", "h4") and self.in_h:
            txt = " ".join("".join(self.h_buf).split()).strip()
            if self.in_h == 1 and not self.title:
                self.title = txt
            elif self.in_h == 2:
                self.h2, self.h3 = txt, ""
                self.sections.append({"h2": txt, "h3": "", "intros": [], "items": []})
            elif self.in_h == 3:
                self.h3 = txt
                self.sections.append({"h2": self.h2, "h3": txt, "intros": [], "items": []})
            self.in_h = 0
        elif tag == "li" and self.li_stack:
            node = self.li_stack.pop()
            item = {"text": " ".join("".join(node["parts"]).split()).strip(), "children": node["children"]}
            if item["text"] or item["children"]:
                (self.li_stack[-1]["children"] if self.li_stack else self._cur_sec()["items"]).append(item)
        elif tag == "p" and self.in_p and not self.li_stack:
            txt = " ".join("".join(self.p_buf).split()).strip()
            if txt:
                self._cur_sec()["intros"].append(txt)
            self.in_p = False

    def handle_data(self, data: str) -> None:
        if not self.cap:
            return
        if self.in_h:
            self.h_buf.append(data)
        elif self.li_stack:
            self.li_stack[-1]["parts"].append(data)
        elif self.in_p:
            self.p_buf.append(data)


def write_patch_markdown(patch_ver: str, title: str, sections: list[dict[str, Any]], out_md: Path) -> None:
    """Emit clean Obsidian-compatible Markdown for the full patch notes."""
    lines = [
        "---",
        f"title: PoE2 Patch {patch_ver} Full Notes",
        "tags:",
        "  - poe2",
        "  - patch-notes",
        "  - release",
        "updated: 2026-12-08",
        "---",
        "",
        f"# {title or patch_ver}",
        "",
    ]

    def _emit_li(items: list[dict[str, Any]], indent: int = 0) -> None:
        for it in items:
            lines.append(f"{'  ' * indent}- {it['text']}")
            if it["children"]:
                _emit_li(it["children"], indent + 1)

    last_h2 = ""
    for sec in sections:
        if sec["h2"] and sec["h2"] != last_h2:
            lines.extend([f"## {sec['h2']}", ""])
            last_h2 = sec["h2"]
        if sec["h3"]:
            lines.extend([f"### {sec['h3']}", ""])
        for p in sec["intros"]:
            lines.extend([p, ""])
        _emit_li(sec["items"])
        if sec["items"]:
            lines.append("")
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines), encoding="utf-8")
