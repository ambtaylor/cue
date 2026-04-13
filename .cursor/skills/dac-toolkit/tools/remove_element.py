"""MCP tool: dac_remove_element — Remove an element and its relationships.

Removes a container, component, or relationship from the DSL and cleans
up any referencing relationship lines.

See: docs/_ai_system/standards/dac-architecture.md §5
"""

from __future__ import annotations

import logging
from typing import Any

from mcp.server.fastmcp import FastMCP

import _dsl_parser as dsl
import _structurizr_cli as cli

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register dac_remove_element tool on the MCP server."""

    @mcp.tool()
    def dac_remove_element(
        file_path: str,
        element_type: str,
        variable: str,
    ) -> dict[str, Any]:
        """Remove an element and all referencing relationships from workspace.dsl.

        Supports removing containers, components, and relationships.
        For containers with nested components, the entire block (including
        children) is removed.

        Args:
            file_path: Absolute path to the workspace.dsl file.
            element_type: One of "container", "component", "relationship".
            variable: Variable name of the element, or "source->destination"
                for relationships.

        Returns:
            A dict with status and removal summary.
        """
        try:
            content = dsl.read_dsl(file_path)
        except FileNotFoundError as exc:
            return {"status": "error", "error": str(exc)}

        lines = content.splitlines()
        removed_lines = 0
        removed_rels = 0

        if element_type == "relationship":
            parts = variable.split("->")
            if len(parts) != 2:
                return {
                    "status": "error",
                    "error": "For relationships, variable must be 'source->destination'",
                }
            src, dest = parts[0].strip(), parts[1].strip()
            idx = dsl.find_relationship_line(lines, src, dest)
            if idx < 0:
                return {
                    "status": "error",
                    "error": f"Relationship {src}->{dest} not found",
                }
            lines.pop(idx)
            removed_lines = 1

        elif element_type == "container":
            c_start, c_end = dsl.find_container_block(lines, variable)
            if c_start < 0:
                return {
                    "status": "error",
                    "error": f"Container '{variable}' not found",
                }
            del lines[c_start : c_end + 1]
            removed_lines = c_end - c_start + 1

            rel_indices = dsl.collect_relationships_for(lines, variable)
            for idx in sorted(rel_indices, reverse=True):
                lines.pop(idx)
                removed_rels += 1

        elif element_type == "component":
            idx = dsl.find_element_line(lines, "component", variable)
            if idx < 0:
                return {
                    "status": "error",
                    "error": f"Component '{variable}' not found",
                }
            lines.pop(idx)
            removed_lines = 1

            rel_indices = dsl.collect_relationships_for(lines, variable)
            for ri in sorted(rel_indices, reverse=True):
                lines.pop(ri)
                removed_rels += 1

        else:
            return {
                "status": "error",
                "error": f"Unknown element_type '{element_type}'. "
                f"Use 'container', 'component', or 'relationship'.",
            }

        dsl.write_dsl(file_path, "\n".join(lines) + "\n")
        result: dict[str, Any] = {
            "status": "ok",
            "data": {
                "action": "removed",
                "element_type": element_type,
                "variable": variable,
                "lines_removed": removed_lines,
                "relationships_removed": removed_rels,
            },
        }
        warnings = cli.post_mutation_validate(file_path)
        if warnings:
            result["data"]["validation_warnings"] = warnings
        return result
