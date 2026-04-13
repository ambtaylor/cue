"""MCP tool: dac_read_state — Parse a Structurizr DSL workspace file.

Reads a workspace.dsl file and returns structured architecture state:
containers, components, relationships, views, groups, and tags.

Delegates parsing to the Structurizr CLI JSON export when available,
falling back to regex if the CLI is absent.

See: docs/_ai_system/standards/dac-architecture.md
See: docs/plans/active/dac-library-remediation.md §5 (Milestone 2)
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

import _structurizr_cli as cli  # noqa: E402 — tools/ dir is on sys.path via server.py

logger = logging.getLogger(__name__)

_AUDIENCE_TAGS = {"Public", "Internal", "IP"}


def _split_tags(tag_string: str) -> list[str]:
    """Split a comma-separated tag string into individual tags."""
    return [t.strip() for t in tag_string.split(",") if t.strip()]


def _extract_audience(tags: list[str]) -> list[str]:
    """Return audience-classification tags from a tag list."""
    return [t for t in tags if t in _AUDIENCE_TAGS]


def _name_to_variable(name: str) -> str:
    """Convert an element name to a camelCase variable identifier.

    'ExampleApp Backend' -> 'exampleAppBackend', 'Author Agent' -> 'authorAgent'
    """
    words = re.split(r"[\s_-]+", name)
    if not words:
        return name.lower()
    return words[0].lower() + "".join(w.capitalize() for w in words[1:])


# ---------------------------------------------------------------------------
# CLI JSON export path (primary when CLI is available)
# ---------------------------------------------------------------------------

def _collect_relationships(
    element: dict[str, Any],
    id_to_var: dict[str, str],
) -> list[dict[str, Any]]:
    """Recursively collect relationships from an element and its children."""
    rels: list[dict[str, Any]] = []
    for r in element.get("relationships", []):
        src_id = r.get("sourceId", "")
        dst_id = r.get("destinationId", "")
        rels.append({
            "source": id_to_var.get(src_id, src_id),
            "destination": id_to_var.get(dst_id, dst_id),
            "description": r.get("description", ""),
            "technology": r.get("technology", ""),
        })
    for child_key in ("containers", "components"):
        for child in element.get(child_key, []):
            rels.extend(_collect_relationships(child, id_to_var))
    return rels


def _build_id_map(workspace: dict[str, Any]) -> dict[str, str]:
    """Build a mapping from Structurizr numeric ID to camelCase variable name."""
    id_map: dict[str, str] = {}
    model = workspace.get("model", {})

    for person in model.get("people", []):
        eid = str(person.get("id", ""))
        id_map[eid] = _name_to_variable(person.get("name", eid))

    for system in model.get("softwareSystems", []):
        eid = str(system.get("id", ""))
        id_map[eid] = _name_to_variable(system.get("name", eid))
        for container in system.get("containers", []):
            cid = str(container.get("id", ""))
            id_map[cid] = _name_to_variable(container.get("name", cid))
            for component in container.get("components", []):
                comp_id = str(component.get("id", ""))
                id_map[comp_id] = _name_to_variable(component.get("name", comp_id))

    return id_map


def _parse_json_workspace(workspace: dict[str, Any]) -> dict[str, Any]:
    """Transform a Structurizr JSON workspace into the canonical state dict."""
    workspace_info = {
        "name": workspace.get("name", "Unknown"),
        "description": workspace.get("description", ""),
    }

    id_to_var = _build_id_map(workspace)
    model = workspace.get("model", {})

    systems: list[dict[str, Any]] = []
    containers: list[dict[str, Any]] = []
    components: list[dict[str, Any]] = []
    people: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = []
    groups: list[str] = []
    all_tags: set[str] = set()

    for person in model.get("people", []):
        tags = _split_tags(person.get("tags", ""))
        custom_tags = [t for t in tags if t not in ("Element", "Person")]
        people.append({
            "variable": id_to_var.get(str(person.get("id", "")), ""),
            "name": person.get("name", ""),
            "description": person.get("description", ""),
            "tags": custom_tags,
            "audience": _extract_audience(custom_tags),
        })
        all_tags.update(custom_tags)

    for system in model.get("softwareSystems", []):
        sys_var = id_to_var.get(str(system.get("id", "")), "")
        systems.append({
            "variable": sys_var,
            "name": system.get("name", ""),
            "description": system.get("description", ""),
        })

        grp = system.get("group", "")
        if grp and grp not in groups:
            groups.append(grp)

        for container in system.get("containers", []):
            tags = _split_tags(container.get("tags", ""))
            custom_tags = [t for t in tags if t not in ("Element", "Container")]
            cont_var = id_to_var.get(str(container.get("id", "")), "")

            cont_group = container.get("group", "") or grp
            if cont_group and cont_group not in groups:
                groups.append(cont_group)

            containers.append({
                "variable": cont_var,
                "name": container.get("name", ""),
                "description": container.get("description", ""),
                "technology": container.get("technology", ""),
                "tags": custom_tags,
                "audience": _extract_audience(custom_tags),
                "group": cont_group or None,
            })
            all_tags.update(custom_tags)

            for component in container.get("components", []):
                comp_tags = _split_tags(component.get("tags", ""))
                comp_custom = [t for t in comp_tags if t not in ("Element", "Component")]
                components.append({
                    "variable": id_to_var.get(str(component.get("id", "")), ""),
                    "name": component.get("name", ""),
                    "description": component.get("description", ""),
                    "technology": component.get("technology", ""),
                    "tags": comp_custom,
                    "audience": _extract_audience(comp_custom),
                    "parent_container": cont_var,
                })
                all_tags.update(comp_custom)

    for person in model.get("people", []):
        relationships.extend(_collect_relationships(person, id_to_var))
    for system in model.get("softwareSystems", []):
        relationships.extend(_collect_relationships(system, id_to_var))

    views_section = workspace.get("views", {})
    view_keys: list[str] = []
    for view_type in ("systemContextViews", "containerViews", "componentViews",
                       "filteredViews", "dynamicViews", "deploymentViews"):
        for v in views_section.get(view_type, []):
            key = v.get("key", "")
            if key:
                view_keys.append(key)

    styled_tags: list[str] = []
    config = views_section.get("configuration", {})
    styles = config.get("styles", {})
    for elem_style in styles.get("elements", []):
        tag = elem_style.get("tag", "")
        if tag:
            styled_tags.append(tag)

    return {
        "workspace": workspace_info,
        "systems": systems,
        "people": people,
        "containers": containers,
        "components": components,
        "relationships": relationships,
        "groups": groups,
        "views": view_keys,
        "tags_used": sorted(all_tags),
        "tags_styled": sorted(styled_tags),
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
_SYSTEM_RE = re.compile(
    r'(\w+)\s*=\s*softwareSystem\s+"([^"]+)"\s+"([^"]+)"'
)
_PERSON_RE = re.compile(
    r'(\w+)\s*=\s*person\s+"([^"]+)"\s+"([^"]+)"\s*"?([^"]*)"?'
)
_RELATIONSHIP_RE = re.compile(
    r'(\w+)\s*->\s*(\w+)\s+"([^"]+)"\s+"([^"]+)"'
)
_GROUP_RE = re.compile(r'group\s+"([^"]+)"')
_WORKSPACE_RE = re.compile(
    r'workspace\s+"([^"]+)"\s+"([^"]+)"'
)
_VIEW_KEY_RE = re.compile(
    r'(?:container|component|systemContext)\s+\w+\s+"(\w+)"'
)
_STYLE_TAG_RE = re.compile(r'element\s+"(\w+)"')


def _parse_dsl(content: str) -> dict[str, Any]:
    """Extract architectural elements from DSL text (regex fallback)."""
    workspace_match = _WORKSPACE_RE.search(content)
    workspace_info = {
        "name": workspace_match.group(1) if workspace_match else "Unknown",
        "description": workspace_match.group(2) if workspace_match else "",
    }

    current_group: str | None = None
    current_container: str | None = None
    containers: list[dict[str, Any]] = []
    components: list[dict[str, Any]] = []
    systems: list[dict[str, Any]] = []
    people: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = []
    views: list[str] = []
    styled_tags: list[str] = []
    groups: list[str] = []

    brace_depth = 0
    group_depth: int | None = None
    container_depth: int | None = None

    for line in content.splitlines():
        stripped = line.strip()

        open_count = stripped.count("{")
        close_count = stripped.count("}")
        brace_depth += open_count - close_count

        grp = _GROUP_RE.search(stripped)
        if grp:
            current_group = grp.group(1)
            groups.append(current_group)
            group_depth = brace_depth

        if group_depth is not None and brace_depth < group_depth:
            current_group = None
            group_depth = None

        if container_depth is not None and brace_depth < container_depth:
            current_container = None
            container_depth = None

        cm = _CONTAINER_RE.search(stripped)
        if cm:
            tags = _split_tags(cm.group(5))
            containers.append({
                "variable": cm.group(1),
                "name": cm.group(2),
                "description": cm.group(3),
                "technology": cm.group(4),
                "tags": tags,
                "audience": _extract_audience(tags),
                "group": current_group,
            })
            if "{" in stripped:
                current_container = cm.group(1)
                container_depth = brace_depth

        comp = _COMPONENT_RE.search(stripped)
        if comp:
            tags = _split_tags(comp.group(5))
            components.append({
                "variable": comp.group(1),
                "name": comp.group(2),
                "description": comp.group(3),
                "technology": comp.group(4),
                "tags": tags,
                "audience": _extract_audience(tags),
                "parent_container": current_container,
            })

        sm = _SYSTEM_RE.search(stripped)
        if sm:
            systems.append({
                "variable": sm.group(1),
                "name": sm.group(2),
                "description": sm.group(3),
            })

        pm = _PERSON_RE.search(stripped)
        if pm:
            raw_tag = pm.group(4).strip()
            tags = _split_tags(raw_tag) if raw_tag else []
            people.append({
                "variable": pm.group(1),
                "name": pm.group(2),
                "description": pm.group(3),
                "tags": tags,
                "audience": _extract_audience(tags),
            })

        rm = _RELATIONSHIP_RE.search(stripped)
        if rm:
            relationships.append({
                "source": rm.group(1),
                "destination": rm.group(2),
                "description": rm.group(3),
                "technology": rm.group(4),
            })

        vm = _VIEW_KEY_RE.search(stripped)
        if vm:
            views.append(vm.group(1))

        stm = _STYLE_TAG_RE.search(stripped)
        if stm:
            styled_tags.append(stm.group(1))

    all_tags: set[str] = set()
    for c in containers:
        all_tags.update(c.get("tags", []))
    for comp in components:
        all_tags.update(comp.get("tags", []))
    for p in people:
        all_tags.update(p.get("tags", []))

    return {
        "workspace": workspace_info,
        "systems": systems,
        "people": people,
        "containers": containers,
        "components": components,
        "relationships": relationships,
        "groups": groups,
        "views": views,
        "tags_used": sorted(all_tags),
        "tags_styled": sorted(styled_tags),
    }


# ---------------------------------------------------------------------------
# MCP tool registration
# ---------------------------------------------------------------------------

def register(mcp: FastMCP) -> None:
    """Register dac_read_state tool on the MCP server."""

    @mcp.tool()
    def dac_read_state(
        file_path: str,
    ) -> dict[str, Any]:
        """Parse a Structurizr DSL workspace file and return architecture state.

        Extracts containers, components, relationships, groups, views,
        people, software systems, and tag definitions from a workspace.dsl
        file.  Components are linked to their parent container.

        Uses the Structurizr CLI JSON export when available for full-fidelity
        parsing (handles !include, !const, escaped quotes, multi-line
        descriptions).  Falls back to regex parsing if CLI is absent.

        Args:
            file_path: Absolute path to the workspace.dsl file.

        Returns:
            A dict with status, structured architecture data, and
            parse_source ('structurizr-cli' or 'regex-fallback').
        """
        path = Path(file_path)
        if not path.exists():
            logger.error("DSL file not found: %s", file_path)
            return {"status": "error", "error": f"File not found: {file_path}"}

        warnings: list[str] = []
        parse_source = "regex-fallback"

        try:
            cli_bin = cli.find_cli()
            if cli_bin:
                workspace_json = cli.cli_export_json(file_path)
                if "error" not in workspace_json:
                    data = _parse_json_workspace(workspace_json)
                    parse_source = "structurizr-cli"
                else:
                    warnings.append(
                        f"CLI export failed, using regex fallback: {workspace_json['error']}"
                    )
                    content = path.read_text(encoding="utf-8")
                    data = _parse_dsl(content)
            else:
                warnings.append(
                    "Structurizr CLI not found — using regex fallback for DSL "
                    "parsing. Install via: npm install -g @structurizr/cli"
                )
                content = path.read_text(encoding="utf-8")
                data = _parse_dsl(content)

            logger.info(
                "Parsed DSL (%s): %d containers, %d components, %d relationships, %d views",
                parse_source,
                len(data["containers"]),
                len(data["components"]),
                len(data["relationships"]),
                len(data["views"]),
            )

            result: dict[str, Any] = {"status": "ok", "data": data, "parse_source": parse_source}
            if warnings:
                result["warnings"] = warnings
            return result

        except Exception as exc:
            logger.error("Failed to parse DSL: %s", exc, exc_info=True)
            return {"status": "error", "error": str(exc)}
