#!/usr/bin/env python3
"""API Map Generator — converts OpenAPI/Swagger specs into structured Markdown API Maps.

Produces Markdown files consumed by Cue Coding Agents so they can generate
correct integration code without users pasting raw documentation into chat.

Usage:
    python scripts/map_api.py <source> --name <project-name> [options]

Arguments:
    source              URL or local file path to OpenAPI/Swagger JSON

Options:
    --name, -n          Project name (used in header and filename)
    --output, -o        Output directory (default: docs/_ai_system/knowledge/)
    --aliases, -a       Comma-separated project aliases (e.g., "ML API,Knowledge Service")
    --max-endpoints     Max endpoints to include (default: unlimited)
    --version           Show script version
    --help              Show help

Examples:
    python scripts/map_api.py https://api.example.com/openapi.json --name ml-api --aliases "ML API,Knowledge Service"
    python scripts/map_api.py ./docs/references/design/openapi.json --name example-backend
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from pathlib import Path
from typing import Any, Protocol

logger = logging.getLogger(__name__)

__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------


class HttpMethod(StrEnum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"


@dataclass(frozen=True)
class EndpointParam:
    """A single query/path/header parameter."""

    name: str
    location: str  # "path" | "query" | "header"
    type: str  # JSON Schema type string
    required: bool = False
    description: str = ""


@dataclass(frozen=True)
class EndpointSpec:
    """One API endpoint distilled to what a Coding Agent needs."""

    method: HttpMethod
    path: str
    summary: str
    description: str = ""
    parameters: tuple[EndpointParam, ...] = ()
    request_body_schema: dict[str, Any] | None = None
    response_schema: dict[str, Any] | None = None
    auth_required: bool = True
    tags: tuple[str, ...] = ()


@dataclass
class UserIntent:
    """A human-readable action mapped to an endpoint."""

    intent: str  # e.g., "Fetch case details by ID"
    endpoint: EndpointSpec
    example_payload: str = ""  # JSON string, optional


@dataclass
class CapabilityDomain:
    """A group of related endpoints (derived from OpenAPI tags)."""

    name: str
    description: str = ""
    intents: list[UserIntent] = field(default_factory=list)


@dataclass
class ApiMap:
    """The top-level structure of a generated API Map."""

    project_name: str
    base_url: str
    version: str
    auth_scheme: str  # e.g., "Bearer token", "OAuth2", "API Key"
    auth_header: str  # e.g., "Authorization: Bearer {token}"
    aliases: list[str] = field(default_factory=list)
    domains: list[CapabilityDomain] = field(default_factory=list)
    generated_from: str = ""  # Source URL or file path
    generated_at: str = ""  # ISO timestamp


# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------


class KnowledgeError(Exception):
    """Base for all knowledge ingestion errors."""


class OpenApiParseError(KnowledgeError):
    """Failed to parse the OpenAPI/Swagger spec."""

    def __init__(self, source: str, reason: str) -> None:
        super().__init__(f"Failed to parse OpenAPI spec from {source}: {reason}")
        self.source = source
        self.reason = reason


class UnsupportedSpecVersionError(KnowledgeError):
    """OpenAPI spec version is not supported."""

    def __init__(self, version: str) -> None:
        super().__init__(
            f"Unsupported OpenAPI version: {version}. Supported: 3.0.x, 3.1.x, 2.0 (Swagger)"
        )
        self.version = version


class ApiMapWriteError(KnowledgeError):
    """Failed to write the API Map file."""

    def __init__(self, path: str, reason: str) -> None:
        super().__init__(f"Failed to write API Map to {path}: {reason}")
        self.path = path
        self.reason = reason


# ---------------------------------------------------------------------------
# Protocols
# ---------------------------------------------------------------------------


class OpenApiSource(Protocol):
    """Reads an OpenAPI spec from URL or file."""

    def load(self) -> dict[str, Any]: ...


class ApiMapRenderer(Protocol):
    """Renders an ApiMap into Markdown."""

    def render(self, api_map: ApiMap) -> str: ...


# ---------------------------------------------------------------------------
# Source Loaders
# ---------------------------------------------------------------------------


class FileSource:
    """Load an OpenAPI spec from a local JSON file."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> dict[str, Any]:
        try:
            text = self._path.read_text(encoding="utf-8")
            return json.loads(text)
        except FileNotFoundError as exc:
            raise OpenApiParseError(str(self._path), "File not found") from exc
        except json.JSONDecodeError as exc:
            raise OpenApiParseError(str(self._path), f"Invalid JSON: {exc}") from exc


