#!/usr/bin/env python3
"""Workspace skill launcher delegating directly to the repo-bundled tools/anchorline engine."""

from __future__ import annotations

import sys
from pathlib import Path

VENDOR_ROOT = Path(__file__).resolve().parents[5] / "tools" / "anchorline"
if str(VENDOR_ROOT) not in sys.path:
    sys.path.insert(0, str(VENDOR_ROOT))

from anchorline.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
