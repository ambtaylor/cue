"""Custom exception hierarchy for the Cue Vault resolver."""

from __future__ import annotations

from pathlib import Path


class VaultError(Exception):
    """Base for all vault-related errors."""


class VaultNotFoundError(VaultError):
    """Raised when no vault directory exists at any resolution tier."""

    def __init__(self) -> None:
        super().__init__(
            "Cue vault not found. Checked: project .cue/vault/, "
            "hub .cue/vault/, and ~/.cue/vault/. "
            "Run 'python scripts/init-vault.py --interactive' to set up "
            "or create credentials.yaml in the appropriate vault directory."
        )


class VaultCredentialMissingError(VaultError):
    """Raised when a credential path is not found in the vault."""

    def __init__(self, path: str) -> None:
        super().__init__(f"Credential not found in vault: {path}")
        self.path = path


class ModelAliasNotFoundError(VaultError):
    """Raised when a model alias cannot be resolved."""

    def __init__(self, alias: str, available: list[str]) -> None:
        super().__init__(
            f"Model alias '{alias}' not found. "
            f"Available: {', '.join(sorted(available))}"
        )
        self.alias = alias
        self.available = available


class ServiceNotFoundError(VaultError):
    """Raised when a service name is not in the API registry."""

    def __init__(self, service: str, available: list[str]) -> None:
        super().__init__(
            f"Service '{service}' not in API registry. "
            f"Available: {', '.join(sorted(available))}"
        )
        self.service = service
        self.available = available


class HealthCheckError(VaultError):
    """Raised when a health check fails critically."""

    def __init__(self, service: str, reason: str) -> None:
        super().__init__(f"Health check failed for '{service}': {reason}")
        self.service = service
        self.reason = reason


class EnvSyncError(VaultError):
    """Raised when .env sync encounters an unrecoverable error."""

    def __init__(self, env_path: Path, reason: str) -> None:
        super().__init__(f"Env sync failed for {env_path}: {reason}")
        self.env_path = env_path
        self.reason = reason


class ServiceRegistryError(VaultError):
    """Raised when the master services.yaml is invalid or missing."""

    def __init__(self, path: Path, reason: str) -> None:
        super().__init__(f"Service registry error at {path}: {reason}")
        self.path = path
        self.reason = reason
