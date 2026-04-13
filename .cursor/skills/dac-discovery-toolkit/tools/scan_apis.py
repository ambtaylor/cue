"""MCP tool: dac_scan_apis — Find API boundary definitions in a repo.

Scans for FastAPI routers, Express routes, and gRPC proto files to
identify API surfaces that map to container interfaces.

See: docs/_ai_system/standards/dac-architecture.md
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

logger = logging.getLogger(__name__)

_FASTAPI_ROUTER_RE = re.compile(
    r'@(?:router|app)\.(get|post|put|patch|delete)\(\s*["\']([^"\']+)["\']'
)
_FASTAPI_INCLUDE_RE = re.compile(
    r'include_router\(.+?prefix\s*=\s*["\']([^"\']+)["\']'
)
_EXPRESS_ROUTE_RE = re.compile(
    r'(?:router|app)\.(get|post|put|patch|delete)\(\s*["\']([^"\']+)["\']'
)


def _scan_python_fastapi(repo_path: Path) -> list[dict[str, Any]]:
    """Scan Python files for FastAPI router decorators."""
    results: list[dict[str, Any]] = []
    for py in repo_path.rglob("*.py"):
        if ".venv" in str(py) or "node_modules" in str(py):
            continue
        try:
            content = py.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        routes = _FASTAPI_ROUTER_RE.findall(content)
        prefixes = _FASTAPI_INCLUDE_RE.findall(content)
        if routes or prefixes:
            results.append({
                "file": str(py.relative_to(repo_path)),
                "framework": "FastAPI",
                "routes": [{"method": m.upper(), "path": p} for m, p in routes],
                "prefixes": prefixes,
            })
    return results


def _scan_node_express(repo_path: Path) -> list[dict[str, Any]]:
    """Scan JS/TS files for Express-style route definitions."""
    results: list[dict[str, Any]] = []
    for ext in ("*.js", "*.ts", "*.mjs"):
        for f in repo_path.rglob(ext):
            if "node_modules" in str(f):
                continue
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            routes = _EXPRESS_ROUTE_RE.findall(content)
            if routes:
                results.append({
                    "file": str(f.relative_to(repo_path)),
                    "framework": "Express",
                    "routes": [{"method": m.upper(), "path": p} for m, p in routes],
                })
    return results


def _scan_grpc(repo_path: Path) -> list[dict[str, Any]]:
    """Scan for gRPC proto files."""
    results: list[dict[str, Any]] = []
    for proto in repo_path.rglob("*.proto"):
        try:
            content = proto.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        services = re.findall(r"service\s+(\w+)", content)
        if services:
            results.append({
                "file": str(proto.relative_to(repo_path)),
                "framework": "gRPC",
                "services": services,
            })
    return results


def register(mcp: FastMCP) -> None:
    """Register dac_scan_apis tool on the MCP server."""

    @mcp.tool()
    def dac_scan_apis(
        repo_path: str,
        framework_hint: str | None = None,
    ) -> dict[str, Any]:
        """Find API boundary definitions in a repository.

        Scans for FastAPI routers, Express routes, and gRPC proto files.
        Use framework_hint to limit scanning to a specific framework.

        Args:
            repo_path: Absolute path to the repository root.
            framework_hint: Optional hint ("fastapi", "express", "grpc").

        Returns:
            A dict with status and discovered API boundaries.
        """
        root = Path(repo_path)
        if not root.is_dir():
            return {"status": "error", "error": f"Directory not found: {repo_path}"}

        try:
            boundaries: list[dict[str, Any]] = []
            hint = (framework_hint or "").lower()

            if not hint or hint == "fastapi":
                boundaries.extend(_scan_python_fastapi(root))
            if not hint or hint == "express":
                boundaries.extend(_scan_node_express(root))
            if not hint or hint == "grpc":
                boundaries.extend(_scan_grpc(root))

            logger.info("Found %d API boundary file(s) in %s", len(boundaries), repo_path)
            return {"status": "ok", "data": {"api_boundaries": boundaries}}
        except Exception as exc:
            logger.error("API scan failed: %s", exc, exc_info=True)
            return {"status": "error", "error": str(exc)}
