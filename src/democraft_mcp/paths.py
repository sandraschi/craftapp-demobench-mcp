"""Where the sibling repos live. No machine-specific defaults.

``DEMOCRAFT_REPOS`` names the folder that holds the craft repos (and ``_upstream``).
Without it, the folder that contains this checkout is used.
"""

from __future__ import annotations

import os
from pathlib import Path

FLEET_ROOT = Path(os.getenv("DEMOCRAFT_REPOS") or Path(__file__).resolve().parents[3])