class UrlSource:
    """Load an OpenAPI spec from a URL via httpx."""

    def __init__(self, url: str) -> None:
        self._url = url

    def load(self) -> dict[str, Any]:
        try:
            import httpx  # noqa: PLC0415 — lazy import keeps CLI fast when using local files
        except ImportError as exc:
            raise KnowledgeError(
                "httpx is required for URL sources. Install with: pip install 'httpx>=0.27,<1.0'"
            ) from exc

        try:
            response = httpx.get(self._url, timeout=30.0, follow_redirects=True)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            raise OpenApiParseError(
                self._url, f"HTTP {exc.response.status_code}"
            ) from exc
        except httpx.RequestError as exc:
            raise OpenApiParseError(self._url, f"Request failed: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise OpenApiParseError(self._url, f"Invalid JSON response: {exc}") from exc


def create_source(source: str) -> OpenApiSource:
    """Factory: return a FileSource or UrlSource based on the source string."""
    if source.startswith(("http://", "https://")):
        return UrlSource(source)
    return FileSource(Path(source))


# ---------------------------------------------------------------------------
# OpenAPI Parser
# ---------------------------------------------------------------------------

_REF_DEPTH_LIMIT = 10


def _resolve_ref(
    spec: dict[str, Any],
    ref: str,
    *,
    depth: int = 0,
) -> dict[str, Any]:
    """Resolve a JSON ``$ref`` pointer within the spec (depth-limited)."""
    if depth > _REF_DEPTH_LIMIT:
        return {"type": "object", "description": "[circular ref — depth limit reached]"}

    parts = ref.lstrip("#/").split("/")
    node: Any = spec
    for part in parts:
        decoded = part.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict):
            node = node.get(decoded, {})
        else:
            return {}

    if isinstance(node, dict) and "$ref" in node:
        return _resolve_ref(spec, node["$ref"], depth=depth + 1)
    return node if isinstance(node, dict) else {}


def _resolve_schema(
    spec: dict[str, Any],
    schema: dict[str, Any] | None,
    *,
    depth: int = 0,
) -> dict[str, Any] | None:
    """Recursively resolve ``$ref`` entries inside a schema object."""
    if schema is None:
        return None
    if depth > _REF_DEPTH_LIMIT:
        return {"type": "object", "description": "[circular ref]"}

    if "$ref" in schema:
        resolved = _resolve_ref(spec, schema["$ref"], depth=depth)
        return _resolve_schema(spec, resolved, depth=depth + 1)

    result: dict[str, Any] = {}
    for key, value in schema.items():
        if key == "properties" and isinstance(value, dict):
            result["properties"] = {
                prop_name: _resolve_schema(spec, prop_schema, depth=depth + 1) or {}
                for prop_name, prop_schema in value.items()
            }
        elif key == "items" and isinstance(value, dict):
            result["items"] = _resolve_schema(spec, value, depth=depth + 1)
        elif key == "allOf" and isinstance(value, list):
            merged: dict[str, Any] = {}
            for sub in value:
                resolved_sub = _resolve_schema(spec, sub, depth=depth + 1) or {}
                for mk, mv in resolved_sub.items():
                    if mk == "properties" and mk in merged and isinstance(mv, dict) and isinstance(merged[mk], dict):
                        merged[mk] = {**merged[mk], **mv}
                    else:
                        merged[mk] = mv
            result = merged
        else:
            result[key] = value

    return result


def _detect_version(spec: dict[str, Any]) -> str:
    """Return the OpenAPI/Swagger version string, or raise if unsupported."""
    if "openapi" in spec:
        version = spec["openapi"]
        if version.startswith(("3.0", "3.1")):
            return version
        raise UnsupportedSpecVersionError(version)

    if "swagger" in spec:
        version = spec["swagger"]
        if version.startswith("2."):
            return version
        raise UnsupportedSpecVersionError(version)

    raise OpenApiParseError("unknown", "No 'openapi' or 'swagger' field found in spec")


