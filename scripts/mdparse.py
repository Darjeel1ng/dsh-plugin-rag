#!/usr/bin/env python3
"""Small Markdown structure parser used by chunking and digest building.

Only what the corpus needs: ATX headings, fenced code blocks, and a section
split that never cuts inside a fence. No CommonMark compliance beyond that.
"""

from __future__ import annotations

import re

HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")
FENCE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")

MAX_TITLE = 200


class Section:
    __slots__ = ("level", "title", "path", "start", "end", "text", "in_fence")

    def __init__(self, level: int, title: str, path: tuple[str, ...], start: int):
        self.level = level
        self.title = title[:MAX_TITLE]
        self.path = tuple(p[:MAX_TITLE] for p in path)
        self.start = start
        self.end = start
        self.text = ""
        self.in_fence = False

    def as_dict(self) -> dict:
        return {
            "level": self.level,
            "title": self.title,
            "heading_path": " > ".join(self.path),
            "start": self.start,
            "end": self.end,
        }


def split_sections(text: str) -> list[Section]:
    """Split a Markdown document into heading-delimited sections.

    The first section is the preamble (level 0, empty title) when the document
    starts with content before any heading. Offsets are character offsets into
    ``text``.
    """
    lines = text.splitlines(keepends=True)
    sections: list[Section] = []
    stack: list[tuple[int, str]] = []
    current = Section(0, "", (), 0)
    offset = 0
    fence = None
    for line in lines:
        stripped = line.rstrip("\r\n")
        m = FENCE_RE.match(stripped)
        if m:
            marker = m.group(1)
            if fence is None:
                fence = marker[0] * 3
                current.in_fence = current.in_fence or True
            elif stripped.strip().startswith(fence):
                fence = None
        if fence is None:
            h = HEADING_RE.match(stripped)
            if h:
                current.end = offset
                current.text = text[current.start:current.end]
                sections.append(current)
                level = len(h.group(1))
                title = h.group(2).strip()
                while stack and stack[-1][0] >= level:
                    stack.pop()
                stack.append((level, title))
                path = tuple(t for _, t in stack)
                current = Section(level, title, path, offset)
        offset += len(line)
    current.end = len(text)
    current.text = text[current.start:current.end]
    sections.append(current)
    return sections


def heading_lines(text: str, max_headings: int = 40) -> list[dict]:
    """Flat list of headings with line numbers (cheap digest view)."""
    out = []
    fence = None
    for lineno, line in enumerate(text.splitlines(), 1):
        stripped = line.rstrip()
        m = FENCE_RE.match(stripped)
        if m:
            if fence is None:
                fence = m.group(1)[0] * 3
            elif stripped.strip().startswith(fence):
                fence = None
            continue
        if fence is not None:
            continue
        h = HEADING_RE.match(stripped)
        if h:
            out.append({"level": len(h.group(1)), "title": h.group(2).strip()[:MAX_TITLE],
                        "line": lineno})
            if len(out) >= max_headings:
                break
    return out


COMMAND_PREFIXES = (
    "npm ", "npx ", "pnpm ", "yarn ", "bun ", "node ", "deno ", "git ", "dsh ",
    "docker ", "docker-compose ", "pip ", "pip3 ", "python ", "python3 ", "uv ",
    "cargo ", "go ", "make ", "curl ", "wget ", "brew ", "apt ", "apt-get ",
    "winget ", "choco ", "scoop ", "powershell ", "pwsh ", "./", "bunx ",
    "pnpx ", "nvm ", "conda ", "uvx ",
)


def command_lines(text: str, max_lines: int = 15) -> list[str]:
    """Shell-looking lines from fenced code blocks (digest aid for QA queries)."""
    out: list[str] = []
    fence = None
    for line in text.splitlines():
        stripped = line.strip()
        m = FENCE_RE.match(line)
        if m:
            if fence is None:
                fence = m.group(1)[0] * 3
            elif stripped.startswith(fence):
                fence = None
            continue
        if fence is None or not stripped or len(stripped) > 200:
            continue
        low = stripped.lstrip("$ ").lower()
        if low.startswith(COMMAND_PREFIXES):
            out.append(stripped)
            if len(out) >= max_lines:
                break
    return out
