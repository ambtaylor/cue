"""MCP tool: dac_scan_external — Find external service integrations.

Detects SDK imports, connection string patterns, and environment variable
naming conventions that indicate external service dependencies.

See: docs/_ai_system/standards/dac-architecture.md
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

logger = logging.getLogger(__name__)

_EXTERNAL_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    ("MongoDB", "database", re.compile(r"(?:MONGO|mongodb)[\w_]*(?:URI|URL|CONNECTION)", re.I)),
    ("MongoDB", "database", re.compile(r"(?:from\s+pymongo|import\s+pymongo|MongoClient)")),
    ("Redis", "cache", re.compile(r"(?:REDIS[\w_]*(?:URI|URL|HOST))", re.I)),
    ("Redis", "cache", re.compile(r"(?:from\s+redis|import\s+redis)")),
    ("PostgreSQL", "database", re.compile(r"(?:POSTGRES|PG)[\w_]*(?:URI|URL|HOST)", re.I)),
    ("PostgreSQL", "database", re.compile(r"(?:import\s+psycopg|from\s+psycopg)")),
    ("ExternalCRM", "external_api", re.compile(r"(?:CRM|EXTERNALCRM)[\w_]*", re.I)),
    ("ExternalCRM", "external_api", re.compile(r"(?:simple_crm|ExternalCRMAPI)")),
    ("AWS S3", "storage", re.compile(r"(?:AWS[\w_]*|S3[\w_]*BUCKET)", re.I)),
    ("AWS S3", "storage", re.compile(r"(?:import\s+boto3|from\s+boto3)")),
    ("OpenAI", "llm", re.compile(r"(?:OPENAI[\w_]*KEY|OPENAI[\w_]*API)", re.I)),
    ("OpenAI", "llm", re.compile(r"(?:from\s+openai|import\s+openai)")),
    ("LangChain", "llm_framework", re.compile(r"(?:from\s+langchain|import\s+langchain)")),
    ("LangGraph", "llm_framework", re.compile(r"(?:from\s+langgraph|import\s+langgraph)")),
    ("PromptStore", "observability", re.compile(r"PROMPTSTORE[\w_]*", re.I)),
    ("Elasticsearch", "search", re.compile(r"(?:ELASTIC|ES_)[\w_]*(?:URI|URL|HOST)", re.I)),
    ("RabbitMQ", "message_broker", re.compile(r"(?:RABBIT|AMQP)[\w_]*(?:URI|URL)", re.I)),
    ("Kafka", "message_broker", re.compile(r"(?:KAFKA)[\w_]*(?:BROKER|BOOTSTRAP)", re.I)),
    ("Neo4j", "graph_db", re.compile(r"(?:NEO4J)[\w_]*(?:URI|URL|BOLT)", re.I)),
    ("Neo4j", "graph_db", re.compile(r"(?:from\s+neo4j|import\s+neo4j)")),
]


def _scan(repo_path: Path) -> list[dict[str, Any]]:
    """Scan repo files for external integration patterns."""
    externals: dict[str, dict[str, Any]] = {}

    scan_extensions = {"*.py", "*.js", "*.ts", "*.mjs", "*.go", "*.yaml", "*.yml", "*.env", ".env*"}
    files: list[Path] = []
    for ext in scan_extensions:
        files.extend(repo_path.rglob(ext))

    for f in files:
        if any(skip in str(f) for skip in (".venv", "node_modules", "__pycache__")):
            continue
        try:
            content = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        for svc_name, svc_type, pattern in _EXTERNAL_PATTERNS:
            matches = pattern.findall(content)
            if matches:
                key = svc_name
                if key not in externals:
                    externals[key] = {
                        "name": svc_name,
                        "type": svc_type,
                        "evidence": [],
                    }
                externals[key]["evidence"].append(
                    f"{f.relative_to(repo_path)}: {matches[0][:60]}"
                )

    for ext in externals.values():
        ext["evidence"] = ext["evidence"][:5]

    return list(externals.values())


def register(mcp: FastMCP) -> None:
    """Register dac_scan_external tool on the MCP server."""

    @mcp.tool()
    def dac_scan_external(repo_path: str) -> dict[str, Any]:
        """Find external service integrations in a repository.

        Detects SDK imports, connection string patterns, and env var
        naming conventions that indicate external dependencies (databases,
        APIs, message brokers, LLM services).

        Args:
            repo_path: Absolute path to the repository root.

        Returns:
            A dict with status and discovered external integrations.
        """
        root = Path(repo_path)
        if not root.is_dir():
            return {"status": "error", "error": f"Directory not found: {repo_path}"}

        try:
            externals = _scan(root)
            logger.info("Found %d external integration(s) in %s", len(externals), repo_path)
            return {"status": "ok", "data": {"externals": externals}}
        except Exception as exc:
            logger.error("External scan failed: %s", exc, exc_info=True)
            return {"status": "error", "error": str(exc)}
