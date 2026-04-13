"""MCP tool: dac_define_relationship — Add or update a relationship in DSL.

Parses the DSL, finds or creates a relationship line between two elements.

See: docs/_ai_system/standards/dac-architecture.md §4
"""

from __future__ import annotations

import logging
from typing import Any

from mcp.server.fastmcp import FastMCP

import _dsl_parser as dsl
import _structurizr_cli as cli

logger = logging.getLogger(__name__)


def _build_relationship_line(
    source: str,
    destination: str,
    description: str,
    technology: str,
    indent: str,
) -> str:
    return f'{indent}{source} -> {destination} "{description}" "{technology}"'


def register(mcp: FastMCP) -> None:
    """Register dac_define_relationship tool on the MCP server."""

    @mcp.tool()
    def dac_define_relationship(
        file_path: str,
        source: str,
        destination: str,
        description: str,
        technology: str,
    ) -> dict[str, Any]:
        """Add or update a relationship between two elements in workspace.dsl.

        If a relationship from source to destination already exists, its
        description and technology are updated.  Otherwise a new line is
        appended near existing relationships in the model section.

        Args:
            file_path: Absolute path to the workspace.dsl file.
            source: Variable name of the source element.
            destination: Variable name of the destination element.
            description: Active-voice description of what flows.
            technology: Protocol or transport (e.g. "HTTPS/REST").

        Returns:
            A dict with status and the action taken.
        """
        try:
            content = dsl.read_dsl(file_path)
        except FileNotFoundError as exc:
            return {"status": "error", "error": str(exc)}

        lines = content.splitlines()
        model_start, model_end = dsl.find_model_section(lines)
        if model_start < 0:
            return {"status": "error", "error": "No model section found in DSL"}

        existing = dsl.find_relationship_line(lines, source, destination)
        if existing >= 0:
            indent = dsl.detect_indent(lines, existing)
            lines[existing] = _build_relationship_line(
                source, destination, description, technology, indent
            )
            dsl.write_dsl(file_path, "\n".join(lines) + "\n")
            action = "updated"
        else:
            last_rel = -1
            for i in range(model_start, model_end + 1):
                if "->" in lines[i]:
                    last_rel = i

            if last_rel >= 0:
                indent = dsl.detect_indent(lines, last_rel)
                insert_at = last_rel + 1
            else:
                indent = dsl.detect_indent(lines, model_start + 1)
                if not indent.strip() == "" or len(indent) < 4:
                    indent = "        "
                insert_at = model_end

            new_line = _build_relationship_line(
                source, destination, description, technology, indent
            )
            lines.insert(insert_at, new_line)

            dsl.write_dsl(file_path, "\n".join(lines) + "\n")
            action = "created"

        result: dict[str, Any] = {
            "status": "ok",
            "data": {"action": action, "source": source, "destination": destination},
        }
        warnings = cli.post_mutation_validate(file_path)
        if warnings:
            result["data"]["validation_warnings"] = warnings
        return result
