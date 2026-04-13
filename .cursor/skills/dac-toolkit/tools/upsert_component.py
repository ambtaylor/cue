"""MCP tool: dac_upsert_component — Add or update a component inside a container.

Parses the DSL, finds the parent container block, and adds or updates
a component declaration inside it.

See: docs/_ai_system/standards/dac-architecture.md §9
"""

from __future__ import annotations

import logging
from typing import Any

from mcp.server.fastmcp import FastMCP

import _dsl_parser as dsl
import _structurizr_cli as cli

logger = logging.getLogger(__name__)


def _build_component_line(
    variable: str,
    name: str,
    description: str,
    technology: str,
    tags: str,
    indent: str,
) -> str:
    return (
        f'{indent}{variable} = component "{name}" '
        f'"{description}" "{technology}" "{tags}"'
    )


def register(mcp: FastMCP) -> None:
    """Register dac_upsert_component tool on the MCP server."""

    @mcp.tool()
    def dac_upsert_component(
        file_path: str,
        container_variable: str,
        variable: str,
        name: str,
        description: str,
        technology: str,
        tags: str,
    ) -> dict[str, Any]:
        """Add or update a component inside a container in workspace.dsl.

        The parent container must already exist and have a block body
        (curly braces).  If the container is inline, it will be converted
        to a block container first.

        Args:
            file_path: Absolute path to the workspace.dsl file.
            container_variable: Variable name of the parent container.
            variable: camelCase variable name for the component.
            name: Display name.
            description: One-line description.
            technology: Technology stack label.
            tags: Comma-separated tag string (e.g. "Agent,IP").

        Returns:
            A dict with status and the action taken.
        """
        try:
            content = dsl.read_dsl(file_path)
        except FileNotFoundError as exc:
            return {"status": "error", "error": str(exc)}

        lines = content.splitlines()
        c_start, c_end = dsl.find_container_block(lines, container_variable)
        if c_start < 0:
            return {
                "status": "error",
                "error": f"Container '{container_variable}' not found in DSL",
            }

        if c_start == c_end and "{" not in lines[c_start]:
            lines[c_start] = lines[c_start].rstrip() + " {"
            container_indent = dsl.detect_indent(lines, c_start)
            lines.insert(c_start + 1, container_indent + "}")
            c_end = c_start + 1

        existing = dsl.find_element_line(lines, "component", variable)
        if existing is not None and c_start <= existing <= c_end:
            indent = dsl.detect_indent(lines, existing)
            lines[existing] = _build_component_line(
                variable, name, description, technology, tags, indent
            )
            dsl.write_dsl(file_path, "\n".join(lines) + "\n")
            action = "updated"
        else:
            component_indent = dsl.detect_indent(lines, c_start) + "    "
            new_line = _build_component_line(
                variable, name, description, technology, tags, component_indent
            )
            lines.insert(c_end, new_line)

            dsl.write_dsl(file_path, "\n".join(lines) + "\n")
            action = "created"

        result: dict[str, Any] = {"status": "ok", "data": {"action": action, "variable": variable}}
        warnings = cli.post_mutation_validate(file_path)
        if warnings:
            result["data"]["validation_warnings"] = warnings
        return result
