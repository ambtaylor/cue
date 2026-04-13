"""Shared fixtures for vault installer tests."""

from __future__ import annotations

from pathlib import Path
from textwrap import dedent

import pytest

SAMPLE_SERVICES_YAML = dedent("""\
    version: 2
    services:
      duo:
        name: "DUO OAuth"
        description: "Organization SSO"
        category: auth
        fields:
          - {name: client_id, prompt: "DUO Client ID", secret: false}
          - {name: client_secret, prompt: "DUO Client Secret", secret: true}
        env_mapping:
          DUO_CLIENT_ID: duo.client_id
          DUO_CLIENT_SECRET: duo.client_secret
        health_check:
          strategy: oauth_token
          url_field: duo.token_url
          client_id_field: duo.client_id
          client_secret_field: duo.client_secret

      crm:
        name: "ExternalCRM"
        description: "Case data"
        category: data
        depends_on: [duo]
        fields:
          - {name: api_token, prompt: "ExternalCRM Token", secret: true}
        env_mapping:
          ExternalCRM_API_TOKEN: crm.api_token
          DUO_CLIENT_ID: duo.client_id
        health_check:
          strategy: http
          method: GET
          url_template: "{crm.proxy_url}"
          expect_status: [200]

      prompt-store:
        name: "PromptStore"
        description: "Tracing"
        category: ai
        fields:
          - {name: api_key, prompt: "LS Key", secret: true}
        env_mapping:
          LANGCHAIN_API_KEY: prompt-store.api_key
          LANGCHAIN_TRACING_V2: "true"
""")


@pytest.fixture()
def project_dir(tmp_path: Path) -> Path:
    """Create a temp project with .cue/vault/ and sample services.yaml."""
    vault = tmp_path / ".cue" / "vault"
    vault.mkdir(parents=True)
    (vault / "services.yaml").write_text(SAMPLE_SERVICES_YAML)
    return tmp_path
