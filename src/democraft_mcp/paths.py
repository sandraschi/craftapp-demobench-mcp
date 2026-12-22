"""Where the sibling repos live. No machine-specific defaults.

``DEMOCRAFT_REPOS`` names the folder that holds the craft repos (and ``_upstream``).
Without it, the folder that contains this checkout is used.
"""

from __future__ import annotations

import os
from pathlib import Path

FLEET_ROOT = Path(os.getenv("DEMOCRAFT_REPOS") or Path(__file__).resolve().parents[3])

# Things an engine or its scripting host leaves behind that nobody wants to see as output.
_JUNK_DIRS = {"__pycache__", ".git", "node_modules"}
_JUNK_SUFFIXES = {".pyc", ".pyo", ".tmp", ".lock"}


def is_artifact(path: Path) -> bool:
    """True for a real output file of a run, False for folders and by-products such as .pyc."""
    return (
        path.is_file()
        and path.suffix.lower() not in _JUNK_SUFFIXES
        and not _JUNK_DIRS.intersection(path.parts)
    )
