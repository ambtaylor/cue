"""Tests for lib/cue_vault/sync.py — marker parsing, .env rewrite, user line preservation."""

from __future__ import annotations

from pathlib import Path
from textwrap import dedent

import pytest

from cue_vault.sync import (
    SyncResult,
    build_vault_block,
    parse_env_file,
    read_user_vars,
    sync_env,
)


@pytest.fixture()
def services() -> dict:
    return {
        "crm": {
            "env_mapping": {
                "ExternalCRM_API_TOKEN": "crm.api_token",
                "DUO_CLIENT_ID": "duo.client_id",
            },
        },
        "prompt-store": {
            "env_mapping": {
                "LANGCHAIN_API_KEY": "prompt-store.api_key",
                "LANGCHAIN_TRACING_V2": "true",
            },
        },
    }


@pytest.fixture()
def credentials() -> dict:
    return {
        "crm": {"api_token": "sf-tok"},
        "duo": {"client_id": "duo-id"},
        "prompt-store": {"api_key": "ls-key"},
    }


class TestParseEnvFile:
    def test_empty_file(self, tmp_path: Path) -> None:
        env = tmp_path / ".env"
        env.write_text("")
        user, blocks = parse_env_file(env)
        assert user == []
        assert blocks == {}

    def test_user_lines_only(self, tmp_path: Path) -> None:
        env = tmp_path / ".env"
        env.write_text("DEBUG=true\nLOG_LEVEL=info\n")
        user, blocks = parse_env_file(env)
        assert "DEBUG=true" in user
        assert "LOG_LEVEL=info" in user
        assert blocks == {}

    def test_vault_blocks_parsed(self, tmp_path: Path) -> None:
        env = tmp_path / ".env"
        env.write_text(
            "# [vault:crm] Managed by Cue vault. Do not edit manually.\n"
            "ExternalCRM_API_TOKEN=old-token\n"
            "# [vault:end]\n"
            "\n"
            "DEBUG=true\n"
        )
        user, blocks = parse_env_file(env)
        assert "crm" in blocks
        assert "ExternalCRM_API_TOKEN=old-token" in blocks["crm"]
        assert any("DEBUG=true" in line for line in user)

    def test_missing_file(self, tmp_path: Path) -> None:
        user, blocks = parse_env_file(tmp_path / "nonexistent")
        assert user == []
        assert blocks == {}


class TestBuildVaultBlock:
    def test_basic_block(self, services: dict, credentials: dict) -> None:
        lines = build_vault_block("crm", services["crm"]["env_mapping"], credentials)
        assert lines[0].startswith("# [vault:crm]")
        assert lines[-1] == "# [vault:end]"
        assert "ExternalCRM_API_TOKEN=sf-tok" in lines
        assert "DUO_CLIENT_ID=duo-id" in lines

    def test_static_value_passthrough(self, services: dict, credentials: dict) -> None:
        lines = build_vault_block("prompt-store", services["prompt-store"]["env_mapping"], credentials)
        assert "LANGCHAIN_TRACING_V2=true" in lines


class TestSyncEnv:
    def test_creates_env_from_scratch(
        self, tmp_path: Path, services: dict, credentials: dict,
    ) -> None:
        env = tmp_path / ".env"
        result = sync_env(env, services, credentials, ["crm"])
        assert result.added > 0
        content = env.read_text()
        assert "ExternalCRM_API_TOKEN=sf-tok" in content
        assert "# [vault:crm]" in content

    def test_preserves_user_lines(
        self, tmp_path: Path, services: dict, credentials: dict,
    ) -> None:
        env = tmp_path / ".env"
        env.write_text("DEBUG=true\nLOG_LEVEL=info\n")
        sync_env(env, services, credentials, ["crm"])
        content = env.read_text()
        assert "DEBUG=true" in content
        assert "LOG_LEVEL=info" in content
        assert "ExternalCRM_API_TOKEN=sf-tok" in content

    def test_updates_existing_vault_block(
        self, tmp_path: Path, services: dict, credentials: dict,
    ) -> None:
        env = tmp_path / ".env"
        env.write_text(dedent("""\
            # [vault:crm] Managed by Cue vault. Do not edit manually.
            ExternalCRM_API_TOKEN=OLD
            DUO_CLIENT_ID=OLD
            # [vault:end]

            DEBUG=true
        """))
        result = sync_env(env, services, credentials, ["crm"])
        assert result.updated > 0
        content = env.read_text()
        assert "ExternalCRM_API_TOKEN=sf-tok" in content
        assert "OLD" not in content

    def test_multi_service_sync(
        self, tmp_path: Path, services: dict, credentials: dict,
    ) -> None:
        env = tmp_path / ".env"
        result = sync_env(env, services, credentials, ["crm", "prompt-store"])
        content = env.read_text()
        assert "# [vault:crm]" in content
        assert "# [vault:prompt-store]" in content
        assert "LANGCHAIN_API_KEY=ls-key" in content


class TestReadUserVars:
    def test_returns_non_vault_vars(self, tmp_path: Path) -> None:
        env = tmp_path / ".env"
        env.write_text(
            "# [vault:crm] Managed by Cue vault. Do not edit manually.\n"
            "ExternalCRM_API_TOKEN=tok\n"
            "# [vault:end]\n"
            "\n"
            "DEBUG=true\n"
            "LOG_LEVEL=info\n"
            "# A comment\n"
        )
        vars_ = read_user_vars(env)
        assert "DEBUG" in vars_
        assert "LOG_LEVEL" in vars_
        assert "ExternalCRM_API_TOKEN" not in vars_
