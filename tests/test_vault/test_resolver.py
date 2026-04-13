"""Tests for FileVaultResolver — credential lookup, service env, graceful fallback.

Includes tests for per-project vault lookup (Phase 4 of interactive-vault-install).
"""

from __future__ import annotations

from pathlib import Path
from textwrap import dedent

import pytest

from cue_vault import FileVaultResolver
from cue_vault.exceptions import (
    ServiceNotFoundError,
    VaultCredentialMissingError,
    VaultNotFoundError,
)


# ---------------------------------------------------------------------------
# get_credential
# ---------------------------------------------------------------------------


class TestGetCredential:
    """Test dotted-path credential lookup."""

    @pytest.mark.parametrize(
        "path, expected",
        [
            ("crm.api_token", "test-crm-token"),
            ("crm.proxy_url", "https://proxy.example.com/crm"),
            ("duo.client_id", "test-duo-id"),
            ("duo.client_secret", "test-duo-secret"),
            ("cx_playground.api_key", "test-cx-key"),
            ("prompt-store.project", "test-project"),
        ],
        ids=[
            "crm_token",
            "crm_proxy",
            "duo_id",
            "duo_secret",
            "cx_key",
            "prompt-store_project",
        ],
    )
    def test_valid_paths(
        self, vault_dir: Path, isolated_project_cue: Path, path: str, expected: str,
    ) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        assert resolver.get_credential(path) == expected

    def test_missing_path_returns_none(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        assert resolver.get_credential("nonexistent.path") is None

    def test_partial_path_returns_none(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        # "crm" exists but it's a dict, not a leaf value
        assert resolver.get_credential("crm") is not None  # returns str repr of dict
        # But a path that goes too deep returns None
        assert resolver.get_credential("crm.api_token.deep") is None

    def test_empty_vault_returns_none(
        self, empty_vault_dir: Path, isolated_project_cue: Path,
    ) -> None:
        resolver = FileVaultResolver(
            vault_dir=empty_vault_dir, project_dir=isolated_project_cue,
        )
        assert resolver.get_credential("crm.api_token") is None


# ---------------------------------------------------------------------------
# get_credential_or_raise
# ---------------------------------------------------------------------------


class TestGetCredentialOrRaise:
    """Test the raising variant of credential lookup."""

    def test_valid_path_returns_value(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        assert resolver.get_credential_or_raise("crm.api_token") == "test-crm-token"

    def test_missing_path_raises(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        with pytest.raises(VaultCredentialMissingError, match="nonexistent.path"):
            resolver.get_credential_or_raise("nonexistent.path")

    def test_no_vault_dir_raises(self, tmp_path: Path) -> None:
        isolated = tmp_path / "spoke" / ".cue"
        isolated.mkdir(parents=True)
        resolver = FileVaultResolver(
            vault_dir=tmp_path / "does-not-exist",
            project_dir=isolated,
        )
        with pytest.raises(VaultNotFoundError, match="not found"):
            resolver.get_credential_or_raise("crm.api_token")


# ---------------------------------------------------------------------------
# get_service_env
# ---------------------------------------------------------------------------


class TestGetServiceEnv:
    """Test service → env var mapping resolution."""

    def test_crm_service(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        env = resolver.get_service_env("crm")

        assert env["ExternalCRM_API_TOKEN"] == "test-crm-token"
        assert env["DUO_CLIENT_ID"] == "test-duo-id"
        assert env["DUO_CLIENT_SECRET"] == "test-duo-secret"
        assert env["DUO_TOKEN_URL"] == "https://sso.example.com/token"

    def test_cx_playground_service(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        env = resolver.get_service_env("cx_playground")

        assert env["OPENAI_API_KEY"] == "test-cx-key"
        assert env["CXPLAYGROUND_ENDPOINT"] == "https://playground.example.com"

    def test_static_value_passthrough(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        """env_mapping values without dots are passed through as-is."""
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        env = resolver.get_service_env("prompt-store")
        # "true" is a static value, not a vault path
        assert env["LANGCHAIN_TRACING_V2"] == "true"

    def test_unknown_service_raises(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        with pytest.raises(ServiceNotFoundError, match="nonexistent"):
            resolver.get_service_env("nonexistent")

    def test_unknown_service_lists_available(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        with pytest.raises(ServiceNotFoundError) as exc_info:
            resolver.get_service_env("nonexistent")
        assert "crm" in exc_info.value.available
        assert "cx_playground" in exc_info.value.available


# ---------------------------------------------------------------------------
# hydrate_env
# ---------------------------------------------------------------------------


class TestHydrateEnv:
    """Test multi-service env hydration."""

    def test_single_service(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        env = resolver.hydrate_env(["cx_playground"])

        assert "OPENAI_API_KEY" in env
        assert "CXPLAYGROUND_ENDPOINT" in env

    def test_multi_service_merge(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        env = resolver.hydrate_env(["crm", "cx_playground", "prompt-store"])

        # From crm
        assert env["ExternalCRM_API_TOKEN"] == "test-crm-token"
        # From cx_playground
        assert env["OPENAI_API_KEY"] == "test-cx-key"
        # From prompt-store
        assert env["LANGCHAIN_API_KEY"] == "test-ls-key"

    def test_unknown_service_skipped(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        """Unknown services are silently skipped in hydrate_env."""
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        env = resolver.hydrate_env(["crm", "nonexistent", "cx_playground"])

        # crm and cx_playground still resolve
        assert "ExternalCRM_API_TOKEN" in env
        assert "OPENAI_API_KEY" in env

    def test_empty_list_returns_empty(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        assert resolver.hydrate_env([]) == {}


# ---------------------------------------------------------------------------
# list_services
# ---------------------------------------------------------------------------


class TestListServices:
    """Test service discovery."""

    def test_lists_all_services(self, vault_dir: Path, isolated_project_cue: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=isolated_project_cue)
        services = resolver.list_services()
        assert set(services) == {"crm", "cx_playground", "prompt-store"}

    def test_empty_vault_returns_empty(
        self, empty_vault_dir: Path, isolated_project_cue: Path,
    ) -> None:
        resolver = FileVaultResolver(
            vault_dir=empty_vault_dir, project_dir=isolated_project_cue,
        )
        assert resolver.list_services() == []


# ---------------------------------------------------------------------------
# Graceful degradation
# ---------------------------------------------------------------------------


class TestGracefulDegradation:
    """Verify vault resolver is non-destructive when ~/.cue/ is missing."""

    def test_missing_vault_dir(self, tmp_path: Path) -> None:
        resolver = FileVaultResolver(
            vault_dir=tmp_path / "does-not-exist",
            project_dir=tmp_path / "no-project",
        )
        assert resolver.get_credential("crm.api_token") is None
        assert resolver.list_services() == []
        assert resolver.list_models() == {}
        assert resolver.hydrate_env(["crm"]) == {}

    def test_empty_vault_dir(self, empty_vault_dir: Path) -> None:
        resolver = FileVaultResolver(
            vault_dir=empty_vault_dir,
            project_dir=empty_vault_dir,
        )
        assert resolver.get_credential("crm.api_token") is None
        assert resolver.list_services() == []


# ---------------------------------------------------------------------------
# Project-level vault lookup (per-project architecture)
# ---------------------------------------------------------------------------


class TestProjectLevelVault:
    """Test that the resolver reads project-level vault first, then global."""

    def test_project_creds_win_over_global(self, vault_dir: Path, tmp_path: Path) -> None:
        project = tmp_path / "myproject" / ".cue"
        (project / "vault").mkdir(parents=True)
        (project / "vault" / "credentials.yaml").write_text(dedent("""\
            crm:
              api_token: "project-level-token"
        """))

        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=project)
        assert resolver.get_credential("crm.api_token") == "project-level-token"

    def test_global_fallback_when_no_project(self, vault_dir: Path, tmp_path: Path) -> None:
        project = tmp_path / "empty-project" / ".cue"
        resolver = FileVaultResolver(vault_dir=vault_dir, project_dir=project)
        assert resolver.get_credential("crm.api_token") == "test-crm-token"

    def test_project_services_yaml_used_for_registry(self, tmp_path: Path) -> None:
        project = tmp_path / "proj" / ".cue"
        (project / "vault").mkdir(parents=True)
        (project / "vault" / "services.yaml").write_text(dedent("""\
            version: 2
            services:
              custom_svc:
                name: "Custom"
                env_mapping:
                  CUSTOM_VAR: custom_svc.key
        """))
        (project / "vault" / "credentials.yaml").write_text(dedent("""\
            custom_svc:
              key: "custom-value"
        """))

        resolver = FileVaultResolver(
            vault_dir=tmp_path / "no-global",
            project_dir=project,
        )
        services = resolver.list_services()
        assert "custom_svc" in services
        env = resolver.get_service_env("custom_svc")
        assert env["CUSTOM_VAR"] == "custom-value"

    def test_services_local_merges_with_shipped(self, tmp_path: Path) -> None:
        project = tmp_path / "proj" / ".cue"
        (project / "vault").mkdir(parents=True)
        (project / "vault" / "services.yaml").write_text(dedent("""\
            version: 2
            services:
              base_svc:
                name: "Base"
                env_mapping:
                  BASE_VAR: base_svc.key
        """))
        (project / "vault" / "services-local.yaml").write_text(dedent("""\
            services:
              local_svc:
                name: "Local"
                env_mapping:
                  LOCAL_VAR: local_svc.key
        """))

        resolver = FileVaultResolver(
            vault_dir=tmp_path / "no-global",
            project_dir=project,
        )
        services = resolver.list_services()
        assert "base_svc" in services
        assert "local_svc" in services
