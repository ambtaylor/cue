"""Shared vault resolver factory for Cue MCP tools.

Adds ``lib/`` to ``sys.path`` so ``cue_vault`` is importable without
``pip install -e``, then provides a factory that builds a
:class:`FileVaultResolver` rooted at the hub.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any


def _find_hub_root(start: Path) -> Path:
    """Walk upward from *start* to find the Cue hub root (.cue/ marker)."""
    current = start
    for _ in range(10):
        if (current / ".cue").is_dir():
            return current
        current = current.parent
    raise RuntimeError(
        f"Cannot find Cue hub root from {start}. "
        "Expected a parent directory containing .cue/"
    )


_HUB_ROOT = _find_hub_root(Path(__file__).resolve().parent)
_LIB_DIR = _HUB_ROOT / "lib"

if str(_LIB_DIR) not in sys.path:
    sys.path.insert(0, str(_LIB_DIR))

from cue_vault import FileVaultResolver  # noqa: E402
from cue_vault.health import HealthResult, HealthStatus, run_health_check  # noqa: E402


def get_resolver(
    *,
    project_dir: str | None = None,
    project_key: str | None = None,
) -> FileVaultResolver:
    """Create a :class:`FileVaultResolver` with hub auto-discovery.

    Args:
        project_dir: Absolute path to a spoke project root.
            If provided, that project's ``.cue/`` is used for
            project-tier resolution.  Otherwise the hub itself is
            used (``isHub: true``).
        project_key: Explicit project key in the workspace manifest.
            Auto-discovered when *project_dir* is given.

    Returns:
        A configured resolver following the vault resolution chain.
    """
    if project_dir:
        proj_cue = Path(project_dir) / ".cue"
    else:
        proj_cue = _HUB_ROOT / ".cue"

    return FileVaultResolver(
        project_dir=proj_cue,
        hub_dir=_HUB_ROOT,
        project_key=project_key,
    )


def redact(value: str, visible: int = 4) -> str:
    """Redact a credential value, showing only the first *visible* chars."""
    if len(value) <= visible:
        return "***"
    return value[:visible] + "***"


def health_result_to_dict(result: HealthResult) -> dict[str, Any]:
    """Convert a :class:`HealthResult` dataclass to a JSON-safe dict."""
    return {
        "service": result.service,
        "status": result.status.value,
        "status_code": result.status_code,
        "latency_ms": result.latency_ms,
        "error": result.error,
    }
