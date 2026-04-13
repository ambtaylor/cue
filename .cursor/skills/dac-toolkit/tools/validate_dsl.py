"""MCP tool: dac_validate — Validate a Structurizr DSL workspace file.

Delegates structural validation (workspace/model/views presence, brace
balance) to the Structurizr CLI when available, falling back to regex if
the CLI is absent.  Style-guide compliance checks (tag styles, naming,
layout, audience tags, D4 view naming, legend presence, component nesting)
always run as regex — the CLI has no knowledge of Cue conventions.

See: docs/_ai_system/standards/dac-style-guide.md
See: docs/plans/active/dac-library-remediation.md §5 (Milestone 1)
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
_VIEW_PREFIX_RE = re.compile(r"^L[1-4]_")

_WORKSPACE_RE = re.compile(r'^\s*workspace\s+"[^"]+"\s+"[^"]+"')
_MODEL_RE = re.compile(r"^\s*model\s*\{")
_VIEWS_RE = re.compile(r"^\s*views\s*\{")
_AUTOLAYOUT_RE = re.compile(r"autoLayout\s+(\w+)")
_STYLE_TAG_RE = re.compile(r'element\s+"(\w+)"')
_ELEMENT_TAG_RE = re.compile(
    r'(?:container|component|person)\s+"[^"]+"\s+"[^"]+"\s+"[^"]+"\s+"([^"]+)"'
)
_THEME_RE = re.compile(r"theme\s+https?://")
_IDENTIFIER_RE = re.compile(
    r"(\w+)\s*=\s*(?:container|softwareSystem|person|component)\s"
)
_RELATIONSHIP_DESC_RE = re.compile(r'->\s*\w+\s+"([^"]+)"')
_TAB_RE = re.compile(r"^\t")
_VIEW_KEY_RE = re.compile(
    r'(?:container|systemContext)\s+\w+\s+"(\w+)"'
)
_COMPONENT_VIEW_RE = re.compile(r'component\s+\w+\s+"(\w+)"')
_LEGEND_RE = re.compile(r"#\s*LEGEND", re.IGNORECASE)


def _split_tags(tag_string: str) -> list[str]:
    return [t.strip() for t in tag_string.split(",") if t.strip()]


# ---------------------------------------------------------------------------
# Structural validation (fallback when CLI is absent)
# ---------------------------------------------------------------------------

def _validate_structural_regex(content: str) -> dict[str, Any]:
    """Regex-based structural checks: workspace/model/views presence + brace balance."""
    errors: list[str] = []
    lines = content.splitlines()

    has_workspace = False
    has_model = False
    has_views = False
    brace_depth = 0

    for line in lines:
        stripped = line.strip()
        if _WORKSPACE_RE.match(stripped):
            has_workspace = True
        if _MODEL_RE.match(stripped):
            has_model = True
        if _VIEWS_RE.match(stripped):
            has_views = True
        brace_depth += stripped.count("{") - stripped.count("}")

    if not has_workspace:
        errors.append("Missing 'workspace' declaration")
    if not has_model:
        errors.append("Missing 'model' section")
    if not has_views:
        errors.append("Missing 'views' section")
    if brace_depth != 0:
        errors.append(
            f"Unbalanced braces: depth is {brace_depth} at end of file (expected 0)"
        )

    return {"valid": len(errors) == 0, "errors": errors, "source": "regex-fallback"}


# ---------------------------------------------------------------------------
# Style-guide validation (always regex — CLI has no Cue style knowledge)
# ---------------------------------------------------------------------------

def _validate_style(content: str) -> dict[str, Any]:
    """Cue style-guide checks: naming, tags, audience, D4 prefix, legend, layout."""
    errors: list[str] = []
    warnings: list[str] = []
    lines = content.splitlines()

    has_theme = False
    brace_depth = 0
    used_tags: set[str] = set()
    styled_tags: set[str] = set()
    view_keys: list[str] = []
    component_view_keys: list[str] = []
    elements_missing_audience: list[tuple[int, str]] = []

    in_component_view = False
    component_view_start: int | None = None
    component_view_key: str | None = None
    component_view_has_legend = False

    for i, line in enumerate(lines, start=1):
        stripped = line.strip()

        if _TAB_RE.match(line):
            warnings.append(f"Line {i}: Tab character found; use 4-space indentation")

        if _THEME_RE.search(stripped):
            has_theme = True

        brace_depth += stripped.count("{") - stripped.count("}")

        et = _ELEMENT_TAG_RE.search(stripped)
        if et:
            tags = _split_tags(et.group(1))
            for tag in tags:
                used_tags.add(tag)
            audience = [t for t in tags if t in _AUDIENCE_TAGS]
            if not audience:
                elements_missing_audience.append((i, stripped[:60]))

        st = _STYLE_TAG_RE.search(stripped)
        if st:
            styled_tags.add(st.group(1))

        im = _IDENTIFIER_RE.search(stripped)
        if im:
            ident = im.group(1)
            if not ident[0].islower():
                warnings.append(
                    f"Line {i}: Identifier '{ident}' should use camelCase"
                )

        al = _AUTOLAYOUT_RE.search(stripped)
        if al and al.group(1) != "tb":
            warnings.append(
                f"Line {i}: autoLayout '{al.group(1)}' deviates from "
                f"standard 'tb' (top-to-bottom)"
            )

        rd = _RELATIONSHIP_DESC_RE.search(stripped)
        if rd:
            desc = rd.group(1)
            passive_indicators = ["is ", "are ", "was ", "were ", "been "]
            if any(desc.lower().startswith(p) for p in passive_indicators):
                warnings.append(
                    f"Line {i}: Relationship description appears passive voice: "
                    f"'{desc}'"
                )

        vk = _VIEW_KEY_RE.search(stripped)
        if vk:
            view_keys.append(vk.group(1))

        cv = _COMPONENT_VIEW_RE.search(stripped)
        if cv:
            key = cv.group(1)
            component_view_keys.append(key)
            in_component_view = True
            component_view_start = i
            component_view_key = key
            component_view_has_legend = False

        if in_component_view:
            if _LEGEND_RE.search(stripped):
                component_view_has_legend = True
            if "}" in stripped and brace_depth <= 2:
                if not component_view_has_legend:
                    errors.append(
                        f"L3 component view '{component_view_key}' "
                        f"(line {component_view_start}) missing mandatory LEGEND block"
                    )
                in_component_view = False

    if not has_theme:
        warnings.append("No default theme URL found in configuration")

    for line_no, context in elements_missing_audience:
        errors.append(
            f"Line {line_no}: Element missing audience tag "
            f"(Public/Internal/IP): {context}"
        )

    all_view_keys = view_keys + component_view_keys
    for key in all_view_keys:
        if not _VIEW_PREFIX_RE.match(key):
            errors.append(
                f"View key '{key}' missing D4 layer prefix (L1_/L2_/L3_/L4_)"
            )

    functional_tags = used_tags - _AUDIENCE_TAGS
    unstyled = functional_tags - styled_tags
    for tag in sorted(unstyled):
        warnings.append(f"Tag '{tag}' is used but has no matching style definition")

    unused_styles = styled_tags - used_tags
    for tag in sorted(unused_styles):
        warnings.append(f"Style defined for tag '{tag}' but tag is never used")

    return {"errors": errors, "warnings": warnings}


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

def _validate(content: str, file_path: str) -> dict[str, Any]:
    """Run structural + style validation, preferring CLI for structural checks."""
    errors: list[str] = []
    warnings: list[str] = []
    structural_source = "regex-fallback"

    cli_bin = cli.find_cli()
    if cli_bin:
        result = cli.cli_validate(file_path)
        structural_source = "structurizr-cli"
        if not result["success"]:
            errors.extend(result["errors"])
    else:
        warnings.append(
            "Structurizr CLI not found — using regex fallback for structural "
            "validation. Install via: npm install -g @structurizr/cli"
        )
        structural = _validate_structural_regex(content)
        errors.extend(structural["errors"])

    style = _validate_style(content)
    errors.extend(style["errors"])
    warnings.extend(style["warnings"])

    valid = len(errors) == 0
    return {
        "valid": valid,
        "errors": errors,
        "warnings": warnings,
        "structural_source": structural_source,
    }


def register(mcp: FastMCP) -> None:
    """Register dac_validate tool on the MCP server."""

    @mcp.tool()
    def dac_validate(
        file_path: str,
    ) -> dict[str, Any]:
        """Validate a Structurizr DSL workspace file for correctness and style.

        Structural checks (workspace/model/views, brace balance) are delegated
        to the Structurizr CLI when available, with regex fallback.  Style-guide
        checks (naming, tags, layout, audience, D4 prefix, legend) always run
        as regex.

        Args:
            file_path: Absolute path to the workspace.dsl file.

        Returns:
            A dict with status and validation report (valid, errors, warnings,
            structural_source).
        """
        path = Path(file_path)
        if not path.exists():
            logger.error("DSL file not found: %s", file_path)
            return {"status": "error", "error": f"File not found: {file_path}"}

        try:
            content = path.read_text(encoding="utf-8")
            report = _validate(content, file_path)

            logger.info(
                "Validated DSL: valid=%s, errors=%d, warnings=%d, structural=%s",
                report["valid"],
                len(report["errors"]),
                len(report["warnings"]),
                report["structural_source"],
            )
            return {"status": "ok", "data": report}

        except Exception as exc:
            logger.error("Failed to validate DSL: %s", exc, exc_info=True)
            return {"status": "error", "error": str(exc)}
