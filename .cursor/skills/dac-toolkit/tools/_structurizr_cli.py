"""Shared Structurizr CLI helper for dac-toolkit and structurizr-toolkit.

Centralizes all Structurizr CLI invocation behind a thin abstraction so the
CLI-to-vNext migration is a single-file path change.

All public functions:
- Use subprocess.run() with shell=False, timeout=60, capture_output=True
- Return structured dicts (never raise on CLI failure)
- Log CLI stderr for diagnostics

See: docs/plans/active/dac-library-remediation.md §5A
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_CLI_NAMES = ("structurizr-cli", "structurizr")
_TIMEOUT = 60


def find_cli() -> str | None:
    """Locate the Structurizr CLI binary via shutil.which().

    Checks 'structurizr-cli' then 'structurizr'.
    Returns the absolute path to the binary, or None if not found.
    """
    for name in _CLI_NAMES:
        path = shutil.which(name)
        if path:
            return path
    return None


def cli_validate(dsl_path: str) -> dict[str, Any]:
    """Run ``structurizr-cli validate -workspace <path>``.

    Returns:
        {"success": bool, "errors": list[str], "raw_output": str}

    Raises FileNotFoundError if *dsl_path* does not exist.
    Returns {"success": False, ...} if the CLI binary is absent.
    """
    p = Path(dsl_path)
    if not p.exists():
        raise FileNotFoundError(f"DSL file not found: {dsl_path}")

    cli = find_cli()
    if cli is None:
        return {
            "success": False,
            "errors": ["Structurizr CLI not found — install via: npm install -g @structurizr/cli"],
            "raw_output": "",
        }

    try:
        result = subprocess.run(
            [cli, "validate", "-workspace", str(p)],
            capture_output=True,
            text=True,
            timeout=_TIMEOUT,
        )
        raw = (result.stdout + "\n" + result.stderr).strip()

        if result.returncode == 0:
            return {"success": True, "errors": [], "raw_output": raw}

        errors = [
            line.strip()
            for line in (result.stdout + result.stderr).splitlines()
            if line.strip() and "error" in line.lower()
        ]
        if not errors:
            errors = [f"CLI exited with code {result.returncode}"]

        return {"success": False, "errors": errors, "raw_output": raw}

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "errors": [f"CLI validate timed out after {_TIMEOUT}s"],
            "raw_output": "",
        }
    except Exception as exc:
        logger.error("cli_validate failed: %s", exc, exc_info=True)
        return {"success": False, "errors": [str(exc)], "raw_output": ""}


def cli_export_json(
    dsl_path: str, output_dir: str | None = None
) -> dict[str, Any]:
    """Run ``structurizr-cli export -workspace <path> -format json``.

    If *output_dir* is None, a temporary directory is created and cleaned up
    after reading the exported JSON.

    Returns the parsed JSON workspace dict on success.
    Returns ``{"error": "<message>"}`` if CLI is absent or export fails.
    """
    p = Path(dsl_path)
    if not p.exists():
        raise FileNotFoundError(f"DSL file not found: {dsl_path}")

    cli = find_cli()
    if cli is None:
        return {"error": "Structurizr CLI not found — install via: npm install -g @structurizr/cli"}

    use_temp = output_dir is None
    target_dir = output_dir or tempfile.mkdtemp(prefix="structurizr_export_")
    target = Path(target_dir)

    try:
        target.mkdir(parents=True, exist_ok=True)

        result = subprocess.run(
            [cli, "export", "-workspace", str(p), "-format", "json", "-output", str(target)],
            capture_output=True,
            text=True,
            timeout=_TIMEOUT,
        )

        if result.returncode != 0:
            raw = (result.stdout + "\n" + result.stderr).strip()
            return {"error": f"CLI export failed (code {result.returncode}): {raw[:500]}"}

        json_files = sorted(target.glob("*.json"))
        if not json_files:
            return {"error": "CLI export produced no JSON files"}

        workspace = json.loads(json_files[0].read_text(encoding="utf-8"))
        return workspace

    except subprocess.TimeoutExpired:
        return {"error": f"CLI export timed out after {_TIMEOUT}s"}
    except json.JSONDecodeError as exc:
        return {"error": f"Failed to parse exported JSON: {exc}"}
    except Exception as exc:
        logger.error("cli_export_json failed: %s", exc, exc_info=True)
        return {"error": str(exc)}
    finally:
        if use_temp:
            shutil.rmtree(target_dir, ignore_errors=True)


def cli_push(
    dsl_path: str, instance_url: str, api_key: str, workspace_id: int
) -> dict[str, Any]:
    """Run ``structurizr-cli push -workspace <path> -url <url> -id <id> -key <key>``.

    Returns:
        {"success": bool, "message": str}
    """
    p = Path(dsl_path)
    if not p.exists():
        raise FileNotFoundError(f"DSL file not found: {dsl_path}")

    cli = find_cli()
    if cli is None:
        return {
            "success": False,
            "message": "Structurizr CLI not found — install via: npm install -g @structurizr/cli",
        }

    try:
        result = subprocess.run(
            [
                cli, "push",
                "-workspace", str(p),
                "-url", instance_url,
                "-id", str(workspace_id),
                "-key", api_key,
            ],
            capture_output=True,
            text=True,
            timeout=_TIMEOUT,
        )
        raw = (result.stdout + "\n" + result.stderr).strip()

        if result.returncode == 0:
            return {"success": True, "message": f"Pushed to workspace {workspace_id}"}

        return {"success": False, "message": f"CLI push failed (code {result.returncode}): {raw[:500]}"}

    except subprocess.TimeoutExpired:
        return {"success": False, "message": f"CLI push timed out after {_TIMEOUT}s"}
    except Exception as exc:
        logger.error("cli_push failed: %s", exc, exc_info=True)
        return {"success": False, "message": str(exc)}


def post_mutation_validate(file_path: str) -> list[str]:
    """Run CLI validation after a DSL mutation and return any warnings.

    Returns an empty list when the CLI is absent (not a mutation problem)
    or when the DSL is structurally valid.  Returns error strings only
    when the CLI reports structural issues with the mutated DSL.
    """
    result = cli_validate(file_path)
    if result["success"]:
        return []
    if any("CLI not found" in e for e in result.get("errors", [])):
        return []
    return result.get("errors", [])
