#!/usr/bin/env python3
"""One-command team onboarding installer & verifier for the bundled AnchorLine runtime.

Zero external dependencies (Python 3.10+ stdlib only). Works on Windows, macOS, and Linux.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CLI_PATH = REPO_ROOT / "tools" / "anchorline" / "scripts" / "anchorline_cli.py"


def _run_cli(args: list[str]) -> int:
    cmd = [sys.executable, str(CLI_PATH), "--root", str(REPO_ROOT), *args]
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT))
    return proc.returncode


def main() -> int:
    if sys.version_info < (3, 10):
        sys.stderr.write("AnchorLine requires Python 3.10 or newer.\n")
        return 1
    if not CLI_PATH.is_file():
        sys.stderr.write(f"Bundled AnchorLine CLI not found at: {CLI_PATH}\n")
        return 1

    parser = argparse.ArgumentParser(
        description="Install bundled AnchorLine team governance plugin/skills and verify AIHR baseline."
    )
    parser.add_argument(
        "--target",
        choices=("default", "antigravity", "skills", "skip"),
        default="default",
        help="Host installation target: 'default' installs both Antigravity plugin and ~/.agents/skills (use 'skip' for CI check-only).",
    )
    parser.add_argument(
        "--zcode",
        action="store_true",
        help="Also install ZCode 4-event drift-prevention hooks (--scope user) and run zcode-doctor.",
    )
    parser.add_argument(
        "--open-hub",
        action="store_true",
        help="Launch the local Three-View Baseline Workbench at http://127.0.0.1:18920 and open browser.",
    )
    opts = parser.parse_args()

    print("=== [1/3] AnchorLine Team Governance Setup ===")
    if opts.target != "skip":
        rc = _run_cli(["install-plugin", "--target", opts.target])
        if rc != 0:
            return rc
    else:
        print(json.dumps({"target": "skip", "note": "Using repo-bundled runtime directly"}, indent=2))

    if opts.zcode:
        print("\n=== [1b] Mounting ZCode Lifecycle Hooks ===")
        rc = _run_cli(["install-zcode-hooks", "--scope", "user"])
        if rc != 0:
            return rc
        _run_cli(["zcode-doctor"])

    print("\n=== [2/3] Verifying AIHR Locked Baseline Integrity (check --strict) ===")
    rc = _run_cli(["check", "--strict"])
    if rc != 0:
        sys.stderr.write("\n[WARN] Baseline strict check returned non-zero status. Inspect output above.\n")
        return rc

    print("\n=== [3/3] Ready for Collaborative Development ===")
    print("  - Offline Workbench : .anchorline/WORKBENCH.html")
    print("  - Live Web Hub      : python tools/anchorline/scripts/anchorline_cli.py --root . hub --port 18920 --open")
    print("  - Desktop Corner HUD: python tools/anchorline/scripts/anchorline_cli.py --root . hud")
    print("  - Claim Module Focus: python tools/anchorline/scripts/anchorline_cli.py --root . focus --nodes PRD-000,FN-000,CD-000 --summary \"...\"")

    if opts.open_hub:
        return _run_cli(["hub", "--port", "18920", "--open"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