def _extract_base_url(spec: dict[str, Any], version: str) -> str:
    """Pull the API base URL from the spec."""
    if version.startswith("3."):
        servers = spec.get("servers", [])
        if servers and isinstance(servers[0], dict):
            return servers[0].get("url", "")
        return ""

    # Swagger 2.0
    host = spec.get("host", "")
    base_path = spec.get("basePath", "")
    schemes = spec.get("schemes", ["https"])
    scheme = schemes[0] if schemes else "https"
    return f"{scheme}://{host}{base_path}" if host else base_path


def _extract_auth(spec: dict[str, Any], version: str) -> tuple[str, str]:
    """Extract the primary authentication scheme and header pattern."""
    if version.startswith("3."):
        components = spec.get("components", {})
        security_schemes = components.get("securitySchemes", {})
    else:
        security_schemes = spec.get("securityDefinitions", {})

    for _name, scheme in security_schemes.items():
        scheme_type = scheme.get("type", "")
        if scheme_type == "http" and scheme.get("scheme", "").lower() == "bearer":
            return "Bearer token", "Authorization: Bearer {token}"
        if scheme_type == "oauth2":
            return "OAuth2", "Authorization: Bearer {token}"
        if scheme_type == "apiKey":
            header_name = scheme.get("name", "X-API-Key")
            location = scheme.get("in", "header")
            if location == "header":
                return f"API Key ({header_name})", f"{header_name}: {{api_key}}"
            return f"API Key ({location})", f"{header_name}={{api_key}}"

    return "Unknown", "See API documentation"


def _extract_params(
    spec: dict[str, Any],
    raw_params: list[dict[str, Any]],
) -> tuple[EndpointParam, ...]:
    """Convert OpenAPI parameter objects into EndpointParam tuples."""
    params: list[EndpointParam] = []
    for raw in raw_params:
        if "$ref" in raw:
            raw = _resolve_ref(spec, raw["$ref"])
        if not raw or raw.get("in") == "cookie":
            continue

        schema = raw.get("schema", {})
        if "$ref" in schema:
            schema = _resolve_ref(spec, schema["$ref"])

        params.append(
            EndpointParam(
                name=raw.get("name", ""),
                location=raw.get("in", "query"),
                type=schema.get("type", "string"),
                required=raw.get("required", False),
                description=raw.get("description", ""),
            )
        )
    return tuple(params)


def _extract_request_body(
    spec: dict[str, Any],
    operation: dict[str, Any],
    version: str,
) -> dict[str, Any] | None:
    """Extract and resolve the request body schema."""
    if version.startswith("3."):
        body = operation.get("requestBody", {})
        if "$ref" in body:
            body = _resolve_ref(spec, body["$ref"])
        content = body.get("content", {})
        json_content = content.get("application/json", {})
        schema = json_content.get("schema")
        return _resolve_schema(spec, schema)

    # Swagger 2.0 — body parameter
    params = operation.get("parameters", [])
    for param in params:
        if param.get("in") == "body":
            schema = param.get("schema")
            return _resolve_schema(spec, schema)
    return None


def _extract_response_schema(
    spec: dict[str, Any],
    operation: dict[str, Any],
    version: str,
) -> dict[str, Any] | None:
    """Extract the primary success response schema."""
    responses = operation.get("responses", {})
    for code in ("200", "201", "202"):
        response = responses.get(code)
        if not response:
            continue
        if "$ref" in response:
            response = _resolve_ref(spec, response["$ref"])

        if version.startswith("3."):
            content = response.get("content", {})
            json_content = content.get("application/json", {})
            schema = json_content.get("schema")
        else:
            schema = response.get("schema")

        return _resolve_schema(spec, schema)
    return None


def _slugify(text: str) -> str:
    """Convert text to a URL-friendly slug."""
    slug = text.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    return re.sub(r"-+", "-", slug).strip("-")


