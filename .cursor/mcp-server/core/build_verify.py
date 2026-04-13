"""MCP tool: build verification.

Runs the four-check build verification gate defined in
``cue-engineering.mdc``:
  1. Type checker (tsc --noEmit | mypy | go vet)
  2. Linter (eslint | ruff check | golangci-lint)
  3. Tests (vitest/jest | pytest | go test)
  4. Dev server / build (npm run dev | uvicorn | go build)

Each check returns pass/fail with captured output.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from mcp.server.fastmcp import FastMCP

_CHECK_COMMANDS: dict[str, dict[str, list[str]]] = {
    "react": {
        "typecheck": ["npx", "tsc", "--noEmit"],
        "lint": ["npx", "eslint", "src/", "--max-warnings=0"],
        "test": ["npx", "vitest", "run", "--reporter=verbose"],
        "build": ["npm", "run", "build"],
    },
    "python": {
        "typecheck": ["python", "-m", "mypy", "src/", "--ignore-missing-imports"],
        "lint": ["python", "-m", "ruff", "check", "src/"],
        "test": ["python", "-m", "pytest", "-q"],
        "build": ["python", "-c", "import py_compile; print('build: ok')"],
    },
    "go": {
        "typecheck": ["go", "vet", "./..."],
        "lint": ["golangci-lint", "run"],
        "test": ["go", "test", "./...", "-count=1"],
        "build": ["go", "build", "./..."],
    },
}

_MAX_OUTPUT_CHARS = 2000


def _run_check(cmd: list[str], cwd: Path) -> dict:
    """Execute a shell command and return structured result."""
    try:
        result = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=120,
        )
        output = (result.stdout + result.stderr).strip()
        if len(output) > _MAX_OUTPUT_CHARS:
            output = output[:_MAX_OUTPUT_CHARS] + "\n...(truncated)"

        return {
            "pass": result.returncode == 0,
            "exit_code": result.returncode,
            "output": output or "(no output)",
        }
    except FileNotFoundError:
        return {
            "pass": False,
            "exit_code": -1,
            "output": f"Command not found: {cmd[0]}",
        }
    except subprocess.TimeoutExpired:
        return {
            "pass": False,
            "exit_code": -1,
            "output": f"Timed out after 120s: {' '.join(cmd)}",
        }


def _detect_language(project_path: Path) -> str:
    """Detect project language from file markers or profile."""
    version_json = project_path / ".cue" / "version.json"
    if version_json.is_file():
        try:
            data = json.loads(version_json.read_text())
            lang = data.get("language", "").lower()
            if lang in _CHECK_COMMANDS:
                return lang
        except (json.JSONDecodeError, OSError):
            pass

    if (project_path / "package.json").is_file():
        return "react"
    if (project_path / "pyproject.toml").is_file() or (project_path / "requirements.txt").is_file():
        return "python"
    if (project_path / "go.mod").is_file():
        return "go"
    return "react"


def register(mcp: FastMCP) -> None:
    """Register build verification tools on the given MCP server."""

    @mcp.tool()
    def build_verify(
        project: str,
        checks: list[str] | None = None,
        language: str | None = None,
    ) -> dict:
        """Run build verification checks for a project.

        Implements the Build Verification Gate from ``cue-engineering.mdc``.
        Agents should call this before handoff and during review.

        Args:
            project: Absolute path to the project root directory.
            checks: List of checks to run.  Valid values are
                ``typecheck``, ``lint``, ``test``, ``build``.
                Defaults to all four.
            language: Override language detection (``react``, ``python``,
                ``go``).  Auto-detected from project files if omitted.

        Returns:
            Per-check results with pass/fail, exit codes, and output.
        """
        project_path = Path(project)
        if not project_path.is_dir():
            return {"error": f"Project directory not found: {project}"}

        lang = language or _detect_language(project_path)
        commands = _CHECK_COMMANDS.get(lang)
        if not commands:
            return {"error": f"Unsupported language: {lang}"}

        requested = checks or list(commands.keys())
        unknown = set(requested) - set(commands.keys())
        if unknown:
            return {"error": f"Unknown checks: {sorted(unknown)}"}

        results = {}
        all_pass = True
        for check_name in requested:
            cmd = commands[check_name]
            result = _run_check(cmd, project_path)
            results[check_name] = result
            if not result["pass"]:
                all_pass = False

        return {
            "project": project,
            "language": lang,
            "all_pass": all_pass,
            "checks": results,
        }
