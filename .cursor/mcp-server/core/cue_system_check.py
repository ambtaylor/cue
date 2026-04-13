"""MCP tool: Cue system integrity check.

Validates the Cue hub-and-spoke system across 6 categories:
  1. Hub Structure — required directories and files exist
  2. Spoke Alignment — project-profiles, hub paths, vault structure
  3. MCP Connectivity — server.py parseable, tools discoverable, mcp.json valid
  4. Vault Resolution — services.yaml valid, credential tiers exist, resolver works
  5. Registry Consistency — agents and skills on disk match registries
  6. Cross-References — no stale paths in agents, standards, or rules

All checks are read-only. No files are modified.
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml
from mcp.server.fastmcp import FastMCP

from _vault import _find_hub_root

_HUB_ROOT = _find_hub_root(Path(__file__).resolve().parent)

_STATUS_PASS = "pass"
_STATUS_WARN = "warn"
_STATUS_FAIL = "fail"

_STALE_PATH_PATTERNS = [
    (re.compile(r"scripts/tools/"), "scripts/tools/ → .cursor/skills/*/tools/"),
    (re.compile(r"scripts/aid_guides/"), "scripts/aid_guides/ → aid-toolkit MCP tools"),
    (re.compile(r"registry/runbooks\.yaml"), "runbooks.yaml → skills.yaml"),
]

_HUB_REQUIRED_DIRS = [
    "docs/_ai_system/agents",
    "docs/_ai_system/standards",
    "docs/plans/active",
    ".cue",
    ".cue/registry",
    ".cursor/mcp-server",
    ".cursor/mcp-server/core",
    ".cursor/mcp-server/lib",
    ".cursor/rules",
]

_HUB_REQUIRED_FILES = [
    ".cursorrules",
    ".cursor/rules/cue-supervisor.mdc",
    ".cursor/rules/cue-engineering.mdc",
    "docs/_ai_system/rule_registry.md",
    "docs/_ai_system/standards/project-profile.md",
    ".cue/registry/skills.yaml",
    "registry/services.yaml",
    ".cursor/mcp-server/server.py",
    ".cursor/mcp-server/lib/_vault.py",
]

_SPOKE_REQUIRED = [
    ".cursor/rules/project-profile.mdc",
    "docs/_ai_system/standards/project-profile.md",
]


def _check(name: str, passed: bool, detail: str = "") -> dict[str, Any]:
    return {
        "name": name,
        "status": _STATUS_PASS if passed else _STATUS_FAIL,
        "detail": detail,
    }


def _warn(name: str, detail: str) -> dict[str, Any]:
    return {"name": name, "status": _STATUS_WARN, "detail": detail}


def _worst(checks: list[dict]) -> str:
    statuses = {c["status"] for c in checks}
    if _STATUS_FAIL in statuses:
        return _STATUS_FAIL
    if _STATUS_WARN in statuses:
        return _STATUS_WARN
    return _STATUS_PASS


def _discover_spokes() -> list[Path]:
    """Find spoke projects by scanning sibling directories for .cursor/rules/project-profile.mdc."""
    parent = _HUB_ROOT.parent
    spokes = []
    for d in sorted(parent.iterdir()):
        if not d.is_dir() or d == _HUB_ROOT:
            continue
        if (d / ".cursor" / "rules" / "project-profile.mdc").is_file():
            spokes.append(d)
    return spokes


def _check_hub_structure() -> dict:
    checks: list[dict] = []

    for rel in _HUB_REQUIRED_DIRS:
        p = _HUB_ROOT / rel
        checks.append(_check(f"dir:{rel}", p.is_dir(), "" if p.is_dir() else f"Missing directory: {rel}"))

    for rel in _HUB_REQUIRED_FILES:
        p = _HUB_ROOT / rel
        checks.append(_check(f"file:{rel}", p.is_file(), "" if p.is_file() else f"Missing file: {rel}"))

    return {"status": _worst(checks), "checks": checks}


def _check_spoke_alignment(target_project: str | None) -> dict:
    checks: list[dict] = []

    if target_project:
        spokes = [Path(target_project)]
    else:
        spokes = _discover_spokes()

    if not spokes:
        return {"status": _STATUS_WARN, "checks": [_warn("spoke-discovery", "No spoke projects found alongside hub")]}

    for spoke in spokes:
        name = spoke.name

        for req in _SPOKE_REQUIRED:
            p = spoke / req
            checks.append(_check(
                f"{name}:{req}",
                p.is_file(),
                "" if p.is_file() else f"{name} missing {req}",
            ))

        profile_mdc = spoke / ".cursor" / "rules" / "project-profile.mdc"
        if profile_mdc.is_file():
            content = profile_mdc.read_text(encoding="utf-8", errors="replace")
            if "../cue" in content or "cue" in content.lower():
                checks.append(_check(f"{name}:hub-ref", True))
            else:
                checks.append(_warn(f"{name}:hub-ref", f"{name} project-profile.mdc does not reference hub"))

        cursorrules = spoke / ".cursorrules"
        if cursorrules.is_file():
            checks.append(_check(f"{name}:.cursorrules", True))
        else:
            checks.append(_warn(f"{name}:.cursorrules", f"{name} has no .cursorrules — may not have Cue installed"))

        version_json = spoke / ".cue" / "version.json"
        if version_json.is_file():
            try:
                data = json.loads(version_json.read_text(encoding="utf-8"))
                source = data.get("source")
                if source:
                    resolved = (spoke / source).resolve()
                    checks.append(_check(
                        f"{name}:version-source",
                        resolved.is_dir(),
                        "" if resolved.is_dir() else f"source path does not resolve: {source}",
                    ))
                else:
                    checks.append(_warn(f"{name}:version-source", "version.json has no source field"))
            except (json.JSONDecodeError, OSError) as exc:
                checks.append(_check(f"{name}:version-json", False, f"Cannot parse version.json: {exc}"))
        else:
            checks.append(_warn(f"{name}:version-json", f"{name} has no .cue/version.json"))

    return {"status": _worst(checks), "checks": checks}


def _check_mcp_connectivity() -> dict:
    checks: list[dict] = []

    server_py = _HUB_ROOT / ".cursor" / "mcp-server" / "server.py"
    if server_py.is_file():
        try:
            ast.parse(server_py.read_text(encoding="utf-8"))
            checks.append(_check("server.py:syntax", True))
        except SyntaxError as exc:
            checks.append(_check("server.py:syntax", False, f"Syntax error: {exc}"))
    else:
        checks.append(_check("server.py:exists", False, "server.py not found"))

    core_dir = _HUB_ROOT / ".cursor" / "mcp-server" / "core"
    if core_dir.is_dir():
        core_tools = [f for f in core_dir.glob("*.py") if not f.name.startswith("_")]
        for tool_file in core_tools:
            try:
                tree = ast.parse(tool_file.read_text(encoding="utf-8"))
                has_register = any(
                    isinstance(node, ast.FunctionDef) and node.name == "register"
                    for node in ast.walk(tree)
                )
                checks.append(_check(
                    f"core/{tool_file.name}:register",
                    has_register,
                    "" if has_register else f"{tool_file.name} missing register() function",
                ))
            except SyntaxError as exc:
                checks.append(_check(f"core/{tool_file.name}:syntax", False, str(exc)))

    skills_dir = _HUB_ROOT / ".cursor" / "skills"
    if skills_dir.is_dir():
        for skill_dir in sorted(skills_dir.iterdir()):
            if skill_dir.name.startswith("_") or not skill_dir.is_dir():
                continue
            tools_dir = skill_dir / "tools"
            if not tools_dir.is_dir():
                continue
            for tool_file in tools_dir.glob("*.py"):
                if tool_file.name.startswith("_"):
                    continue
                try:
                    tree = ast.parse(tool_file.read_text(encoding="utf-8"))
                    has_register = any(
                        isinstance(node, ast.FunctionDef) and node.name == "register"
                        for node in ast.walk(tree)
                    )
                    checks.append(_check(
                        f"skills/{skill_dir.name}/{tool_file.name}:register",
                        has_register,
                        "" if has_register else f"{tool_file.name} missing register()",
                    ))
                except SyntaxError as exc:
                    checks.append(_check(
                        f"skills/{skill_dir.name}/{tool_file.name}:syntax",
                        False, str(exc),
                    ))

    mcp_json = _HUB_ROOT / ".cursor" / "mcp.json"
    if mcp_json.is_file():
        try:
            data = json.loads(mcp_json.read_text(encoding="utf-8"))
            servers = data.get("mcpServers", {})
            has_cue_tools = any("server.py" in str(v.get("args", [])) for v in servers.values())
            checks.append(_check(
                "mcp.json:cue-tools",
                has_cue_tools,
                "" if has_cue_tools else "mcp.json does not reference cue server.py",
            ))
            for name, cfg in servers.items():
                if "server.py" not in str(cfg.get("args", [])):
                    continue
                args = cfg.get("args", [])
                cmd = cfg.get("command", "")
                has_abs_args = all(
                    str(a).startswith("/") for a in args if "server.py" in str(a)
                )
                checks.append(_check(
                    f"mcp.json:{name}:absolute-args",
                    has_abs_args,
                    "" if has_abs_args else (
                        "args contains relative path — Cursor ignores cwd; "
                        "use absolute paths to prevent connection failures"
                    ),
                ))
                has_abs_cmd = str(cmd).startswith("/")
                checks.append(_check(
                    f"mcp.json:{name}:absolute-command",
                    has_abs_cmd,
                    "" if has_abs_cmd else (
                        f"command '{cmd}' is not an absolute path — "
                        "may fail if not on Cursor's PATH"
                    ),
                ))
                has_cwd = "cwd" in cfg
                checks.append(_check(
                    f"mcp.json:{name}:no-unsupported-cwd",
                    not has_cwd,
                    "" if not has_cwd else (
                        "cwd field is not supported by Cursor MCP — "
                        "remove it and use absolute paths instead"
                    ),
                ))
        except (json.JSONDecodeError, OSError) as exc:
            checks.append(_check("mcp.json:parse", False, str(exc)))
    else:
        checks.append(_check("mcp.json:exists", False, ".cursor/mcp.json not found"))

    return {"status": _worst(checks), "checks": checks}


def _check_vault_resolution() -> dict:
    checks: list[dict] = []

    services_yaml = _HUB_ROOT / "registry" / "services.yaml"
    if services_yaml.is_file():
        try:
            data = yaml.safe_load(services_yaml.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "services" in data:
                svc_count = len(data["services"])
                checks.append(_check("services.yaml:valid", True, f"{svc_count} services defined"))
            else:
                checks.append(_check("services.yaml:schema", False, "Missing 'services' key"))
        except yaml.YAMLError as exc:
            checks.append(_check("services.yaml:parse", False, str(exc)))
    else:
        checks.append(_check("services.yaml:exists", False, "registry/services.yaml not found"))

    hub_vault = _HUB_ROOT / ".cue" / "vault"
    if hub_vault.is_dir():
        shared = hub_vault / "shared"
        if shared.is_dir():
            cred_files = list(shared.glob("*.yaml")) + list(shared.glob("*.yml"))
            checks.append(_check(
                "vault:shared-tier",
                len(cred_files) > 0,
                f"{len(cred_files)} credential file(s)" if cred_files else "No credential files in shared/",
            ))
        else:
            checks.append(_warn("vault:shared-tier", ".cue/vault/shared/ does not exist"))
    else:
        checks.append(_warn("vault:hub-dir", ".cue/vault/ does not exist"))

    try:
        lib_dir = _HUB_ROOT / "lib"
        if str(lib_dir) not in sys.path:
            sys.path.insert(0, str(lib_dir))
        import cue_vault  # noqa: F401
        checks.append(_check("vault:resolver-import", True))
    except ImportError as exc:
        checks.append(_check("vault:resolver-import", False, f"Cannot import cue_vault: {exc}"))

    return {"status": _worst(checks), "checks": checks}


def _check_registry_consistency() -> dict:
    checks: list[dict] = []

    registry_path = _HUB_ROOT / "docs" / "_ai_system" / "rule_registry.md"
    if registry_path.is_file():
        content = registry_path.read_text(encoding="utf-8", errors="replace")

        agent_pattern = re.compile(
            r"`(docs/_ai_system/agents/[a-zA-Z0-9_-]+\.md)`"
            r"|`(agent-[a-zA-Z0-9_-]+\.md)`"
        )
        agents_dir = _HUB_ROOT / "docs" / "_ai_system" / "agents"

        for match in agent_pattern.finditer(content):
            ref = match.group(1) or match.group(2)
            if ref.startswith("docs/"):
                agent_file = _HUB_ROOT / ref
            else:
                agent_file = agents_dir / ref

            checks.append(_check(
                f"registry-agent:{agent_file.name}",
                agent_file.is_file(),
                "" if agent_file.is_file() else f"Registered agent not found on disk: {ref}",
            ))
    else:
        checks.append(_check("rule_registry.md:exists", False, "rule_registry.md not found"))

    skills_yaml = _HUB_ROOT / ".cue" / "registry" / "skills.yaml"
    if skills_yaml.is_file():
        try:
            data = yaml.safe_load(skills_yaml.read_text(encoding="utf-8"))
            skills = data.get("skills", []) if isinstance(data, dict) else []
            for skill in skills:
                name = skill.get("name", "unknown")
                skill_path = skill.get("skill_path", "")

                if skill_path:
                    resolved = _HUB_ROOT.parent / skill_path if skill_path.startswith("cue/") else _HUB_ROOT / skill_path
                    checks.append(_check(
                        f"skill:{name}:SKILL.md",
                        resolved.is_file(),
                        "" if resolved.is_file() else f"SKILL.md not found: {skill_path}",
                    ))

                status = skill.get("status", "unknown")
                if status != "active":
                    checks.append(_warn(f"skill:{name}:status", f"Status is '{status}', expected 'active'"))

        except yaml.YAMLError as exc:
            checks.append(_check("skills.yaml:parse", False, str(exc)))
    else:
        checks.append(_warn("skills.yaml:exists", "skills.yaml not found"))

    rules_dir = _HUB_ROOT / ".cursor" / "rules"
    if rules_dir.is_dir():
        for mdc in rules_dir.glob("*.mdc"):
            content = mdc.read_text(encoding="utf-8", errors="replace")
            if "---" in content:
                checks.append(_check(f"rule:{mdc.name}:frontmatter", True))
            else:
                checks.append(_warn(f"rule:{mdc.name}:frontmatter", "Missing YAML frontmatter"))

    return {"status": _worst(checks), "checks": checks}


def _check_cross_references() -> dict:
    checks: list[dict] = []

    scan_dirs = [
        _HUB_ROOT / "docs" / "_ai_system" / "agents",
        _HUB_ROOT / "docs" / "_ai_system" / "standards",
        _HUB_ROOT / ".cursor" / "rules",
    ]

    for scan_dir in scan_dirs:
        if not scan_dir.is_dir():
            continue
        for f in scan_dir.iterdir():
            if not f.is_file() or f.suffix not in (".md", ".mdc"):
                continue

            content = f.read_text(encoding="utf-8", errors="replace")
            rel_name = f.name

            for pattern, suggestion in _STALE_PATH_PATTERNS:
                if pattern.search(content):
                    deprecated_keyword = "DEPRECATED" in content.upper()
                    if deprecated_keyword:
                        continue
                    checks.append(_warn(
                        f"stale-ref:{rel_name}",
                        f"Contains stale path pattern ({pattern.pattern}). {suggestion}",
                    ))

    standards_dir = _HUB_ROOT / "docs" / "_ai_system" / "standards"
    agents_dir = _HUB_ROOT / "docs" / "_ai_system" / "agents"

    std_ref_pattern = re.compile(r"`([a-z_-]+\.md)`")

    if agents_dir.is_dir():
        for agent_file in agents_dir.glob("*.md"):
            content = agent_file.read_text(encoding="utf-8", errors="replace")
            for match in std_ref_pattern.finditer(content):
                ref = match.group(1)
                if ref.startswith("agent-"):
                    target = agents_dir / ref
                elif ref.startswith("project-profile") or ref.endswith("-principles.md") or ref.endswith("-workflow.md") or ref.endswith("-behavior.md") or ref.endswith("-architecture.md") or ref.endswith("-standard.md") or ref.endswith("-protocol.md") or ref.endswith("-toolkit.md"):
                    target = standards_dir / ref
                else:
                    continue

                if not target.is_file():
                    checks.append(_warn(
                        f"xref:{agent_file.name}->{ref}",
                        f"{agent_file.name} references {ref} which does not exist",
                    ))

    if not checks:
        checks.append(_check("cross-refs:clean", True, "No stale references detected"))

    return {"status": _worst(checks), "checks": checks}


def _run_all_checks(
    scope: str,
    project: str | None,
    verbose: bool,
) -> dict:
    """Execute requested check categories and build the report."""

    categories_map = {
        "hub": ("Hub Structure", _check_hub_structure),
        "spokes": ("Spoke Alignment", lambda: _check_spoke_alignment(project)),
        "mcp": ("MCP Connectivity", _check_mcp_connectivity),
        "vault": ("Vault Resolution", _check_vault_resolution),
        "registry": ("Registry Consistency", _check_registry_consistency),
        "cross-refs": ("Cross-References", _check_cross_references),
    }

    if scope == "all":
        selected = list(categories_map.keys())
    elif scope in categories_map:
        selected = [scope]
    else:
        return {"error": f"Unknown scope: {scope}. Valid: all, {', '.join(categories_map.keys())}"}

    categories: dict[str, dict] = {}
    total_checks = 0
    total_pass = 0
    total_warn = 0
    total_fail = 0

    for key in selected:
        label, fn = categories_map[key]
        result = fn()
        cat_checks = result.get("checks", [])

        if not verbose:
            cat_checks = [c for c in cat_checks if c["status"] != _STATUS_PASS]

        for c in result.get("checks", []):
            total_checks += 1
            if c["status"] == _STATUS_PASS:
                total_pass += 1
            elif c["status"] == _STATUS_WARN:
                total_warn += 1
            else:
                total_fail += 1

        categories[key] = {
            "label": label,
            "status": result["status"],
            "checks": cat_checks,
        }

    overall = _STATUS_FAIL if total_fail > 0 else (_STATUS_WARN if total_warn > 0 else _STATUS_PASS)

    return {
        "status": overall,
        "summary": f"{total_checks} checks: {total_pass} passed, {total_warn} warnings, {total_fail} failures",
        "hub_root": str(_HUB_ROOT),
        "categories": categories,
    }


def register(mcp: FastMCP) -> None:
    """Register system check tools on the given MCP server."""

    @mcp.tool()
    def cue_system_check(
        scope: str = "all",
        project: str | None = None,
        verbose: bool = False,
    ) -> dict:
        """Run Cue system integrity checks.

        Validates the hub-and-spoke system across 6 categories. All
        checks are read-only — no files are modified.

        Args:
            scope: Check category to run. One of ``all``, ``hub``,
                ``spokes``, ``mcp``, ``vault``, ``registry``,
                ``cross-refs``.
            project: Specific spoke project path to check. If omitted,
                discovers all spokes in the parent directory.
            verbose: Include passing checks in output. Default is
                failures and warnings only.

        Returns:
            A dict with overall status, summary counts, and per-category
            check results.
        """
        return _run_all_checks(scope, project, verbose)