def parse_spec(
    spec: dict[str, Any],
    *,
    max_endpoints: int | None = None,
    project_name: str = "",
    aliases: list[str] | None = None,
    source_label: str = "",
) -> ApiMap:
    """Parse a loaded OpenAPI/Swagger spec into an ApiMap."""
    version = _detect_version(spec)
    base_url = _extract_base_url(spec, version)
    auth_scheme, auth_header = _extract_auth(spec, version)

    info = spec.get("info", {})
    api_version = info.get("version", "unknown")

    domains_by_tag: dict[str, CapabilityDomain] = {}
    endpoint_count = 0

    paths = spec.get("paths", {})
    for path_str, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue

        path_level_params = path_item.get("parameters", [])

        for method_str in ("get", "post", "put", "patch", "delete"):
            operation = path_item.get(method_str)
            if not isinstance(operation, dict):
                continue

            if max_endpoints is not None and endpoint_count >= max_endpoints:
                break

            tags = operation.get("tags", [_path_to_tag(path_str)])
            tag = tags[0] if tags else _path_to_tag(path_str)

            op_params = operation.get("parameters", [])
            all_params = path_level_params + op_params

            summary = operation.get("summary", "")
            description = operation.get("description", "")
            intent_text = summary or description or f"{method_str.upper()} {path_str}"

            security = operation.get("security", spec.get("security"))
            auth_required = bool(security)

            endpoint = EndpointSpec(
                method=HttpMethod(method_str.upper()),
                path=path_str,
                summary=summary,
                description=description,
                parameters=_extract_params(spec, all_params),
                request_body_schema=_extract_request_body(spec, operation, version),
                response_schema=_extract_response_schema(spec, operation, version),
                auth_required=auth_required,
                tags=tuple(tags),
            )

            intent = UserIntent(intent=intent_text, endpoint=endpoint)

            if tag not in domains_by_tag:
                tag_description = _find_tag_description(spec, tag)
                domains_by_tag[tag] = CapabilityDomain(
                    name=tag, description=tag_description
                )
            domains_by_tag[tag].intents.append(intent)
            endpoint_count += 1

        if max_endpoints is not None and endpoint_count >= max_endpoints:
            break

    return ApiMap(
        project_name=project_name or info.get("title", "Unknown API"),
        base_url=base_url,
        version=api_version,
        auth_scheme=auth_scheme,
        auth_header=auth_header,
        aliases=aliases or [],
        domains=list(domains_by_tag.values()),
        generated_from=source_label,
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )


def _path_to_tag(path_str: str) -> str:
    """Derive a tag name from the first meaningful path segment."""
    segments = [s for s in path_str.strip("/").split("/") if not s.startswith("{")]
    if segments:
        return segments[0].replace("-", " ").replace("_", " ").title()
    return "General"


def _find_tag_description(spec: dict[str, Any], tag_name: str) -> str:
    """Look up the description for a tag from the top-level tags list."""
    for tag_obj in spec.get("tags", []):
        if isinstance(tag_obj, dict) and tag_obj.get("name") == tag_name:
            return tag_obj.get("description", "")
    return ""


# ---------------------------------------------------------------------------
# Markdown Renderer
# ---------------------------------------------------------------------------


class MarkdownRenderer:
    """Render an ApiMap as a structured Markdown document."""

    def render(self, api_map: ApiMap) -> str:
        lines: list[str] = []
        self._render_header(api_map, lines)
        for domain in api_map.domains:
            self._render_domain(domain, lines)
        return "\n".join(lines)

    def _render_header(self, api_map: ApiMap, lines: list[str]) -> None:
        aliases_str = ", ".join(api_map.aliases) if api_map.aliases else api_map.project_name
        lines.extend(
            [
                f"# API KNOWLEDGE BASE: {api_map.project_name}",
                "",
                f"> **Base URL:** `{api_map.base_url}`",
                f"> **Version:** {api_map.version}",
                f"> **Auth:** {api_map.auth_scheme} via `{api_map.auth_header}`",
                f"> **Source:** {api_map.generated_from}",
                f"> **Generated:** {api_map.generated_at}",
                f"> **Aliases:** {aliases_str}",
                "",
                "---",
                "",
            ]
        )

    def _render_domain(self, domain: CapabilityDomain, lines: list[str]) -> None:
        lines.append(f"## {domain.name}")
        if domain.description:
            lines.extend(["", domain.description])
        lines.append("")

        for intent in domain.intents:
            self._render_intent(intent, lines)

    def _render_intent(self, intent: UserIntent, lines: list[str]) -> None:
        ep = intent.endpoint
        lines.extend(
            [
                f"### {intent.intent}",
                "",
                f"* **Endpoint:** `{ep.method.value} {ep.path}`",
                f"* **Auth:** {'Required' if ep.auth_required else 'None'}",
            ]
        )

        if ep.parameters:
            lines.extend(
                [
                    "* **Parameters:**",
                    "  | Name | In | Type | Required | Description |",
                    "  |------|----|------|----------|-------------|",
                ]
            )
            for param in ep.parameters:
                req_str = "Yes" if param.required else "No"
                lines.append(
                    f"  | {param.name} | {param.location} | {param.type} | {req_str} | {param.description} |"
                )
            lines.append("")

        if ep.request_body_schema:
            body_json = self._schema_to_example_json(ep.request_body_schema)
            lines.extend(
                [
                    "* **Request Body:**",
                    "```json",
                    body_json,
                    "```",
                    "",
                ]
            )

        if ep.response_schema:
            resp_json = self._schema_to_example_json(ep.response_schema)
            lines.extend(
                [
                    "* **Response (success):**",
                    "```json",
                    resp_json,
                    "```",
                    "",
                ]
            )

        lines.extend(["---", ""])

    def _schema_to_example_json(self, schema: dict[str, Any]) -> str:
        """Build a representative JSON example from a schema."""
        example = self._schema_to_example(schema)
        try:
            return json.dumps(example, indent=2)
        except (TypeError, ValueError):
            return json.dumps({"note": "schema too complex to auto-generate example"}, indent=2)

    def _schema_to_example(self, schema: dict[str, Any], depth: int = 0) -> Any:
        if depth > 5:
            return "..."

        if "example" in schema:
            return schema["example"]

        schema_type = schema.get("type", "object")

        if schema_type == "object":
            properties = schema.get("properties", {})
            if not properties:
                return {}
            return {
                prop_name: self._schema_to_example(prop_schema, depth + 1)
                for prop_name, prop_schema in properties.items()
            }

        if schema_type == "array":
            items = schema.get("items", {})
            return [self._schema_to_example(items, depth + 1)]

        type_examples: dict[str, Any] = {
            "string": f"string — {schema.get('description', 'value')}",
            "integer": 0,
            "number": 0.0,
            "boolean": True,
        }
        return type_examples.get(schema_type, f"<{schema_type}>")


