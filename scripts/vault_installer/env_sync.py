"""Orchestrate .env sync during the install flow."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent.parent / "lib"))

from cue_vault.sync import SyncResult, read_user_vars, sync_env  # noqa: E402

from .renderer import dim, green  # noqa: E402


def run_env_sync(
    env_path: Path,
    services: dict[str, dict[str, Any]],
    credentials: dict[str, Any],
    selected_services: list[str],
) -> SyncResult:
    """Sync vault credentials into the project .env file.

    Args:
        env_path: Path to the project's ``.env`` file.
        services: Full services dict from services.yaml.
        credentials: The project's resolved credentials.
        selected_services: Services to sync.

    Returns:
        :class:`SyncResult` with counts.
    """
    result = sync_env(env_path, services, credentials, selected_services)

    total_vars = result.added + result.updated
    if total_vars > 0:
        print(f"  {green('Synced')} {total_vars} vars to {env_path}")
    if result.removed > 0:
        print(f"  Removed {result.removed} vars from deselected services.")
    if result.preserved > 0:
        print(f"  {dim(f'Preserved {result.preserved} user-managed lines.')}")

    return result


def collect_env_mapping(
    services: dict[str, dict[str, Any]],
    selected_services: list[str],
    credentials: dict[str, Any],
) -> dict[str, str]:
    """Build the vault_vars mapping for the manifest.

    Returns:
        ``{ENV_VAR: vault.dotted.path}`` for all selected services.
    """
    vault_vars: dict[str, str] = {}
    for svc_key in selected_services:
        svc_def = services.get(svc_key, {})
        mapping: dict[str, str] = svc_def.get("env_mapping", {})
        vault_vars.update(mapping)
    return vault_vars
