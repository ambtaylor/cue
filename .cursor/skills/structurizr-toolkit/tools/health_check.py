"""MCP tool: structurizr_health — Check Structurizr instance health.

Pings a Structurizr instance to verify it is running and responsive.

See: docs/_ai_system/standards/dac-architecture.md §7
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urljoin

from mcp.server.fastmcp import FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register structurizr_health tool on the MCP server."""

    @mcp.tool()
    def structurizr_health(instance_url: str) -> dict[str, Any]:
        """Check if a Structurizr instance is running and healthy.

        Sends an HTTP GET to the instance root and reports the status.

        Args:
            instance_url: Base URL of the Structurizr instance
                (e.g. "http://localhost:8080").

        Returns:
            A dict with status and health information.
        """
        import urllib.request
        import urllib.error

        url = instance_url.rstrip("/")
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=10) as resp:
                status_code = resp.status
                server_header = resp.headers.get("Server", "")
                return {
                    "status": "ok",
                    "data": {
                        "healthy": status_code == 200,
                        "http_status": status_code,
                        "server": server_header,
                        "url": url,
                    },
                }
        except urllib.error.URLError as exc:
            logger.warning("Health check failed for %s: %s", url, exc)
            return {
                "status": "ok",
                "data": {
                    "healthy": False,
                    "detail": str(exc.reason),
                    "url": url,
                },
            }
        except Exception as exc:
            logger.error("Health check error: %s", exc, exc_info=True)
            return {"status": "error", "error": str(exc)}