# ---------------------------------------------------------------------------
# Generator (Orchestrator)
# ---------------------------------------------------------------------------


def generate_api_map(
    source: str,
    project_name: str,
    output_dir: Path,
    *,
    aliases: list[str] | None = None,
    max_endpoints: int | None = None,
) -> Path:
    """Load spec -> parse -> render -> write. Returns path to the created .md file."""
    loader = create_source(source)

    logger.info("Loading OpenAPI spec from %s", source)
    raw_spec = loader.load()

    logger.info("Parsing spec for project '%s'", project_name)
    api_map = parse_spec(
        raw_spec,
        max_endpoints=max_endpoints,
        project_name=project_name,
        aliases=aliases,
        source_label=source,
    )

    renderer = MarkdownRenderer()
    markdown = renderer.render(api_map)

    slug = _slugify(project_name)
    output_path = output_dir / f"api-map-{slug}.md"

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path.write_text(markdown, encoding="utf-8")
    except OSError as exc:
        raise ApiMapWriteError(str(output_path), str(exc)) from exc

    logger.info("API Map written to %s (%d domains, %d total intents)",
                output_path,
                len(api_map.domains),
                sum(len(d.intents) for d in api_map.domains))
    return output_path


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="map_api",
        description="Generate a Cue API Map from an OpenAPI/Swagger spec.",
    )
    parser.add_argument(
        "source",
        help="URL or local file path to OpenAPI/Swagger JSON",
    )
    parser.add_argument(
        "--name", "-n",
        required=True,
        help="Project name (used in header and filename slug)",
    )
    parser.add_argument(
        "--output", "-o",
        default="docs/_ai_system/knowledge/",
        help="Output directory (default: docs/_ai_system/knowledge/)",
    )
    parser.add_argument(
        "--aliases", "-a",
        default="",
        help='Comma-separated project aliases (e.g., "ML API,Knowledge Service")',
    )
    parser.add_argument(
        "--max-endpoints",
        type=int,
        default=None,
        help="Max endpoints to include (default: unlimited)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns 0 on success, 1 on error."""
    parser = build_parser()
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    aliases = [a.strip() for a in args.aliases.split(",") if a.strip()] if args.aliases else []

    try:
        output_path = generate_api_map(
            source=args.source,
            project_name=args.name,
            output_dir=Path(args.output),
            aliases=aliases,
            max_endpoints=args.max_endpoints,
        )
    except KnowledgeError as exc:
        logger.error("%s", exc)
        return 1

    print(f"\n✅ API Map generated: {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
