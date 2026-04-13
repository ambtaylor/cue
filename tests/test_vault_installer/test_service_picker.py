"""Tests for service picker — dependency resolution, selection expansion."""

from __future__ import annotations

from pathlib import Path

import pytest

from vault_installer.service_picker import (
    group_by_category,
    load_service_registry,
    order_by_dependency,
    resolve_dependencies,
)


@pytest.fixture()
def services(project_dir: Path) -> dict:
    return load_service_registry(project_dir / ".cue" / "vault" / "services.yaml")


class TestResolveDependencies:
    def test_no_deps(self, services: dict) -> None:
        result = resolve_dependencies(["prompt-store"], services)
        assert result == ["prompt-store"]

    def test_crm_pulls_in_duo(self, services: dict) -> None:
        result = resolve_dependencies(["crm"], services)
        assert "duo" in result
        assert result.index("duo") < result.index("crm")

    def test_already_selected_dep_not_duplicated(self, services: dict) -> None:
        result = resolve_dependencies(["duo", "crm"], services)
        assert result.count("duo") == 1

    def test_cycle_detection(self) -> None:
        cyclic = {
            "a": {"depends_on": ["b"]},
            "b": {"depends_on": ["a"]},
        }
        with pytest.raises(ValueError, match="cycle"):
            resolve_dependencies(["a"], cyclic)


class TestOrderByDependency:
    def test_deps_first(self, services: dict) -> None:
        result = order_by_dependency(["crm", "prompt-store"], services)
        assert result.index("duo") < result.index("crm")


class TestGroupByCategory:
    def test_groups_services(self, services: dict) -> None:
        items = group_by_category(services)
        categories = [item["category"] for item in items]
        assert "auth" in categories
        assert "data" in categories
        assert "ai" in categories


class TestLoadServiceRegistry:
    def test_loads_master(self, project_dir: Path) -> None:
        services = load_service_registry(project_dir / ".cue" / "vault" / "services.yaml")
        assert "duo" in services
        assert "crm" in services
        assert "prompt-store" in services

    def test_merges_local(self, project_dir: Path) -> None:
        local = project_dir / ".cue" / "vault" / "services-local.yaml"
        local.write_text("services:\n  custom:\n    name: Custom\n    category: data\n")
        services = load_service_registry(
            project_dir / ".cue" / "vault" / "services.yaml",
            local,
        )
        assert "custom" in services
        assert "duo" in services
