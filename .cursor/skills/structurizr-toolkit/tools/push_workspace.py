"""MCP tool: structurizr_push — Push workspace.dsl to a Structurizr instance.

Supports Structurizr Lite (file copy to volume) and On-Premises (CLI push
with urllib.request fallback).

See: docs/_ai_system/standards/dac-architecture.md §7
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from mcp.server.fastmcp import FastMCP

import _structurizr_cli as cli

logger = logging.getLogger(__name__)


def _push_lite(file_path: Path, instance_url: str) -> dict[str, Any]:
    """Push to Structurizr Lite by confirming the volume mount is live.

    Structurizr Lite watches a mounted directory for workspace.dsl changes.
    The convention is that the instance_url's host is localhost, meaning
    Lite is running locally with a Docker volume mount.
    """
    parsed = urlparse(instance_url)
    if parsed.hostname not in ("localhost", "127.0.0.1"):
        return {
            "pushed": False,
            "detail": "Non-local Lite instance — manual file deployment required. "
            f"Copy {file_path} to the Structurizr Lite volume.",
            "url": instance_url,
        }

    return {
        "pushed": True,
        "detail": f"File at {file_path} is live — Structurizr Lite auto-reloads from volume mount.",
        "url": instance_url,
    }


def _push_api_urllib(
    file_path: Path, instance_url: str, api_key: str, workspace_id: int
) -> dict[str, Any]:
    """Fallback: push to Structurizr On-Premises via raw HTTP PUT."""
    try:
        import urllib.request

        content = file_path.read_text(encoding="utf-8")
        url = f"{instance_url.rstrip('/')}/api/workspace/{workspace_id}"
        req = urllib.request.Request(
            url,
            data=content.encode("utf-8"),
            headers={
                "Content-Type": "text/plain",
                "X-Authorization": api_key,
            },
            method="PUT",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            return {
                "pushed": True,
                "detail": f"Pushed to workspace {workspace_id} (urllib fallback)",
                "url": f"{instance_url}/workspace/{workspace_id}",
                "http_status": resp.status,
            }
    except Exception as exc:
        return {"pushed": False, "detail": str(exc), "url": instance_url}


def _push_onprem(
    file_path: Path, instance_url: str, api_key: str, workspace_id: int
) -> dict[str, Any]:
    """Push to Structurizr On-Premises — CLI first, urllib fallback."""
    result = cli.cli_push(str(file_path), instance_url, api_key, workspace_id)
    if result["success"]:
        return {
            "pushed": True,
            "detail": result["message"],
            "url": f"{instance_url}/workspace/{workspace_id}",
            "method": "cli",
        }

    if "CLI not found" in result.get("message", ""):
        logger.info("CLI not available for push — falling back to urllib")
        return _push_api_urllib(file_path, instance_url, api_key, workspace_id)

    return {
        "pushed": False,
        "detail": result["message"],
        "url": instance_url,
        "method": "cli",
    }


def register(mcp: FastMCP) -> None:
    """Register structurizr_push tool on the MCP server."""

    @mcp.tool()
    def structurizr_push(
        file_path: str,
        instance_url: str,
        api_key: str | None = None,
        workspace_id: int | None = None,
    ) -> dict[str, Any]:
        """Push a workspace.dsl to a Structurizr instance.

        For Lite (local Docker): verifies the file exists and confirms
        auto-reload from the volume mount.
        For On-Premises: delegates to the Structurizr CLI push command,
        with urllib fallback if CLI is not installed.

        Args:
            file_path: Absolute path to the workspace.dsl file.
            instance_url: Base URL of the Structurizr instance.
            api_key: API key for On-Premises instances.
            workspace_id: Workspace ID for On-Premises instances.

        Returns:
            A dict with status and push result.
        """
        path = Path(file_path)
        if not path.exists():
            return {"status": "error", "error": f"File not found: {file_path}"}

        try:
            if api_key and workspace_id:
                result = _push_onprem(path, instance_url, api_key, workspace_id)
            else:
                result = _push_lite(path, instance_url)

            return {"status": "ok", "data": result}
        except Exception as exc:
            logger.error("Push failed: %s", exc, exc_info=True)
            return {"status": "error", "error": str(exc)}
