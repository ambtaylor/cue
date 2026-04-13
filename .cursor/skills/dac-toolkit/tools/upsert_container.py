"""MCP tool: dac_upsert_container — Add or update a container in workspace.dsl.

Parses the DSL, finds or creates a container declaration within the model
section, and writes the result back.

See: docs/_ai_system/standards/dac-architecture.md
"""

from __future__ import annotations

import logging
import re
from typing import Any

from mcp.server.fastmcp import FastMCP

import _dsl_parser as dsl
import _structurizr_cli as cli

logger = logging.getLogger(__name__)


def _build_container_line(
    variable: str,
    name: str,
    description: str,
    technology: str,
    tags: str,
    indent: str,
    *,
    has_block: bool = False,
) -> str:
    suffix = " {" if has_block else ""
    return (
        f'{indent}{variable} = container "{name}" '
        f'"{description}" "{technology}" "{tags}"{suffix}'
    )


def register(mcp: FastMCP) -> None:
    """Register dac_upsert_container tool on the MCP server."""

    @mcp.tool()
    def dac_upsert_container(
        file_path: str,
        variable: str,
        name: str,
        description: str,
        technology: str,
        tags: str,
        group: str | None = None,
    ) -> dict[str, Any]:
        """Add or update a container declaration in a workspace.dsl file.

        If a container with the given variable name exists, it is updated
        in place.  Otherwise a new declaration is appended to the model
        section (inside the specified group if provided).

        Args:
            file_path: Absolute path to the workspace.dsl file.
            variable: camelCase variable name for the container.
            name: Display name (quoted in DSL).
            description: One-line description.
            technology: Technology stack label.
            tags: Comma-separated tag string (e.g. "Service,Internal").
            group: Optional group name to place the container in.

        Returns:
            A dict with status and the action taken (created/updated).
        """
        try:
            content = dsl.read_dsl(file_path)
        except FileNotFoundError as exc:
            return {"status": "error", "error": str(exc)}

        lines = content.splitlines()
        model_start, model_end = dsl.find_model_section(lines)
        if model_start < 0:
            return {"status": "error", "error": "No model section found in DSL"}

        existing = dsl.find_element_line(lines, "container", variable)
        if existing >= 0:
            indent = dsl.detect_indent(lines, existing)
            old_line = lines[existing]
            has_block = "{" in old_line
            lines[existing] = _build_container_line(
                variable, name, description, technology, tags, indent,
                has_block=has_block,
            )
            dsl.write_dsl(file_path, "\n".join(lines) + "\n")
            action = "updated"
        else:
            indent = dsl.detect_indent(lines, model_start + 1)
            if not indent.strip() == "" or len(indent) < 4:
                indent = "        "

            new_line = _build_container_line(
                variable, name, description, technology, tags, indent
            )

            if group:
                group_pattern = re.compile(rf'group\s+"{re.escape(group)}"')
                insert_at = None
                depth = 0
                for i in range(model_start, model_end + 1):
                    if group_pattern.search(lines[i]):
                        depth = lines[i].count("{") - lines[i].count("}")
                        for j in range(i + 1, model_end + 1):
                            depth += lines[j].count("{") - lines[j].count("}")
                            if depth <= 0:
                                insert_at = j
                                break
                        break
                if insert_at is not None:
                    lines.insert(insert_at, new_line)
                else:
                    lines.insert(model_end, new_line)
            else:
                lines.insert(model_end, new_line)

            dsl.write_dsl(file_path, "\n".join(lines) + "\n")
            action = "created"

        result: dict[str, Any] = {"status": "ok", "data": {"action": action, "variable": variable}}
        warnings = cli.post_mutation_validate(file_path)
        if warnings:
            result["data"]["validation_warnings"] = warnings
        return result
