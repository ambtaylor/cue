"""Shared fixtures for vault resolver tests.

Creates a temporary ~/.cue/ structure with sample YAML data
so tests never touch the real vault.
"""

from __future__ import annotations

from pathlib import Path
from textwrap import dedent

import pytest


# ---------------------------------------------------------------------------
# Sample YAML content
# ---------------------------------------------------------------------------

SAMPLE_CREDENTIALS = dedent("""\
    crm:
      api_token: "test-crm-token"
      proxy_url: "https://proxy.example.com/crm"

    duo:
      client_id: "test-duo-id"
      client_secret: "test-duo-secret"
      token_url: "https://sso.example.com/token"

    cx_playground:
      api_key: "test-cx-key"
      endpoint: "https://playground.example.com"

    prompt-store:
      api_key: "test-ls-key"
      endpoint: "https://prompt-store.example.com/api"
      project: "test-project"
""")

SAMPLE_MODELS = dedent("""\
    provider: cx_playground
    endpoint: "https://playground.example.com"

    models:
      gpt-5.2:
        id: "gpt-5.2"
        provider: openai
        aliases: ["gpt52", "GPT-5.2"]
        context_window: 128000
        capabilities: [chat, function_calling]

      claude-sonnet-4:
        id: "us.anthropic.claude-sonnet-4-20250514-v1:0"
        provider: anthropic
        aliases: ["claude-sonnet", "sonnet-4", "Claude Sonnet 4", "claude sonnet"]
        context_window: 200000
        capabilities: [chat, function_calling, vision]

      gpt-4o:
        id: "gpt-4o"
        provider: openai
        aliases: ["4o", "GPT-4o"]
        context_window: 128000
        capabilities: [chat]

    defaults:
      chat: gpt-4o
      authoring: claude-sonnet-4
""")

SAMPLE_APIS = dedent("""\
    services:
      crm:
        name: "ExternalCRM"
        description: "ExternalCRM proxy"
        auth_type: duo_oauth
        required_credentials: [crm.api_token, duo.client_id]
        env_mapping:
          ExternalCRM_API_TOKEN: crm.api_token
          DUO_CLIENT_ID: duo.client_id
          DUO_CLIENT_SECRET: duo.client_secret
          DUO_TOKEN_URL: duo.token_url

      cx_playground:
        name: "CX Playground"
        description: "LLM proxy"
        auth_type: bearer_jwt
        required_credentials: [cx_playground.api_key]
        env_mapping:
          OPENAI_API_KEY: cx_playground.api_key
          CXPLAYGROUND_ENDPOINT: cx_playground.endpoint

      prompt-store:
        name: "PromptStore"
        description: "Tracing"
        auth_type: api_key
        required_credentials: [prompt-store.api_key]
        env_mapping:
          LANGCHAIN_API_KEY: prompt-store.api_key
          LANGCHAIN_ENDPOINT: prompt-store.endpoint
          LANGCHAIN_TRACING_V2: "true"
          LANGCHAIN_PROJECT: prompt-store.project
""")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def vault_dir(tmp_path: Path) -> Path:
    """Create a temporary ~/.cue/ structure with sample data.

    Tests should pass ``project_dir=isolated_project_cue`` so project-level
    lookup never reads ``registry/services.yaml`` from the process cwd.
    """
    vault = tmp_path / ".cue"
    (vault / "vault").mkdir(parents=True)
    (vault / "registry").mkdir(parents=True)

    (vault / "vault" / "credentials.yaml").write_text(SAMPLE_CREDENTIALS)
    (vault / "registry" / "models.yaml").write_text(SAMPLE_MODELS)
    (vault / "registry" / "apis.yaml").write_text(SAMPLE_APIS)

    return vault


@pytest.fixture()
def empty_vault_dir(tmp_path: Path) -> Path:
    """Create a vault directory with no files (graceful-degradation tests)."""
    vault = tmp_path / ".cue"
    vault.mkdir(parents=True)
    return vault


@pytest.fixture()
def no_project_dir(tmp_path: Path) -> Path:
    """An empty directory that has no .cue/ for project_dir parameter."""
    d = tmp_path / "no-project"
    d.mkdir()
    return d


@pytest.fixture()
def isolated_project_cue(tmp_path: Path) -> Path:
    """A project ``.cue`` directory with no ``vault/`` — avoids cwd registry bleed in tests."""
    d = tmp_path / "isolated_spoke" / ".cue"
    d.mkdir(parents=True)
    return d
