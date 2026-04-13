"""Cue Shared Config Vault — Python resolver library.

Provides :class:`FileVaultResolver` for reading credentials, model
aliases, and service configurations from ``~/.cue/``.

Usage::

    from cue_vault import FileVaultResolver

    vault = FileVaultResolver()
    token = vault.get_credential("crm.api_token")
    model = vault.resolve_model("Claude Sonnet")
    env   = vault.hydrate_env(["crm", "cx_playground"])
"""

from __future__ import annotations

from .exceptions import (
    EnvSyncError,
    HealthCheckError,
    ModelAliasNotFoundError,
    ServiceNotFoundError,
    ServiceRegistryError,
    VaultCredentialMissingError,
    VaultError,
    VaultNotFoundError,
)
from .resolver import FileVaultResolver

__all__ = [
    "EnvSyncError",
    "FileVaultResolver",
    "HealthCheckError",
    "ModelAliasNotFoundError",
    "ServiceNotFoundError",
    "ServiceRegistryError",
    "VaultCredentialMissingError",
    "VaultError",
    "VaultNotFoundError",
]
