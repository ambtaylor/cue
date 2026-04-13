"""Tests for renderer — ANSI helpers, color toggle, health result line."""

from __future__ import annotations

from vault_installer.renderer import (
    banner,
    bold,
    dim,
    green,
    health_result_line,
    red,
    set_color_enabled,
    status_icon,
    yellow,
)


class TestColorToggle:
    def test_plain_when_disabled(self) -> None:
        set_color_enabled(False)
        try:
            assert bold("hello") == "hello"
            assert green("ok") == "ok"
            assert dim("note") == "note"
        finally:
            set_color_enabled(False)

    def test_ansi_when_enabled(self) -> None:
        set_color_enabled(True)
        try:
            result = bold("hello")
            assert "\033[" in result
            assert "hello" in result
        finally:
            set_color_enabled(False)


class TestStatusIcon:
    def test_known_statuses(self) -> None:
        set_color_enabled(False)
        assert status_icon("pass") == "PASS"
        assert status_icon("fail") == "FAIL"
        assert status_icon("skip") == "SKIP"

    def test_unknown_passthrough(self) -> None:
        assert status_icon("unknown") == "unknown"


class TestHealthResultLine:
    def test_basic_pass(self) -> None:
        set_color_enabled(False)
        line = health_result_line("DUO OAuth", "pass", status_code=200, latency_ms=42)
        assert "DUO OAuth" in line
        assert "200" in line
        assert "42ms" in line

    def test_fail_with_error(self) -> None:
        set_color_enabled(False)
        line = health_result_line("MongoDB", "fail", error="Connection refused")
        assert "MongoDB" in line
        assert "FAIL" in line
        assert "Connection refused" in line


class TestBanner:
    def test_contains_title(self) -> None:
        set_color_enabled(False)
        result = banner("Vault Setup")
        assert "Vault Setup" in result
        assert "===" in result
