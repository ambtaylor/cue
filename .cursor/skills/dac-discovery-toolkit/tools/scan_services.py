"""MCP tool: dac_scan_services — Discover services from repo structure.

Walks a repository for Dockerfiles, main entry points, and package manifests
to identify distinct deployable services.

See: docs/_ai_system/standards/dac-architecture.md
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

logger = logging.getLogger(__name__)

_ENTRY_POINTS = {
    "main.py": "Python",
    "app.py": "Python",
    "manage.py": "Python/Django",
    "index.ts": "TypeScript/Node",
    "index.js": "JavaScript/Node",
    "server.ts": "TypeScript/Node",
    "server.js": "JavaScript/Node",
    "main.go": "Go",
    "cmd/main.go": "Go",
}

_MANIFESTS = {
    "requirements.txt": "Python",
    "pyproject.toml": "Python",
    "setup.py": "Python",
    "package.json": "Node.js",
    "go.mod": "Go",
    "Cargo.toml": "Rust",
    "pom.xml": "Java/Maven",
    "build.gradle": "Java/Gradle",
}


def _detect_technology(service_path: Path) -> tuple[str, str | None]:
    """Return (technology, entry_point) for a service directory."""
    for name, tech in _ENTRY_POINTS.items():
        candidate = service_path / name
        if candidate.exists():
            return tech, str(candidate)

    for name, tech in _MANIFESTS.items():
        if (service_path / name).exists():
            return tech, None

    return "Unknown", None


def _scan(repo_path: Path) -> list[dict[str, Any]]:
    """Scan the repo for services."""
    services: list[dict[str, Any]] = []
    seen_paths: set[str] = set()

    dockerfiles = list(repo_path.rglob("Dockerfile")) + list(
        repo_path.rglob("Dockerfile.*")
    )
    for df in dockerfiles:
        svc_dir = df.parent
        rel = str(svc_dir.relative_to(repo_path))
        if rel in seen_paths:
            continue
        seen_paths.add(rel)
        tech, entry = _detect_technology(svc_dir)
        services.append({
            "name": svc_dir.name if svc_dir != repo_path else repo_path.name,
            "path": rel,
            "technology": tech,
            "entry_point": entry,
            "evidence": f"Dockerfile at {df.relative_to(repo_path)}",
        })

    for manifest, tech in _MANIFESTS.items():
        for mf in repo_path.rglob(manifest):
            if "node_modules" in str(mf) or ".venv" in str(mf):
                continue
            svc_dir = mf.parent
            rel = str(svc_dir.relative_to(repo_path))
            if rel in seen_paths:
                continue
            seen_paths.add(rel)
            detected_tech, entry = _detect_technology(svc_dir)
            services.append({
                "name": svc_dir.name if svc_dir != repo_path else repo_path.name,
                "path": rel,
                "technology": detected_tech,
                "entry_point": entry,
                "evidence": f"Manifest {manifest} at {mf.relative_to(repo_path)}",
            })

    return services


def register(mcp: FastMCP) -> None:
    """Register dac_scan_services tool on the MCP server."""

    @mcp.tool()
    def dac_scan_services(repo_path: str) -> dict[str, Any]:
        """Discover services from repository structure.

        Walks the repo for Dockerfiles, main entry points, and package
        manifests to identify distinct deployable services.

        Args:
            repo_path: Absolute path to the repository root.

        Returns:
            A dict with status and discovered services list.
        """
        root = Path(repo_path)
        if not root.is_dir():
            return {"status": "error", "error": f"Directory not found: {repo_path}"}

        try:
            services = _scan(root)
            logger.info("Discovered %d service(s) in %s", len(services), repo_path)
            return {"status": "ok", "data": {"services": services}}
        except Exception as exc:
            logger.error("Service scan failed: %s", exc, exc_info=True)
            return {"status": "error", "error": str(exc)}
