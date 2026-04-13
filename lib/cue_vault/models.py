"""Model alias resolution helpers.

Reads ``~/.cue/registry/models.yaml`` and provides case-insensitive
alias lookup, returning the canonical CX Playground model identifier.
"""

from __future__ import annotations

import logging
from typing import Any

from .exceptions import ModelAliasNotFoundError

logger = logging.getLogger(__name__)


def build_alias_index(models_data: dict[str, Any]) -> dict[str, str]:
    """Build a case-insensitive alias → canonical key index.

    Args:
        models_data: The ``models`` section from models.yaml.

    Returns:
        A dict mapping every alias (lowercased) to its canonical key.
        The canonical key itself and the model ``id`` are also indexed.
    """
    index: dict[str, str] = {}
    for key, entry in models_data.items():
        # Map the canonical key name
        index[key.lower()] = key
        # Map the provider model ID
        model_id = entry.get("id", "")
        if model_id:
            index[model_id.lower()] = key
        # Map all declared aliases
        for alias in entry.get("aliases", []):
            index[alias.lower()] = key
    return index


def resolve_model_alias(
    alias: str,
    models_data: dict[str, Any],
    alias_index: dict[str, str],
) -> str:
    """Resolve a human-friendly alias to the CX Playground model ID.

    Resolution order:
      1. Exact canonical key match (case-insensitive)
      2. Alias index match (case-insensitive)

    Args:
        alias: The user-provided alias (e.g. "Claude Sonnet", "gpt-5.2").
        models_data: The ``models`` section from models.yaml.
        alias_index: Pre-built index from :func:`build_alias_index`.

    Returns:
        The provider model ID string.

    Raises:
        ModelAliasNotFoundError: If the alias cannot be resolved.
    """
    canonical_key = alias_index.get(alias.lower())
    if canonical_key is None:
        raise ModelAliasNotFoundError(alias, list(models_data.keys()))

    entry = models_data[canonical_key]
    return entry["id"]


def get_model_info(
    alias: str,
    models_data: dict[str, Any],
    alias_index: dict[str, str],
) -> dict[str, Any] | None:
    """Get full model metadata (provider, context_window, capabilities).

    Returns None if the alias is not found (non-raising variant).
    """
    canonical_key = alias_index.get(alias.lower())
    if canonical_key is None:
        return None
    return dict(models_data[canonical_key])


def list_models(models_data: dict[str, Any]) -> dict[str, str]:
    """Return a mapping of canonical key → model ID for all models."""
    return {key: entry["id"] for key, entry in models_data.items()}
