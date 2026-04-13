"""FileVaultResolver — reads YAML files from vault directories.

Resolution order for credentials (highest priority first):
  1. **Environment variables** (handled by caller / Pydantic)
  2. **Project vault** ``<project>/.cue/vault/credentials.yaml``
  3. **Hub project vault** ``<hub>/.cue/vault/{project_key}/credentials.yaml``
  4. **Hub shared vault** ``<hub>/.cue/vault/shared/credentials.yaml``
  5. **Global vault** ``~/.cue/vault/credentials.yaml`` (legacy fallback)

Hub discovery: reads ``<project>/.cue/version.json`` for the ``hub``
field (relative path to the Cue hub).  If no hub is configured,
falls back to the legacy two-tier model.

Graceful degradation: if no vault directory exists, all methods return
None / empty dicts and log a warning.  Projects fall through to .env.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from .exceptions import (
    ServiceNotFoundError,
    VaultCredentialMissingError,
    VaultNotFoundError,
)
from .models import (
    build_alias_index,
    get_model_info as _get_model_info,
    list_models as _list_models,
    resolve_model_alias,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# YAML loading — defer import so PyYAML is only required at runtime
# ---------------------------------------------------------------------------


def _load_yaml(path: Path) -> dict[str, Any]:
    """Load a YAML file, returning an empty dict on any failure."""
    try:
        import yaml  # noqa: WPS433 (nested import for lazy dependency)
    except ImportError:
        logger.warning(
            "PyYAML is not installed — vault resolution disabled. "
            "Install with: pip install pyyaml"
        )
        return {}

    if not path.is_file():
        logger.debug("Vault file not found: %s", path)
        return {}

    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
            return data if isinstance(data, dict) else {}
    except yaml.YAMLError as exc:
        logger.error("Failed to parse YAML at %s: %s", path, exc)
        return {}


def _merge_dicts(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Shallow merge where *override* wins on key collision."""
    merged = dict(base)
    merged.update(override)
    return merged


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge *override* into *base*, override wins on leaf collision."""
    merged = dict(base)
    for key, value in override.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


# ---------------------------------------------------------------------------
# Hub discovery
# ---------------------------------------------------------------------------


def _read_json(path: Path) -> dict[str, Any]:
    """Read a JSON file, returning empty dict on failure."""
    if not path.is_file():
        return {}
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError) as exc:
        logger.debug("Failed to read JSON at %s: %s", path, exc)
        return {}


def _discover_hub(project_cue_dir: Path) -> Path | None:
    """Discover the hub directory from a project's ``.cue/version.json``.

    Returns the resolved absolute hub path, or None if not discoverable.
    """
    version_data = _read_json(project_cue_dir / "version.json")

    if version_data.get("isHub"):
        return project_cue_dir.parent

    hub_rel = version_data.get("hub")
    if not hub_rel:
        return None

    project_root = project_cue_dir.parent
    hub_path = (project_root / hub_rel).resolve()
    if hub_path.is_dir():
        return hub_path

    logger.debug("Hub path %s does not exist", hub_path)
    return None


def _discover_project_key(
    project_root: Path, hub_dir: Path
) -> str:
    """Determine the project's key in the hub workspace manifest.

    Reads ``<hub>/.cue/workspace-manifest.json`` and finds the entry
    whose resolved ``path`` matches *project_root*.  Falls back to
    the project directory name if the manifest is unavailable.
    """
    manifest = _read_json(hub_dir / ".cue" / "workspace-manifest.json")
    projects = manifest.get("projects", {})

    for key, entry in projects.items():
        entry_path = entry.get("path", "")
        resolved = (hub_dir / entry_path).resolve()
        if resolved == project_root.resolve():
            return key

    dirname = project_root.name.lower().replace(" ", "-")
    logger.debug(
        "Project not found in manifest; falling back to dirname: %s", dirname
    )
    return dirname


# ---------------------------------------------------------------------------
# Dotted-path traversal
# ---------------------------------------------------------------------------


def _resolve_dotted(data: dict[str, Any], path: str) -> str | None:
    """Traverse a nested dict using a dotted path like 'crm.api_token'.

    Returns the string value or None if any segment is missing.
    """
    parts = path.split(".")
    current: Any = data
    for part in parts:
        if not isinstance(current, dict):
            return None
        current = current.get(part)
        if current is None:
            return None
    return str(current) if current is not None else None


# ---------------------------------------------------------------------------
# FileVaultResolver
# ---------------------------------------------------------------------------


class FileVaultResolver:
    """Reads YAML files from vault directories to resolve credentials.

    Supports three-tier hub resolution with a legacy global fallback:

    1. **Project vault** — ``<project>/.cue/vault/credentials.yaml``
    2. **Hub project vault** — ``<hub>/.cue/vault/{project_key}/credentials.yaml``
    3. **Hub shared vault** — ``<hub>/.cue/vault/shared/credentials.yaml``
    4. **Global vault** — ``~/.cue/vault/credentials.yaml`` (legacy fallback)

    Hub discovery is automatic: reads ``<project>/.cue/version.json``
    for the ``hub`` field.  If no hub is configured, falls back to the
    legacy two-tier model (project + global).

    Args:
        vault_dir: Override the global vault root (default ``~/.cue``).
        project_dir: Override the project ``.cue/`` directory
            (default ``Path.cwd() / ".cue"``).  Set to ``None`` to
            disable project-level lookup.
        hub_dir: Explicit hub root (e.g. ``/path/to/cue``).  If not
            provided, auto-discovered from ``version.json``.
        project_key: Project identifier in the hub workspace manifest
            (e.g. ``"example-backend"``).  If not provided, auto-discovered.
    """

    def __init__(
        self,
        vault_dir: Path | None = None,
        *,
        project_dir: Path | None = None,
        hub_dir: Path | None = None,
        project_key: str | None = None,
    ) -> None:
        self._global_dir = vault_dir or Path.home() / ".cue"
        self._project_dir = (
            project_dir if project_dir is not None else Path.cwd() / ".cue"
        )

        if hub_dir is not None:
            self._hub_dir: Path | None = hub_dir
        else:
            self._hub_dir = _discover_hub(self._project_dir)

        if project_key is not None:
            self._project_key: str | None = project_key
        elif self._hub_dir is not None:
            self._project_key = _discover_project_key(
                self._project_dir.parent, self._hub_dir
            )
        else:
            self._project_key = None

        self._credentials: dict[str, Any] | None = None
        self._apis: dict[str, Any] | None = None
        self._models_raw: dict[str, Any] | None = None
        self._alias_index: dict[str, str] | None = None

    # -- Lazy loaders -------------------------------------------------------

    @property
    def _creds(self) -> dict[str, Any]:
        """Load and merge credentials using the hub resolution chain.

        Merge order (lowest to highest priority):
          global → hub/shared → hub/{project} → project
        """
        if self._credentials is None:
            global_creds = _load_yaml(
                self._global_dir / "vault" / "credentials.yaml"
            )

            hub_shared_creds: dict[str, Any] = {}
            hub_project_creds: dict[str, Any] = {}

            if self._hub_dir is not None:
                hub_vault = self._hub_dir / ".cue" / "vault"
                hub_shared_creds = _load_yaml(
                    hub_vault / "shared" / "credentials.yaml"
                )
                if self._project_key:
                    hub_project_creds = _load_yaml(
                        hub_vault / self._project_key / "credentials.yaml"
                    )

            project_creds = _load_yaml(
                self._project_dir / "vault" / "credentials.yaml"
            )

            merged = global_creds
            merged = _deep_merge(merged, hub_shared_creds)
            merged = _deep_merge(merged, hub_project_creds)
            merged = _deep_merge(merged, project_creds)

            self._credentials = merged
            if not self._credentials:
                logger.info("No credentials loaded — vault fallback disabled.")
        return self._credentials

    @property
    def _api_registry(self) -> dict[str, Any]:
        if self._apis is None:
            global_apis = _load_yaml(self._global_dir / "registry" / "apis.yaml")

            hub_apis: dict[str, Any] = {}
            if self._hub_dir is not None:
                hub_registry = self._hub_dir / "registry" / "services.yaml"
                hub_apis = _load_yaml(hub_registry)

            project_services_yaml = self._project_dir / "vault" / "services.yaml"
            project_local_yaml = self._project_dir / "vault" / "services-local.yaml"

            project_services = _load_yaml(project_services_yaml)
            local_services = _load_yaml(project_local_yaml)

            if project_services:
                base_svcs = project_services.get("services", {})
                local_svcs = local_services.get("services", {})
                merged_svcs = _merge_dicts(base_svcs, local_svcs)
                self._apis = {"services": merged_svcs}
            elif hub_apis:
                self._apis = hub_apis
            elif global_apis:
                self._apis = global_apis
            else:
                self._apis = {}
        return self._apis

    @property
    def _models(self) -> dict[str, Any]:
        if self._models_raw is None:
            raw: dict[str, Any] = {}
            if self._hub_dir is not None:
                raw = _load_yaml(self._hub_dir / "registry" / "models.yaml")
            if not raw:
                raw = _load_yaml(self._global_dir / "registry" / "models.yaml")
            self._models_raw = raw.get("models", {})
            self._alias_index = build_alias_index(self._models_raw)
        return self._models_raw

    @property
    def _index(self) -> dict[str, str]:
        if self._alias_index is None:
            _ = self._models
        if self._alias_index is None:
            raise RuntimeError("Alias index not initialized after model load")
        return self._alias_index

    # -- Public API ---------------------------------------------------------

    def get_credential(self, path: str) -> str | None:
        """Get a single credential by dotted path.

        Args:
            path: Dotted path like ``crm.api_token``.

        Returns:
            The credential value, or ``None`` if not found.
        """
        return _resolve_dotted(self._creds, path)

    @property
    def hub_dir(self) -> Path | None:
        """The resolved hub directory, or None if no hub is configured."""
        return self._hub_dir

    @property
    def project_key(self) -> str | None:
        """The project's key in the hub workspace manifest."""
        return self._project_key

    def get_credential_or_raise(self, path: str) -> str:
        """Get a credential or raise :class:`VaultCredentialMissingError`.

        Args:
            path: Dotted path like ``crm.api_token``.

        Returns:
            The credential value string.

        Raises:
            VaultNotFoundError: If no vault directory exists at any tier.
            VaultCredentialMissingError: If the path is not in the vault.
        """
        has_project = (self._project_dir / "vault").is_dir()
        has_hub = (
            self._hub_dir is not None
            and (self._hub_dir / ".cue" / "vault").is_dir()
        )
        has_global = (self._global_dir / "vault").is_dir()
        if not has_project and not has_hub and not has_global:
            raise VaultNotFoundError()
        value = self.get_credential(path)
        if value is None:
            raise VaultCredentialMissingError(path)
        return value

    def get_service_env(self, service: str) -> dict[str, str]:
        """Get all env vars for a named service.

        Reads the service's ``env_mapping`` from ``apis.yaml`` and resolves
        each credential path from ``credentials.yaml``.

        Args:
            service: Service name (e.g. ``"crm"``, ``"cx_playground"``).

        Returns:
            A dict of ``{ENV_VAR_NAME: resolved_value}``.
            Entries whose vault path resolves to ``None`` or empty are
            omitted from the result.

        Raises:
            ServiceNotFoundError: If the service is not in the registry.
        """
        services = self._api_registry.get("services", {})
        if service not in services:
            raise ServiceNotFoundError(service, list(services.keys()))

        entry = services[service]
        env_mapping: dict[str, str] = entry.get("env_mapping", {})
        result: dict[str, str] = {}

        for env_var, vault_path in env_mapping.items():
            # Static values (not a dotted vault path) pass through as-is
            if "." not in vault_path:
                result[env_var] = vault_path
                continue
            value = _resolve_dotted(self._creds, vault_path)
            if value:
                result[env_var] = value

        return result

    def hydrate_env(self, services: list[str]) -> dict[str, str]:
        """Given service names, return a merged env dict.

        Args:
            services: List of service names (e.g.
                ``["crm", "cx_playground", "prompt-store"]``).

        Returns:
            Merged dict of all resolved env vars. Later services
            overwrite earlier ones on key collision.
        """
        merged: dict[str, str] = {}
        for svc in services:
            try:
                merged.update(self.get_service_env(svc))
            except ServiceNotFoundError:
                logger.warning("Service '%s' not in API registry — skipped.", svc)
        return merged

    def resolve_model(self, alias: str) -> str:
        """Resolve a human-friendly model alias to CX Playground model ID.

        Args:
            alias: Short name like ``"Claude Sonnet"`` or ``"gpt-5.2"``.

        Returns:
            The provider model ID string.

        Raises:
            ModelAliasNotFoundError: If the alias is not in the catalog.
        """
        return resolve_model_alias(alias, self._models, self._index)

    def get_model_info(self, alias: str) -> dict[str, Any] | None:
        """Get full model metadata (provider, context_window, capabilities).

        Returns ``None`` if the alias is not found.
        """
        return _get_model_info(alias, self._models, self._index)

    def list_services(self) -> list[str]:
        """List all available service names from the API registry."""
        return list(self._api_registry.get("services", {}).keys())

    def list_models(self) -> dict[str, str]:
        """List all model aliases -> model IDs."""
        return _list_models(self._models)
