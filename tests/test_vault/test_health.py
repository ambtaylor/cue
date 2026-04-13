"""Tests for lib/cue_vault/health.py — mocked HTTP for each strategy."""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from cue_vault.health import (
    HealthResult,
    HealthStatus,
    _check_http,
    _check_mongodb,
    _check_neo4j,
    _check_oauth_token,
    _interpolate,
    _resolve_field,
    run_health_check,
)


class TestInterpolate:
    @pytest.mark.parametrize(
        "template, creds, expected",
        [
            ("{crm.proxy_url}", {"crm": {"proxy_url": "https://example.com"}}, "https://example.com"),
            ("{a.b}/path", {"a": {"b": "host"}}, "host/path"),
            ("no-placeholders", {}, "no-placeholders"),
            ("{missing.path}", {}, "{missing.path}"),
        ],
        ids=["simple", "in_path", "no_placeholder", "missing"],
    )
    def test_interpolation(self, template: str, creds: dict[str, Any], expected: str) -> None:
        assert _interpolate(template, creds) == expected


class TestResolveField:
    def test_valid_path(self) -> None:
        creds = {"duo": {"client_id": "abc"}}
        assert _resolve_field("duo.client_id", creds) == "abc"

    def test_missing_path(self) -> None:
        assert _resolve_field("x.y", {}) is None


class TestCheckHttp:
    def test_pass_on_expected_status(self) -> None:
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.__enter__ = MagicMock(return_value=mock_resp)
        mock_resp.__exit__ = MagicMock(return_value=False)

        with patch("urllib.request.urlopen", return_value=mock_resp):
            result = _check_http(
                "test_svc",
                {"method": "GET", "url_template": "https://example.com", "expect_status": [200]},
                {},
            )
        assert result.status == HealthStatus.PASS
        assert result.status_code == 200

    def test_fail_on_unexpected_status(self) -> None:
        mock_resp = MagicMock()
        mock_resp.status = 500

        with patch("urllib.request.urlopen", return_value=mock_resp):
            result = _check_http(
                "test_svc",
                {"method": "GET", "url_template": "https://example.com", "expect_status": [200]},
                {},
            )
        assert result.status == HealthStatus.FAIL

    def test_network_error(self) -> None:
        with patch("urllib.request.urlopen", side_effect=Exception("connection refused")):
            result = _check_http(
                "test_svc",
                {"method": "GET", "url_template": "https://example.com", "expect_status": [200]},
                {},
            )
        assert result.status == HealthStatus.FAIL
        assert "connection refused" in (result.error or "")

    def test_basic_auth_header(self) -> None:
        mock_resp = MagicMock()
        mock_resp.status = 200

        captured_req = {}

        def capture_urlopen(req, **kwargs: Any) -> MagicMock:
            captured_req["auth"] = req.get_header("Authorization")
            return mock_resp

        with patch("urllib.request.urlopen", side_effect=capture_urlopen):
            _check_http(
                "jira",
                {
                    "method": "GET",
                    "url_template": "{jira.url}/rest/api/3/myself",
                    "auth": "basic",
                    "auth_user_field": "jira.email",
                    "auth_token_field": "jira.api_token",
                    "expect_status": [200],
                },
                {"jira": {"url": "https://jira.example.com", "email": "user@test.com", "api_token": "tok"}},
            )
        assert captured_req.get("auth", "").startswith("Basic ")


class TestCheckOauthToken:
    def test_pass_with_access_token(self) -> None:
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.read.return_value = json.dumps({"access_token": "tok123"}).encode()

        with patch("urllib.request.urlopen", return_value=mock_resp):
            result = _check_oauth_token(
                "duo",
                {"url_field": "duo.token_url", "client_id_field": "duo.client_id", "client_secret_field": "duo.client_secret"},
                {"duo": {"token_url": "https://sso.example.com/token", "client_id": "cid", "client_secret": "csec"}},
            )
        assert result.status == HealthStatus.PASS

    def test_fail_no_access_token(self) -> None:
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.read.return_value = json.dumps({"error": "invalid_grant"}).encode()

        with patch("urllib.request.urlopen", return_value=mock_resp):
            result = _check_oauth_token(
                "duo",
                {"url_field": "duo.token_url", "client_id_field": "duo.client_id", "client_secret_field": "duo.client_secret"},
                {"duo": {"token_url": "https://sso.example.com/token", "client_id": "cid", "client_secret": "csec"}},
            )
        assert result.status == HealthStatus.FAIL

    def test_missing_credentials(self) -> None:
        result = _check_oauth_token("duo", {"url_field": "duo.token_url"}, {})
        assert result.status == HealthStatus.FAIL
        assert "Missing" in (result.error or "")


class TestCheckMongodb:
    def test_skip_when_not_installed(self) -> None:
        with patch.dict("sys.modules", {"pymongo": None}):
            result = _check_mongodb("mongodb", {"uri_field": "mongodb.uri"}, {"mongodb": {"uri": "mongodb://localhost"}})
        assert result.status == HealthStatus.SKIP

    def test_missing_uri(self) -> None:
        result = _check_mongodb("mongodb", {"uri_field": "mongodb.uri"}, {})
        assert result.status in (HealthStatus.FAIL, HealthStatus.SKIP)


class TestCheckNeo4j:
    def test_skip_when_not_installed(self) -> None:
        with patch.dict("sys.modules", {"neo4j": None}):
            result = _check_neo4j(
                "aid",
                {"uri_field": "aid.neo4j_uri", "username_field": "aid.username", "password_field": "aid.password"},
                {"aid": {"neo4j_uri": "neo4j://localhost", "username": "neo4j", "password": "pass"}},
            )
        assert result.status == HealthStatus.SKIP


class TestRunHealthCheck:
    def test_unknown_strategy_skips(self) -> None:
        result = run_health_check("svc", {"strategy": "unknown"}, {})
        assert result.status == HealthStatus.SKIP
        assert "Unknown" in (result.error or "")

    def test_dispatches_to_http(self) -> None:
        mock_resp = MagicMock()
        mock_resp.status = 200

        with patch("urllib.request.urlopen", return_value=mock_resp):
            result = run_health_check(
                "svc",
                {"strategy": "http", "method": "GET", "url_template": "https://example.com", "expect_status": [200]},
                {},
            )
        assert result.status == HealthStatus.PASS
