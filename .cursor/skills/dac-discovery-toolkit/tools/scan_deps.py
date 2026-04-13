"""MCP tool: dac_scan_deps — Discover inter-service dependencies.

Analyzes imports, environment variable references, and configuration files
to find cross-service dependencies that map to DSL relationships.

See: docs/_ai_system/standards/dac-architecture.md §4
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

logger = logging.getLogger(__name__)

_URL_ENV_RE = re.compile(
    r"""(?:os\.(?:environ|getenv)\s*[\[(]\s*["']|"""
    r"""environ\.get\s*\(\s*["'])"""
    r"""(\w*(?:URL|URI|HOST|ENDPOINT|BASE)\w*)["']""",
    re.IGNORECASE,
)

_IMPORT_SERVICE_RE = re.compile(
    r"(?:from|import)\s+([\w.]+)\.(?:client|api|sdk|service)"
)

_YAML_URL_RE = re.compile(
    r"(\w+(?:_url|_uri|_host|_endpoint)):\s*(.+)", re.IGNORECASE
)


def _scan_python_imports(repo_path: Path) -> list[dict[str, Any]]:
    """Find inter-service references in Python imports and env vars."""
    deps: list[dict[str, Any]] = []
    for py in repo_path.rglob("*.py"):
        if ".venv" in str(py) or "node_modules" in str(py):
            continue
        try:
            content = py.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        env_matches = _URL_ENV_RE.findall(content)
        for var_name in env_matches:
            deps.append({
                "source": str(py.relative_to(repo_path)),
                "target": var_name,
                "evidence": f"env var {var_name}",
                "type": "env_var",
            })

        import_matches = _IMPORT_SERVICE_RE.findall(content)
        for mod in import_matches:
            deps.append({
                "source": str(py.relative_to(repo_path)),
                "target": mod,
                "evidence": f"import {mod}",
                "type": "import",
            })

    return deps


def _scan_config_files(repo_path: Path) -> list[dict[str, Any]]:
    """Find URL references in YAML/env config files."""
    deps: list[dict[str, Any]] = []
    for pattern in ("*.yaml", "*.yml", "*.env", ".env*"):
        for f in repo_path.rglob(pattern):
            if "node_modules" in str(f) or ".venv" in str(f):
                continue
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for m in _YAML_URL_RE.finditer(content):
                deps.append({
                    "source": str(f.relative_to(repo_path)),
                    "target": m.group(1),
                    "evidence": f"{m.group(1)}: {m.group(2)[:60]}",
                    "type": "config",
                })
    return deps


def register(mcp: FastMCP) -> None:
    """Register dac_scan_deps tool on the MCP server."""

    @mcp.tool()
    def dac_scan_deps(repo_path: str) -> dict[str, Any]:
        """Discover inter-service dependencies from code and config.

        Analyzes Python imports, environment variable patterns, and
        YAML/env config files for cross-service URL references.

        Args:
            repo_path: Absolute path to the repository root.

        Returns:
            A dict with status and discovered dependency references.
        """
        root = Path(repo_path)
        if not root.is_dir():
            return {"status": "error", "error": f"Directory not found: {repo_path}"}

        try:
            deps = _scan_python_imports(root) + _scan_config_files(root)
            logger.info("Found %d dependency reference(s) in %s", len(deps), repo_path)
            return {"status": "ok", "data": {"internal_deps": deps}}
        except Exception as exc:
            logger.error("Dependency scan failed: %s", exc, exc_info=True)
            return {"status": "error", "error": str(exc)}
