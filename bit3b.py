from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from bit3b.cli import app  # noqa: E402


if __name__ == "__main__":
    app()
