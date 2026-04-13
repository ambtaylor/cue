"""Root conftest — ensure lib/ and scripts/ are importable by tests."""

from __future__ import annotations

import sys
from pathlib import Path

_root = Path(__file__).resolve().parent
_lib = _root / "lib"
_scripts = _root / "scripts"

if str(_lib) not in sys.path:
    sys.path.insert(0, str(_lib))
if str(_scripts) not in sys.path:
    sys.path.insert(0, str(_scripts))
