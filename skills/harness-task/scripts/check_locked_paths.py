#!/usr/bin/env python3
"""Verify that locked acceptance test files and repo gate files were not altered.

Usage:
  python3 check_locked_paths.py --base <git-ref> <path1> [path2 ...]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="Check whether locked paths changed since a git ref.")
    parser.add_argument("--base", required=True, help="Baseline git ref (commit SHA, branch, or HEAD)")
    parser.add_argument("--repo", default=".", help="Repository root path")
    parser.add_argument("paths", nargs="+", help="Locked relative paths to verify")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    cmd = ["git", "diff", "--name-status", args.base, "--", *args.paths]
    proc = subprocess.run(cmd, cwd=str(repo), capture_output=True, text=True)
    if proc.returncode != 0:
        print(json.dumps({"ok": False, "error": proc.stderr.strip() or proc.stdout.strip()}))
        return 2

    changed = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    result = {
        "ok": len(changed) == 0,
        "base": args.base,
        "checked_paths": args.paths,
        "changed": changed,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not changed else 1


if __name__ == "__main__":
    raise SystemExit(main())
