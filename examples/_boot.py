"""Put the lab on sys.path so an example runs before an editable install."""

from __future__ import annotations

import sys
from pathlib import Path


def install() -> Path:
    root = Path(__file__).resolve().parents[1]
    src = str(root / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    return root
