"""MCP tool: structurizr_render — Render DSL to images via Structurizr CLI.

Invokes the Structurizr CLI to export workspace.dsl views to PNG or SVG.
Uses the shared CLI helper from dac-toolkit for binary discovery.

See: docs/_ai_system/standards/dac-architecture.md §7
"""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

import _structurizr_cli as structurizr

logger = logging.getLogger(__name__)

_RENDER_TIMEOUT = 120


def register(mcp: FastMCP) -> None:
    """Register structurizr_render tool on the MCP server."""

    @mcp.tool()
    def structurizr_render(
        file_path: str,
        output_dir: str,
        format: str = "png",
    ) -> dict[str, Any]:
        """Render a workspace.dsl to static images using Structurizr CLI.

        Exports all views to the specified format (png or svg).
        Requires Structurizr CLI to be installed.

        Args:
            file_path: Absolute path to the workspace.dsl file.
            output_dir: Directory to write rendered images to.
            format: Output format — "png" or "svg". Defaults to "png".

        Returns:
            A dict with status and list of generated files.
        """
        dsl_path = Path(file_path)
        out_path = Path(output_dir)

        if not dsl_path.exists():
            return {"status": "error", "error": f"File not found: {file_path}"}

        cli_bin = structurizr.find_cli()
        if cli_bin is None:
            return {
                "status": "error",
                "error": "Structurizr CLI not found. Install via: "
                "npm install -g @structurizr/cli",
            }

        out_path.mkdir(parents=True, exist_ok=True)

        fmt = format.lower()
        if fmt not in ("png", "svg"):
            return {"status": "error", "error": f"Unsupported format '{format}'. Use 'png' or 'svg'."}

        try:
            result = subprocess.run(
                [cli_bin, "export", "-workspace", str(dsl_path),
                 "-format", fmt, "-output", str(out_path)],
                capture_output=True,
                text=True,
                timeout=_RENDER_TIMEOUT,
            )

            if result.returncode != 0:
                return {
                    "status": "error",
                    "error": f"CLI exited with code {result.returncode}",
                    "stderr": result.stderr[:500],
                }

            generated = sorted(
                str(f.relative_to(out_path))
                for f in out_path.iterdir()
                if f.suffix.lower() in (".png", ".svg")
            )

            return {
                "status": "ok",
                "data": {
                    "files": generated,
                    "output_dir": str(out_path),
                    "format": fmt,
                },
            }
        except subprocess.TimeoutExpired:
            return {"status": "error", "error": f"Render timed out after {_RENDER_TIMEOUT} seconds"}
        except Exception as exc:
            logger.error("Render failed: %s", exc, exc_info=True)
            return {"status": "error", "error": str(exc)}
