"""Tests for scripts/map_api.py — API Map Generator.

Covers:
- OpenAPI 2.0 (Swagger), 3.0.x, and 3.1.x parsing
- $ref resolution (simple and nested)
- Markdown output validation
- CLI argument parsing
- Error handling (bad specs, unsupported versions)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

# Adjust import path — scripts/ is not a package, so we add it to sys.path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from map_api import (
    ApiMap,
    ApiMapWriteError,
    CapabilityDomain,
    EndpointParam,
    EndpointSpec,
    FileSource,
    HttpMethod,
    MarkdownRenderer,
    OpenApiParseError,
    UnsupportedSpecVersionError,
    UserIntent,
    build_parser,
    generate_api_map,
    parse_spec,
)


# ---------------------------------------------------------------------------
# Fixtures — Minimal OpenAPI specs
# ---------------------------------------------------------------------------

@pytest.fixture
def openapi_30_spec() -> dict[str, Any]:
    """Minimal OpenAPI 3.0 spec with one endpoint."""
    return {
        "openapi": "3.0.3",
        "info": {"title": "Test API", "version": "1.0.0"},
        "servers": [{"url": "https://api.test.com/v1"}],
        "security": [{"bearerAuth": []}],
        "components": {
            "securitySchemes": {
                "bearerAuth": {"type": "http", "scheme": "bearer"},
            },
            "schemas": {
                "User": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "email": {"type": "string", "description": "User email"},
                        "name": {"type": "string"},
                    },
                },
                "UserCreate": {
                    "type": "object",
                    "properties": {
                        "email": {"type": "string"},
                        "name": {"type": "string"},
                    },
                },
            },
        },
        "tags": [
            {"name": "users", "description": "User management endpoints"},
        ],
        "paths": {
            "/users": {
                "get": {
                    "tags": ["users"],
                    "summary": "List all users",
                    "parameters": [
                        {
                            "name": "page",
                            "in": "query",
                            "schema": {"type": "integer"},
                            "required": False,
                            "description": "Page number",
                        },
                    ],
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {"$ref": "#/components/schemas/User"},
                                    },
                                },
                            },
                        },
                    },
                },
                "post": {
                    "tags": ["users"],
                    "summary": "Create a new user",
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/UserCreate"},
                            },
                        },
                    },
                    "responses": {
                        "201": {
                            "description": "Created",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/User"},
                                },
                            },
                        },
                    },
                },
            },
            "/users/{user_id}": {
                "parameters": [
                    {
                        "name": "user_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string"},
                        "description": "User ID",
                    },
                ],
                "get": {
                    "tags": ["users"],
                    "summary": "Get user by ID",
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/User"},
                                },
                            },
                        },
                    },
                },
            },
        },
    }


@pytest.fixture
def openapi_31_spec() -> dict[str, Any]:
    """Minimal OpenAPI 3.1 spec."""
    return {
        "openapi": "3.1.0",
        "info": {"title": "Test API 3.1", "version": "2.0.0"},
        "servers": [{"url": "https://api.test31.com"}],
        "paths": {
            "/items": {
                "get": {
                    "summary": "List items",
                    "responses": {
                        "200": {
                            "description": "OK",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "items": {"type": "array", "items": {"type": "string"}},
                                        },
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
    }


@pytest.fixture
def swagger_20_spec() -> dict[str, Any]:
    """Minimal Swagger 2.0 spec."""
    return {
        "swagger": "2.0",
        "info": {"title": "Legacy API", "version": "0.9.0"},
        "host": "legacy.api.com",
        "basePath": "/api",
        "schemes": ["https"],
        "securityDefinitions": {
            "apiKey": {"type": "apiKey", "name": "X-API-Key", "in": "header"},
        },
        "security": [{"apiKey": []}],
        "paths": {
            "/cases": {
                "get": {
                    "tags": ["cases"],
                    "summary": "List cases",
                    "parameters": [
                        {
                            "name": "status",
                            "in": "query",
                            "type": "string",
                            "description": "Filter by status",
                        },
                    ],
                    "responses": {
                        "200": {
                            "description": "OK",
                            "schema": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "id": {"type": "string"},
                                        "title": {"type": "string"},
                                    },
                                },
                            },
                        },
                    },
                },
                "post": {
                    "tags": ["cases"],
                    "summary": "Create a case",
                    "parameters": [
                        {
                            "name": "body",
                            "in": "body",
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "title": {"type": "string"},
                                    "description": {"type": "string"},
                                },
                            },
                        },
                    ],
                    "responses": {
                        "201": {
                            "description": "Created",
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "id": {"type": "string"},
                                    "title": {"type": "string"},
                                },
                            },
                        },
                    },
                },
            },
        },
    }


@pytest.fixture
def spec_with_nested_refs() -> dict[str, Any]:
    """Spec with nested $ref chains to test deep resolution."""
    return {
        "openapi": "3.0.0",
        "info": {"title": "Nested Refs API", "version": "1.0.0"},
        "servers": [{"url": "https://nested.api.com"}],
        "components": {
            "schemas": {
                "Address": {
                    "type": "object",
                    "properties": {
                        "street": {"type": "string"},
                        "city": {"type": "string"},
                    },
                },
                "Company": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "address": {"$ref": "#/components/schemas/Address"},
                    },
                },
                "Employee": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "company": {"$ref": "#/components/schemas/Company"},
                    },
                },
            },
        },
        "paths": {
            "/employees": {
                "get": {
                    "summary": "List employees",
                    "responses": {
                        "200": {
                            "description": "OK",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {"$ref": "#/components/schemas/Employee"},
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
    }


# ---------------------------------------------------------------------------
# Tests: Version Detection
# ---------------------------------------------------------------------------

class TestVersionDetection:
    """Test that the parser correctly detects and validates spec versions."""

    @pytest.mark.parametrize(
        "spec, expected_version",
        [
            ({"openapi": "3.0.3", "info": {}, "paths": {}}, "3.0.3"),
            ({"openapi": "3.1.0", "info": {}, "paths": {}}, "3.1.0"),
            ({"swagger": "2.0", "info": {}, "paths": {}}, "2.0"),
        ],
        ids=["openapi-3.0", "openapi-3.1", "swagger-2.0"],
    )
    def test_supported_versions(self, spec: dict[str, Any], expected_version: str) -> None:
        result = parse_spec(spec, project_name="test")
        assert result.project_name == "test"

    @pytest.mark.parametrize(
        "spec",
        [
            {"openapi": "4.0.0", "info": {}, "paths": {}},
            {"swagger": "1.0", "info": {}, "paths": {}},
        ],
        ids=["openapi-4.0", "swagger-1.0"],
    )
    def test_unsupported_versions(self, spec: dict[str, Any]) -> None:
        with pytest.raises(UnsupportedSpecVersionError):
            parse_spec(spec, project_name="test")

    def test_missing_version_field(self) -> None:
        with pytest.raises(OpenApiParseError, match="No 'openapi' or 'swagger' field"):
            parse_spec({"info": {}, "paths": {}}, project_name="test")


# ---------------------------------------------------------------------------
# Tests: OpenAPI 3.0 Parsing
# ---------------------------------------------------------------------------

class TestOpenApi30Parsing:
    """Test parsing of OpenAPI 3.0 specs."""

    def test_parses_basic_info(self, openapi_30_spec: dict[str, Any]) -> None:
        result = parse_spec(openapi_30_spec, project_name="TestProject", aliases=["TP", "Test"])
        assert result.project_name == "TestProject"
        assert result.base_url == "https://api.test.com/v1"
        assert result.version == "1.0.0"
        assert result.aliases == ["TP", "Test"]

    def test_extracts_bearer_auth(self, openapi_30_spec: dict[str, Any]) -> None:
        result = parse_spec(openapi_30_spec, project_name="test")
        assert result.auth_scheme == "Bearer token"
        assert "Bearer" in result.auth_header

    def test_groups_by_tags(self, openapi_30_spec: dict[str, Any]) -> None:
        result = parse_spec(openapi_30_spec, project_name="test")
        assert len(result.domains) == 1
        assert result.domains[0].name == "users"

    def test_extracts_all_endpoints(self, openapi_30_spec: dict[str, Any]) -> None:
        result = parse_spec(openapi_30_spec, project_name="test")
        intents = result.domains[0].intents
        methods = {i.endpoint.method for i in intents}
        assert HttpMethod.GET in methods
        assert HttpMethod.POST in methods
        assert len(intents) == 3  # GET /users, POST /users, GET /users/{user_id}

    def test_extracts_parameters(self, openapi_30_spec: dict[str, Any]) -> None:
        result = parse_spec(openapi_30_spec, project_name="test")
        list_users = next(i for i in result.domains[0].intents if i.intent == "List all users")
        assert len(list_users.endpoint.parameters) == 1
        assert list_users.endpoint.parameters[0].name == "page"
        assert list_users.endpoint.parameters[0].location == "query"

    def test_inherits_path_level_params(self, openapi_30_spec: dict[str, Any]) -> None:
        result = parse_spec(openapi_30_spec, project_name="test")
        get_by_id = next(i for i in result.domains[0].intents if i.intent == "Get user by ID")
        assert any(p.name == "user_id" for p in get_by_id.endpoint.parameters)

    def test_resolves_request_body_ref(self, openapi_30_spec: dict[str, Any]) -> None:
        result = parse_spec(openapi_30_spec, project_name="test")
        create_user = next(i for i in result.domains[0].intents if i.intent == "Create a new user")
        body = create_user.endpoint.request_body_schema
        assert body is not None
        assert "properties" in body
        assert "email" in body["properties"]

    def test_resolves_response_ref(self, openapi_30_spec: dict[str, Any]) -> None:
        result = parse_spec(openapi_30_spec, project_name="test")
        get_by_id = next(i for i in result.domains[0].intents if i.intent == "Get user by ID")
        resp = get_by_id.endpoint.response_schema
        assert resp is not None
        assert "properties" in resp
        assert "id" in resp["properties"]


# ---------------------------------------------------------------------------
# Tests: OpenAPI 3.1 Parsing
# ---------------------------------------------------------------------------

class TestOpenApi31Parsing:
    """Test parsing of OpenAPI 3.1 specs."""

    def test_parses_31_spec(self, openapi_31_spec: dict[str, Any]) -> None:
        result = parse_spec(openapi_31_spec, project_name="test31")
        assert result.project_name == "test31"
        assert result.version == "2.0.0"
        assert result.base_url == "https://api.test31.com"

    def test_extracts_endpoints(self, openapi_31_spec: dict[str, Any]) -> None:
        result = parse_spec(openapi_31_spec, project_name="test31")
        assert len(result.domains) >= 1
        total_intents = sum(len(d.intents) for d in result.domains)
        assert total_intents == 1


# ---------------------------------------------------------------------------
# Tests: Swagger 2.0 Parsing
# ---------------------------------------------------------------------------

class TestSwagger20Parsing:
    """Test parsing of Swagger 2.0 specs."""

    def test_parses_swagger_20(self, swagger_20_spec: dict[str, Any]) -> None:
        result = parse_spec(swagger_20_spec, project_name="legacy")
        assert result.project_name == "legacy"
        assert result.base_url == "https://legacy.api.com/api"
        assert result.version == "0.9.0"

    def test_extracts_api_key_auth(self, swagger_20_spec: dict[str, Any]) -> None:
        result = parse_spec(swagger_20_spec, project_name="legacy")
        assert "API Key" in result.auth_scheme
        assert "X-API-Key" in result.auth_header

    def test_extracts_swagger_body_param(self, swagger_20_spec: dict[str, Any]) -> None:
        result = parse_spec(swagger_20_spec, project_name="legacy")
        create_case = next(
            i for i in result.domains[0].intents if "Create" in i.intent
        )
        assert create_case.endpoint.request_body_schema is not None
        assert "properties" in create_case.endpoint.request_body_schema


# ---------------------------------------------------------------------------
# Tests: $ref Resolution
# ---------------------------------------------------------------------------

class TestRefResolution:
    """Test $ref resolution, including nested chains and circular refs."""

    def test_nested_ref_resolution(self, spec_with_nested_refs: dict[str, Any]) -> None:
        result = parse_spec(spec_with_nested_refs, project_name="nested")
        employees_domain = result.domains[0]
        list_intent = employees_domain.intents[0]
        resp_schema = list_intent.endpoint.response_schema
        assert resp_schema is not None
        items = resp_schema.get("items", {})
        props = items.get("properties", {})
        assert "name" in props
        assert "company" in props
        company_props = props["company"].get("properties", {})
        assert "name" in company_props
        assert "address" in company_props
        address_props = company_props["address"].get("properties", {})
        assert "street" in address_props
        assert "city" in address_props

    def test_circular_ref_hits_depth_limit(self) -> None:
        """A self-referencing schema must not infinite-loop; it returns a placeholder."""
        spec: dict[str, Any] = {
            "openapi": "3.0.0",
            "info": {"title": "Circular", "version": "1"},
            "components": {
                "schemas": {
                    "TreeNode": {
                        "type": "object",
                        "properties": {
                            "value": {"type": "string"},
                            "children": {
                                "type": "array",
                                "items": {"$ref": "#/components/schemas/TreeNode"},
                            },
                        },
                    },
                },
            },
            "paths": {
                "/tree": {
                    "get": {
                        "summary": "Get tree",
                        "responses": {
                            "200": {
                                "description": "OK",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/TreeNode"},
                                    },
                                },
                            },
                        },
                    },
                },
            },
        }
        result = parse_spec(spec, project_name="circular-test")
        assert len(result.domains) == 1
        resp = result.domains[0].intents[0].endpoint.response_schema
        assert resp is not None
        assert "properties" in resp

    def test_allof_schema_merging(self) -> None:
        """allOf schemas are merged into a single resolved schema."""
        spec: dict[str, Any] = {
            "openapi": "3.0.0",
            "info": {"title": "AllOf API", "version": "1"},
            "components": {
                "schemas": {
                    "Base": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                        },
                    },
                    "Extended": {
                        "allOf": [
                            {"$ref": "#/components/schemas/Base"},
                            {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string"},
                                    "email": {"type": "string"},
                                },
                            },
                        ],
                    },
                },
            },
            "paths": {
                "/items": {
                    "get": {
                        "summary": "Get item",
                        "responses": {
                            "200": {
                                "description": "OK",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/Extended"},
                                    },
                                },
                            },
                        },
                    },
                },
            },
        }
        result = parse_spec(spec, project_name="allof-test")
        resp = result.domains[0].intents[0].endpoint.response_schema
        assert resp is not None
        props = resp.get("properties", {})
        assert "id" in props
        assert "name" in props
        assert "email" in props


# ---------------------------------------------------------------------------
# Tests: max_endpoints Cap
# ---------------------------------------------------------------------------

class TestMaxEndpoints:
    """Test the --max-endpoints limiter."""

    def test_caps_output(self, openapi_30_spec: dict[str, Any]) -> None:
        result = parse_spec(openapi_30_spec, project_name="test", max_endpoints=2)
        total_intents = sum(len(d.intents) for d in result.domains)
        assert total_intents == 2  # Capped at 2 out of 3


# ---------------------------------------------------------------------------
# Tests: Markdown Rendering
# ---------------------------------------------------------------------------

class TestMarkdownRendering:
    """Test the Markdown renderer output."""

    def test_renders_header(self) -> None:
        api_map = ApiMap(
            project_name="TestAPI",
            base_url="https://api.test.com",
            version="1.0.0",
            auth_scheme="Bearer token",
            auth_header="Authorization: Bearer {token}",
            aliases=["test", "tapi"],
            generated_from="test.json",
            generated_at="2026-02-17T00:00:00Z",
        )
        renderer = MarkdownRenderer()
        md = renderer.render(api_map)
        assert "# API KNOWLEDGE BASE: TestAPI" in md
        assert "**Base URL:** `https://api.test.com`" in md
        assert "**Aliases:** test, tapi" in md

    def test_renders_endpoint(self) -> None:
        api_map = ApiMap(
            project_name="TestAPI",
            base_url="https://api.test.com",
            version="1.0.0",
            auth_scheme="Bearer token",
            auth_header="Authorization: Bearer {token}",
            domains=[
                CapabilityDomain(
                    name="Users",
                    intents=[
                        UserIntent(
                            intent="Get user by ID",
                            endpoint=EndpointSpec(
                                method=HttpMethod.GET,
                                path="/users/{id}",
                                summary="Get user by ID",
                                parameters=(
                                    EndpointParam(
                                        name="id",
                                        location="path",
                                        type="string",
                                        required=True,
                                        description="User ID",
                                    ),
                                ),
                                response_schema={
                                    "type": "object",
                                    "properties": {
                                        "id": {"type": "string"},
                                        "email": {"type": "string"},
                                    },
                                },
                            ),
                        ),
                    ],
                ),
            ],
        )
        renderer = MarkdownRenderer()
        md = renderer.render(api_map)
        assert "## Users" in md
        assert "### Get user by ID" in md
        assert "`GET /users/{id}`" in md
        assert "| id | path | string | Yes | User ID |" in md
        assert "Response (success):" in md

    def test_renders_request_body(self) -> None:
        api_map = ApiMap(
            project_name="TestAPI",
            base_url="https://api.test.com",
            version="1.0.0",
            auth_scheme="Bearer",
            auth_header="Authorization: Bearer {token}",
            domains=[
                CapabilityDomain(
                    name="Users",
                    intents=[
                        UserIntent(
                            intent="Create user",
                            endpoint=EndpointSpec(
                                method=HttpMethod.POST,
                                path="/users",
                                summary="Create user",
                                request_body_schema={
                                    "type": "object",
                                    "properties": {
                                        "email": {"type": "string"},
                                        "name": {"type": "string"},
                                    },
                                },
                            ),
                        ),
                    ],
                ),
            ],
        )
        renderer = MarkdownRenderer()
        md = renderer.render(api_map)
        assert "Request Body:" in md
        assert '"email"' in md


# ---------------------------------------------------------------------------
# Tests: CLI Argument Parsing
# ---------------------------------------------------------------------------

class TestCliParsing:
    """Test the argparse configuration."""

    def test_required_args(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["spec.json", "--name", "my-api"])
        assert args.source == "spec.json"
        assert args.name == "my-api"
        assert args.output == "docs/_ai_system/knowledge/"

    def test_all_args(self) -> None:
        parser = build_parser()
        args = parser.parse_args([
            "https://api.com/spec.json",
            "--name", "my-api",
            "--output", "/tmp/out",
            "--aliases", "API,MyAPI,ma",
            "--max-endpoints", "50",
        ])
        assert args.source == "https://api.com/spec.json"
        assert args.name == "my-api"
        assert args.output == "/tmp/out"
        assert args.aliases == "API,MyAPI,ma"
        assert args.max_endpoints == 50

    def test_missing_required_name(self) -> None:
        parser = build_parser()
        with pytest.raises(SystemExit):
            parser.parse_args(["spec.json"])


# ---------------------------------------------------------------------------
# Tests: File Source
# ---------------------------------------------------------------------------

class TestFileSource:
    """Test loading specs from local files."""

    def test_loads_valid_json(self, tmp_path: Path) -> None:
        spec_data = {"openapi": "3.0.0", "info": {"title": "X", "version": "1"}, "paths": {}}
        spec_file = tmp_path / "spec.json"
        spec_file.write_text(json.dumps(spec_data))
        source = FileSource(spec_file)
        result = source.load()
        assert result["openapi"] == "3.0.0"

    def test_raises_on_missing_file(self, tmp_path: Path) -> None:
        source = FileSource(tmp_path / "nonexistent.json")
        with pytest.raises(OpenApiParseError, match="File not found"):
            source.load()

    def test_raises_on_invalid_json(self, tmp_path: Path) -> None:
        bad_file = tmp_path / "bad.json"
        bad_file.write_text("not json {{{")
        source = FileSource(bad_file)
        with pytest.raises(OpenApiParseError, match="Invalid JSON"):
            source.load()


# ---------------------------------------------------------------------------
# Tests: End-to-End Generation
# ---------------------------------------------------------------------------

class TestEndToEndGeneration:
    """Test the full generate_api_map pipeline with local file input."""

    def test_generates_markdown_file(
        self,
        tmp_path: Path,
        openapi_30_spec: dict[str, Any],
    ) -> None:
        spec_file = tmp_path / "input.json"
        spec_file.write_text(json.dumps(openapi_30_spec))

        output_dir = tmp_path / "output"
        result_path = generate_api_map(
            source=str(spec_file),
            project_name="My Test API",
            output_dir=output_dir,
            aliases=["MTA", "test-api"],
        )

        assert result_path.exists()
        assert result_path.name == "api-map-my-test-api.md"
        content = result_path.read_text()
        assert "# API KNOWLEDGE BASE: My Test API" in content
        assert "**Aliases:** MTA, test-api" in content
        assert "## users" in content

    def test_respects_max_endpoints(
        self,
        tmp_path: Path,
        openapi_30_spec: dict[str, Any],
    ) -> None:
        spec_file = tmp_path / "input.json"
        spec_file.write_text(json.dumps(openapi_30_spec))

        output_dir = tmp_path / "output"
        result_path = generate_api_map(
            source=str(spec_file),
            project_name="capped",
            output_dir=output_dir,
            max_endpoints=1,
        )

        content = result_path.read_text()
        assert content.count("### ") == 1  # Only 1 intent rendered


# ---------------------------------------------------------------------------
# Tests: Edge Cases
# ---------------------------------------------------------------------------

class TestAuthExtraction:
    """Test auth scheme detection across different security configurations."""

    def test_oauth2_auth(self) -> None:
        spec: dict[str, Any] = {
            "openapi": "3.0.0",
            "info": {"title": "OAuth API", "version": "1"},
            "components": {
                "securitySchemes": {
                    "oauth2": {
                        "type": "oauth2",
                        "flows": {
                            "clientCredentials": {
                                "tokenUrl": "/oauth/token",
                                "scopes": {},
                            },
                        },
                    },
                },
            },
            "paths": {},
        }
        result = parse_spec(spec, project_name="oauth-test")
        assert result.auth_scheme == "OAuth2"
        assert "Bearer" in result.auth_header

    def test_api_key_query_param(self) -> None:
        spec: dict[str, Any] = {
            "openapi": "3.0.0",
            "info": {"title": "Query Key API", "version": "1"},
            "components": {
                "securitySchemes": {
                    "queryAuth": {
                        "type": "apiKey",
                        "name": "api_key",
                        "in": "query",
                    },
                },
            },
            "paths": {},
        }
        result = parse_spec(spec, project_name="query-key-test")
        assert "API Key" in result.auth_scheme
        assert "query" in result.auth_scheme


# ---------------------------------------------------------------------------
# Tests: Write Error Handling
# ---------------------------------------------------------------------------

class TestWriteErrors:
    """Test error handling during file generation."""

    def test_write_to_invalid_path(self, openapi_30_spec: dict[str, Any], tmp_path: Path) -> None:
        spec_file = tmp_path / "input.json"
        spec_file.write_text(json.dumps(openapi_30_spec))

        invalid_dir = Path("/nonexistent/deeply/nested/path/that/cannot/exist")
        with pytest.raises(ApiMapWriteError):
            generate_api_map(
                source=str(spec_file),
                project_name="fail-test",
                output_dir=invalid_dir,
            )


# ---------------------------------------------------------------------------
# Tests: CLI main() Integration
# ---------------------------------------------------------------------------

class TestMainCli:
    """Test the main() CLI entry point end-to-end."""

    def test_main_success(self, tmp_path: Path, openapi_30_spec: dict[str, Any]) -> None:
        from map_api import main

        spec_file = tmp_path / "spec.json"
        spec_file.write_text(json.dumps(openapi_30_spec))
        output_dir = tmp_path / "output"

        exit_code = main([
            str(spec_file),
            "--name", "cli-test",
            "--output", str(output_dir),
            "--aliases", "CT,CliTest",
        ])
        assert exit_code == 0
        generated = output_dir / "api-map-cli-test.md"
        assert generated.exists()
        content = generated.read_text()
        assert "CT, CliTest" in content

    def test_main_bad_source(self, tmp_path: Path) -> None:
        from map_api import main

        exit_code = main([
            str(tmp_path / "does-not-exist.json"),
            "--name", "bad-test",
            "--output", str(tmp_path / "out"),
        ])
        assert exit_code == 1

    def test_main_with_max_endpoints(
        self,
        tmp_path: Path,
        openapi_30_spec: dict[str, Any],
    ) -> None:
        from map_api import main

        spec_file = tmp_path / "spec.json"
        spec_file.write_text(json.dumps(openapi_30_spec))
        output_dir = tmp_path / "output"

        exit_code = main([
            str(spec_file),
            "--name", "capped-cli",
            "--output", str(output_dir),
            "--max-endpoints", "1",
        ])
        assert exit_code == 0
        content = (output_dir / "api-map-capped-cli.md").read_text()
        assert content.count("### ") == 1


# ---------------------------------------------------------------------------
# Tests: Edge Cases
# ---------------------------------------------------------------------------

class TestEdgeCases:
    """Edge cases and graceful degradation."""

    def test_spec_with_no_tags_groups_by_path(self) -> None:
        spec: dict[str, Any] = {
            "openapi": "3.0.0",
            "info": {"title": "No Tags", "version": "1"},
            "paths": {
                "/health": {
                    "get": {
                        "summary": "Health check",
                        "responses": {"200": {"description": "OK"}},
                    },
                },
            },
        }
        result = parse_spec(spec, project_name="test")
        assert len(result.domains) == 1
        assert result.domains[0].name == "Health"

    def test_spec_with_no_auth(self) -> None:
        spec: dict[str, Any] = {
            "openapi": "3.0.0",
            "info": {"title": "No Auth", "version": "1"},
            "paths": {
                "/public": {
                    "get": {
                        "summary": "Public endpoint",
                        "responses": {"200": {"description": "OK"}},
                    },
                },
            },
        }
        result = parse_spec(spec, project_name="test")
        assert result.auth_scheme == "Unknown"

    def test_empty_paths(self) -> None:
        spec: dict[str, Any] = {
            "openapi": "3.0.0",
            "info": {"title": "Empty", "version": "1"},
            "paths": {},
        }
        result = parse_spec(spec, project_name="test")
        assert result.domains == []

    def test_tag_description_is_extracted(self) -> None:
        spec: dict[str, Any] = {
            "openapi": "3.0.0",
            "info": {"title": "Tagged", "version": "1"},
            "tags": [
                {"name": "billing", "description": "Billing and invoicing operations"},
            ],
            "paths": {
                "/invoices": {
                    "get": {
                        "tags": ["billing"],
                        "summary": "List invoices",
                        "responses": {"200": {"description": "OK"}},
                    },
                },
            },
        }
        result = parse_spec(spec, project_name="test")
        assert result.domains[0].description == "Billing and invoicing operations"

    def test_operation_without_summary_uses_method_path(self) -> None:
        spec: dict[str, Any] = {
            "openapi": "3.0.0",
            "info": {"title": "No Summary", "version": "1"},
            "paths": {
                "/ping": {
                    "get": {
                        "responses": {"200": {"description": "pong"}},
                    },
                },
            },
        }
        result = parse_spec(spec, project_name="test")
        intent = result.domains[0].intents[0]
        assert "GET" in intent.intent
        assert "/ping" in intent.intent

    def test_defaults_project_name_from_info_title(self) -> None:
        spec: dict[str, Any] = {
            "openapi": "3.0.0",
            "info": {"title": "My Great Service", "version": "3.2.1"},
            "paths": {},
        }
        result = parse_spec(spec)
        assert result.project_name == "My Great Service"
        assert result.version == "3.2.1"

    def test_cookie_params_are_excluded(self) -> None:
        spec: dict[str, Any] = {
            "openapi": "3.0.0",
            "info": {"title": "Cookie Test", "version": "1"},
            "paths": {
                "/data": {
                    "get": {
                        "summary": "Get data",
                        "parameters": [
                            {"name": "session", "in": "cookie", "schema": {"type": "string"}},
                            {"name": "filter", "in": "query", "schema": {"type": "string"}},
                        ],
                        "responses": {"200": {"description": "OK"}},
                    },
                },
            },
        }
        result = parse_spec(spec, project_name="test")
        params = result.domains[0].intents[0].endpoint.parameters
        param_names = [p.name for p in params]
        assert "session" not in param_names
        assert "filter" in param_names
