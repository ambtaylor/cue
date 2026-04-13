"""Shared DSL mutation utilities for dac-toolkit tools.

Provides helpers to locate structural positions (model section, container
blocks, relationship sections) and safely read/write DSL files.  Used by
upsert_container, upsert_component, define_relationship, and remove_element.

Reading/parsing is handled by the Structurizr CLI via _structurizr_cli.py.
"""

from __future__ import annotations

import re
from pathlib import Path

_MODEL_RE = re.compile(r"^\s*model\s*\{")


def read_dsl(file_path: str) -> str:
    """Read DSL file content; raises FileNotFoundError if missing."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    return path.read_text(encoding="utf-8")


def write_dsl(file_path: str, content: str) -> None:
    """Write DSL content back to file."""
    Path(file_path).write_text(content, encoding="utf-8")


def find_model_section(lines: list[str]) -> tuple[int, int]:
    """Return (start, end) line indices of the model { ... } block.

    Returns (-1, -1) if not found.
    """
    start = -1
    depth = 0
    for i, line in enumerate(lines):
        if _MODEL_RE.match(line):
            start = i
            depth = line.count("{") - line.count("}")
            continue
        if start >= 0:
            depth += line.count("{") - line.count("}")
            if depth <= 0:
                return start, i
    return -1, -1


def find_container_block(
    lines: list[str], variable: str
) -> tuple[int, int]:
    """Return (start, end) line indices of a container block by variable name.

    Handles both inline containers (no brace) and block containers (with
    nested components).  Returns (-1, -1) if not found.
    """
    pattern = re.compile(rf"\b{re.escape(variable)}\s*=\s*container\b")
    for i, line in enumerate(lines):
        if pattern.search(line):
            if "{" not in line:
                return i, i
            depth = line.count("{") - line.count("}")
            for j in range(i + 1, len(lines)):
                depth += lines[j].count("{") - lines[j].count("}")
                if depth <= 0:
                    return i, j
            return i, len(lines) - 1
    return -1, -1


def find_element_line(
    lines: list[str], element_type: str, variable: str
) -> int:
    """Return the line index where a container/component/person is declared.

    Returns -1 if not found.
    """
    pattern = re.compile(
        rf"\b{re.escape(variable)}\s*=\s*{re.escape(element_type)}\b"
    )
    for i, line in enumerate(lines):
        if pattern.search(line):
            return i
    return -1


def find_relationship_line(
    lines: list[str], source: str, destination: str
) -> int:
    """Return the line index of a specific relationship, or -1."""
    pattern = re.compile(
        rf"\b{re.escape(source)}\s*->\s*{re.escape(destination)}\b"
    )
    for i, line in enumerate(lines):
        if pattern.search(line):
            return i
    return -1


def collect_relationships_for(
    lines: list[str], variable: str
) -> list[int]:
    """Return line indices of all relationships referencing a variable."""
    pattern = re.compile(rf"\b{re.escape(variable)}\b.*->|->.*\b{re.escape(variable)}\b")
    return [i for i, line in enumerate(lines) if pattern.search(line)]


def detect_indent(lines: list[str], reference_line: int) -> str:
    """Detect indentation at a given line to keep formatting consistent."""
    if 0 <= reference_line < len(lines):
        line = lines[reference_line]
        return line[: len(line) - len(line.lstrip())]
    return "        "
