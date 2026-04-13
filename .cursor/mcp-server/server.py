"""Cue MCP Tool Server — auto-discovers tools from skill folders and core.

Registers all Cue tools (core utilities and service toolkit tools) and
runs the MCP server over stdio transport.  Cursor connects via
``.cursor/mcp.json``.

Discovery order:
  1. ``.cursor/mcp-server/lib/`` added to sys.path (shared utilities like _vault)
  2. ``.cursor/mcp-server/core/*.py`` — core Cue tools (vault, health, build, npm)
  3. ``.cursor/skills/*/tools/*.py`` — service toolkit tools

Usage (standalone):
    python .cursor/mcp-server/server.py

Cursor config (in .cursor/mcp.json):
    {"mcpServers": {"cue-tools": {"command": "python",
     "args": [".cursor/mcp-server/server.py"]}}}
"""

from __future__ import annotations

import importlib.util
import logging
import sys
from pathlib import Path
from types import ModuleType

from mcp.server.fastmcp import FastMCP

logger = logging.getLogger(__name__)

mcp = FastMCP("cue-tools")

_SERVER_DIR = Path(__file__).resolve().parent
_HUB_ROOT = _SERVER_DIR.parent.parent
_SKILLS_DIR = _SERVER_DIR.parent / "skills"
_LIB_DIR = _SERVER_DIR / "lib"
_CORE_DIR = _SERVER_DIR / "core"

sys.path.insert(0, str(_LIB_DIR))


def _load_module(path: Path) -> ModuleType | None:
    """Load a Python module from an absolute file path."""
    name = path.stem
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        logger.warning("Cannot load module spec for %s", path)
        return None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    try:
        spec.loader.exec_module(mod)
    except Exception:
        logger.exception("Failed to load module %s", path)
        del sys.modules[name]
        return None
    return mod


def _register_dir(directory: Path) -> int:
    """Load all non-underscore .py modules in *directory* and call register(mcp)."""
    count = 0
    if not directory.is_dir():
        return count
    sys.path.insert(0, str(directory))
    for py in sorted(directory.glob("*.py")):
        if py.name.startswith("_"):
            continue
        mod = _load_module(py)
        if mod and hasattr(mod, "register"):
            mod.register(mcp)
            count += 1
            logger.debug("Registered tools from %s", py.name)
    return count


def _discover_and_register() -> None:
    """Auto-discover and register all core + toolkit tools."""
    total = 0

    total += _register_dir(_CORE_DIR)
    logger.info("Core tools: %d modules loaded from %s", total, _CORE_DIR)

    toolkit_count = 0
    if _SKILLS_DIR.is_dir():
        for skill_dir in sorted(_SKILLS_DIR.iterdir()):
            if skill_dir.name.startswith("_"):
                continue
            tools_dir = skill_dir / "tools"
            if not tools_dir.is_dir():
                continue
            n = _register_dir(tools_dir)
            if n:
                logger.info(
                    "Toolkit %s: %d tool module(s) loaded", skill_dir.name, n,
                )
                toolkit_count += n

    total += toolkit_count
    logger.info(
        "MCP server ready: %d tool modules registered (%d core, %d toolkit)",
        total, total - toolkit_count, toolkit_count,
    )


_discover_and_register()

if __name__ == "__main__":
    mcp.run()
