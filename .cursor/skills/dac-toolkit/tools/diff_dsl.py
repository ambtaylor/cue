"""MCP tool: dac_diff — Compare two DSL file versions.

Parses both files and reports structural additions, removals, and changes
at the element and relationship level.

Delegates parsing to the Structurizr CLI JSON export when available,
falling back to regex if the CLI is absent.  Both files are always parsed
via the same method to ensure consistent diffing.

See: docs/_ai_system/standards/dac-architecture.md
See: docs/plans/active/dac-library-remediation.md §5 (Milestone 2)
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

import _structurizr_cli as structurizr  # noqa: E402 — tools/ dir is on sys.path via server.py

logger = logging.getLogger(__name__)


def _name_to_variable(name: str) -> str:
    """Convert an element name to a camelCase variable identifier."""
    words = re.split(r"[\s_-]+", name)
    if not words:
        return name.lower()
    return words[0].lower() + "".join(w.capitalize() for w in words[1:])


# ---------------------------------------------------------------------------
# CLI JSON export path (primary when CLI is available)
# ---------------------------------------------------------------------------

def _parse_elements_via_cli(dsl_path: str) -> dict[str, Any] | None:
    """Parse a DSL file via CLI JSON export, returning element dicts.

    Returns None if CLI is absent or export fails, signalling the caller
    to fall back to regex.
    """
    workspace = structurizr.cli_export_json(dsl_path)
    if "error" in workspace:
        return None

    model = workspace.get("model", {})

    id_to_var: dict[str, str] = {}
    for system in model.get("softwareSystems", []):
        sid = str(system.get("id", ""))
        id_to_var[sid] = _name_to_variable(system.get("name", sid))
        for container in system.get("containers", []):
            cid = str(container.get("id", ""))
            id_to_var[cid] = _name_to_variable(container.get("name", cid))
            for component in container.get("components", []):
                comp_id = str(component.get("id", ""))
                id_to_var[comp_id] = _name_to_variable(component.get("name", comp_id))
    for person in model.get("people", []):
        pid = str(person.get("id", ""))
        id_to_var[pid] = _name_to_variable(person.get("name", pid))

    containers: dict[str, dict[str, str]] = {}
    components: dict[str, dict[str, str]] = {}
    relationships: dict[str, dict[str, str]] = {}

    for system in model.get("softwareSystems", []):
        for container in system.get("containers", []):
            var = id_to_var.get(str(container.get("id", "")), "")
            raw_tags = container.get("tags", "")
            custom_tags = ",".join(
                t for t in raw_tags.split(",") if t.strip() not in ("Element", "Container", "")
            )
            containers[var] = {
                "name": container.get("name", ""),
                "description": container.get("description", ""),
                "technology": container.get("technology", ""),
                "tags": custom_tags,
            }

            for component in container.get("components", []):
                comp_var = id_to_var.get(str(component.get("id", "")), "")
                comp_raw = component.get("tags", "")
                comp_tags = ",".join(
                    t for t in comp_raw.split(",") if t.strip() not in ("Element", "Component", "")
                )
                components[comp_var] = {
                    "name": component.get("name", ""),
                    "description": component.get("description", ""),
                    "technology": component.get("technology", ""),
                    "tags": comp_tags,
                }

    def _gather_rels(element: dict[str, Any]) -> None:
        for r in element.get("relationships", []):
            src = id_to_var.get(str(r.get("sourceId", "")), str(r.get("sourceId", "")))
            dst = id_to_var.get(str(r.get("destinationId", "")), str(r.get("destinationId", "")))
            key = f"{src}->{dst}"
            relationships[key] = {
                "description": r.get("description", ""),
                "technology": r.get("technology", ""),
            }
        for child_key in ("containers", "components"):
            for child in element.get(child_key, []):
                _gather_rels(child)

    for person in model.get("people", []):
        _gather_rels(person)
    for system in model.get("softwareSystems", []):
        _gather_rels(system)

    return {
        "containers": containers,
        "components": components,
        "relationships": relationships,
    }


# ---------------------------------------------------------------------------
# Regex fallback path (used when CLI is absent)
# ---------------------------------------------------------------------------

_CONTAINER_RE = re.compile(
    r'(\w+)\s*=\s*container\s+"([^"]+)"\s+"([^"]+)"\s+"([^"]+)"\s+"([^"]+)"'
)
_COMPONENT_RE = re.compile(
    r'(\w+)\s*=\s*component\s+"([^"]+)"\s+"([^"]+)"\s+"([^"]+)"\s+"([^"]+)"'
)
_REL_RE = re.compile(r'(\w+)\s*->\s*(\w+)\s+"([^"]+)"\s+"([^"]+)"')


def _parse_elements_regex(content: str) -> dict[str, Any]:
    """Lightweight regex parse returning containers, components, and relationships."""
    containers: dict[str, dict[str, str]] = {}
    components: dict[str, dict[str, str]] = {}
    relationships: dict[str, dict[str, str]] = {}

    for m in _CONTAINER_RE.finditer(content):
        containers[m.group(1)] = {
            "name": m.group(2),
            "description": m.group(3),
            "technology": m.group(4),
            "tags": m.group(5),
        }

    for m in _COMPONENT_RE.finditer(content):
        components[m.group(1)] = {
            "name": m.group(2),
            "description": m.group(3),
            "technology": m.group(4),
            "tags": m.group(5),
        }

    for m in _REL_RE.finditer(content):
        key = f"{m.group(1)}->{m.group(2)}"
        relationships[key] = {
            "description": m.group(3),
            "technology": m.group(4),
        }

    return {
        "containers": containers,
        "components": components,
        "relationships": relationships,
    }


# ---------------------------------------------------------------------------
# Diff logic (reusable — no parsing dependency)
# ---------------------------------------------------------------------------

def _diff_dicts(
    old: dict[str, dict[str, str]],
    new: dict[str, dict[str, str]],
    label: str,
) -> dict[str, Any]:
    """Compare two keyed dicts, returning added/removed/changed entries."""
    added = {k: v for k, v in new.items() if k not in old}
    removed = {k: v for k, v in old.items() if k not in new}
    changed: dict[str, dict[str, Any]] = {}
    for k in old:
        if k in new and old[k] != new[k]:
            changed[k] = {"old": old[k], "new": new[k]}
    return {
        "added": added,
        "removed": removed,
        "changed": changed,
    }


# ---------------------------------------------------------------------------
# MCP tool registration
# ---------------------------------------------------------------------------

def register(mcp: FastMCP) -> None:
    """Register dac_diff tool on the MCP server."""

    @mcp.tool()
    def dac_diff(
        file_path_a: str,
        file_path_b: str,
    ) -> dict[str, Any]:
        """Compare two DSL file versions and report structural differences.

        Identifies additions, removals, and modifications at the container,
        component, and relationship level.

        Uses the Structurizr CLI JSON export when available for full-fidelity
        parsing.  Falls back to regex if CLI is absent.  Both files are
        always parsed via the same method for consistent comparison.

        Args:
            file_path_a: Absolute path to the baseline (old) DSL file.
            file_path_b: Absolute path to the updated (new) DSL file.

        Returns:
            A dict with status, delta report, and parse_source.
        """
        path_a = Path(file_path_a)
        path_b = Path(file_path_b)

        if not path_a.exists():
            return {"status": "error", "error": f"File not found: {file_path_a}"}
        if not path_b.exists():
            return {"status": "error", "error": f"File not found: {file_path_b}"}

        warnings: list[str] = []
        parse_source = "regex-fallback"

        try:
            cli_bin = structurizr.find_cli()
            if cli_bin:
                old = _parse_elements_via_cli(file_path_a)
                new = _parse_elements_via_cli(file_path_b)
                if old is not None and new is not None:
                    parse_source = "structurizr-cli"
                else:
                    warnings.append(
                        "CLI export failed for one or both files, using regex fallback"
                    )
                    old = _parse_elements_regex(path_a.read_text(encoding="utf-8"))
                    new = _parse_elements_regex(path_b.read_text(encoding="utf-8"))
            else:
                warnings.append(
                    "Structurizr CLI not found — using regex fallback for DSL "
                    "parsing. Install via: npm install -g @structurizr/cli"
                )
                old = _parse_elements_regex(path_a.read_text(encoding="utf-8"))
                new = _parse_elements_regex(path_b.read_text(encoding="utf-8"))

            delta = {
                "containers": _diff_dicts(
                    old["containers"], new["containers"], "containers"
                ),
                "components": _diff_dicts(
                    old["components"], new["components"], "components"
                ),
                "relationships": _diff_dicts(
                    old["relationships"], new["relationships"], "relationships"
                ),
            }

            summary = {
                kind: {
                    "added": len(d["added"]),
                    "removed": len(d["removed"]),
                    "changed": len(d["changed"]),
                }
                for kind, d in delta.items()
            }

            result: dict[str, Any] = {
                "status": "ok",
                "data": {"summary": summary, "delta": delta},
                "parse_source": parse_source,
            }
            if warnings:
                result["warnings"] = warnings
            return result

        except Exception as exc:
            logger.error("DSL diff failed: %s", exc, exc_info=True)
            return {"status": "error", "error": str(exc)}
