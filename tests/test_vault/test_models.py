"""Tests for model alias resolution — exact, case-insensitive, unknown."""

from __future__ import annotations

from pathlib import Path

import pytest

from cue_vault import FileVaultResolver
from cue_vault.exceptions import ModelAliasNotFoundError


# ---------------------------------------------------------------------------
# resolve_model
# ---------------------------------------------------------------------------


class TestResolveModel:
    """Test human-friendly alias → model ID resolution."""

    @pytest.mark.parametrize(
        "alias, expected_id",
        [
            # Exact canonical keys
            ("gpt-5.2", "gpt-5.2"),
            ("claude-sonnet-4", "us.anthropic.claude-sonnet-4-20250514-v1:0"),
            ("gpt-4o", "gpt-4o"),
            # Declared aliases (case-sensitive in YAML, but matched case-insensitively)
            ("gpt52", "gpt-5.2"),
            ("GPT-5.2", "gpt-5.2"),
            ("claude-sonnet", "us.anthropic.claude-sonnet-4-20250514-v1:0"),
            ("sonnet-4", "us.anthropic.claude-sonnet-4-20250514-v1:0"),
            ("Claude Sonnet 4", "us.anthropic.claude-sonnet-4-20250514-v1:0"),
            ("4o", "gpt-4o"),
            ("GPT-4o", "gpt-4o"),
        ],
        ids=[
            "canonical_gpt52",
            "canonical_sonnet",
            "canonical_4o",
            "alias_gpt52",
            "alias_GPT52_upper",
            "alias_claude_sonnet",
            "alias_sonnet4",
            "alias_claude_sonnet_4_full",
            "alias_4o",
            "alias_GPT4o_upper",
        ],
    )
    def test_valid_aliases(
        self, vault_dir: Path, alias: str, expected_id: str
    ) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir)
        assert resolver.resolve_model(alias) == expected_id

    def test_case_insensitive_lookup(self, vault_dir: Path) -> None:
        """All lookups should be case-insensitive."""
        resolver = FileVaultResolver(vault_dir=vault_dir)
        # "claude sonnet" is an alias declared as "claude sonnet"
        assert resolver.resolve_model("CLAUDE SONNET") == (
            "us.anthropic.claude-sonnet-4-20250514-v1:0"
        )

    def test_model_id_as_alias(self, vault_dir: Path) -> None:
        """The full model ID string should also resolve."""
        resolver = FileVaultResolver(vault_dir=vault_dir)
        assert resolver.resolve_model(
            "us.anthropic.claude-sonnet-4-20250514-v1:0"
        ) == "us.anthropic.claude-sonnet-4-20250514-v1:0"

    def test_unknown_alias_raises(self, vault_dir: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir)
        with pytest.raises(ModelAliasNotFoundError, match="nonexistent-model"):
            resolver.resolve_model("nonexistent-model")

    def test_unknown_alias_lists_available(self, vault_dir: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir)
        with pytest.raises(ModelAliasNotFoundError) as exc_info:
            resolver.resolve_model("nonexistent-model")
        assert "gpt-5.2" in exc_info.value.available
        assert "claude-sonnet-4" in exc_info.value.available


# ---------------------------------------------------------------------------
# get_model_info
# ---------------------------------------------------------------------------


class TestGetModelInfo:
    """Test model metadata retrieval."""

    def test_returns_full_metadata(self, vault_dir: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir)
        info = resolver.get_model_info("claude-sonnet-4")

        assert info is not None
        assert info["id"] == "us.anthropic.claude-sonnet-4-20250514-v1:0"
        assert info["provider"] == "anthropic"
        assert info["context_window"] == 200000
        assert "vision" in info["capabilities"]

    def test_returns_none_for_unknown(self, vault_dir: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir)
        assert resolver.get_model_info("nonexistent") is None

    def test_alias_resolves_metadata(self, vault_dir: Path) -> None:
        """Aliases should resolve to the same metadata as canonical keys."""
        resolver = FileVaultResolver(vault_dir=vault_dir)
        info = resolver.get_model_info("4o")

        assert info is not None
        assert info["id"] == "gpt-4o"
        assert info["provider"] == "openai"


# ---------------------------------------------------------------------------
# list_models
# ---------------------------------------------------------------------------


class TestListModels:
    """Test model catalog listing."""

    def test_lists_all_models(self, vault_dir: Path) -> None:
        resolver = FileVaultResolver(vault_dir=vault_dir)
        models = resolver.list_models()

        assert models == {
            "gpt-5.2": "gpt-5.2",
            "claude-sonnet-4": "us.anthropic.claude-sonnet-4-20250514-v1:0",
            "gpt-4o": "gpt-4o",
        }

    def test_empty_vault_returns_empty(self, empty_vault_dir: Path) -> None:
        resolver = FileVaultResolver(vault_dir=empty_vault_dir)
        assert resolver.list_models() == {}
