#!/usr/bin/env python3
"""Safe read-only 10-point repository harness auditor.

Inspects repo configuration, ignored filenames, and JSON key/rule counts without ever
reading secret contents from .env*, credential files, or ~/.claude.json.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys


SECRET_NAME_PATTERNS = (
    re.compile(r"(^|/)\.env($|\.)"),
    re.compile(r"(^|/)[^/]*(secret|credential|token|key)[^/]*$", re.I),
    re.compile(r"\.(pem|p12|pfx|key)$", re.I),
)


def _run(cmd: list[str], cwd: Path) -> tuple[int, str]:
    try:
        proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=15)
        return proc.returncode, (proc.stdout or proc.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)


def _summarize_settings_json(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"path": str(path), "error": str(exc)}
    if not isinstance(data, dict):
        return {"path": str(path), "error": "not a JSON object"}
    perms = data.get("permissions") if isinstance(data.get("permissions"), dict) else {}
    hooks = data.get("hooks") if isinstance(data.get("hooks"), dict) else {}
    sandbox = data.get("sandbox") if isinstance(data.get("sandbox"), dict) else {}
    automode = data.get("autoMode") if isinstance(data.get("autoMode"), dict) else {}
    return {
        "path": str(path),
        "top_keys": sorted(data.keys()),
        "permissions_counts": {k: len(v) for k, v in perms.items() if isinstance(v, list)},
        "hook_events": {k: len(v) for k, v in hooks.items() if isinstance(v, list)},
        "sandbox_enabled": sandbox.get("enabled"),
        "sandbox_strict": sandbox.get("allowUnsandboxedCommands") is False,
        "has_auto_mode": bool(automode),
    }


def _audit_instruction_file(path: Path) -> dict | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    all_caps_hits = len(re.findall(r"\b(IMPORTANT|NEVER|ALWAYS|MUST|DO NOT|EXTREMELY[-_]IMPORTANT)\b", text))
    hard_cn_hits = len(re.findall(r"(严禁|绝对|绝不|必须)", text))
    return {
        "exists": True,
        "lines": len(lines),
        "bytes": len(text.encode("utf-8")),
        "all_caps_emphasis_count": all_caps_hits,
        "strict_cn_prohibition_count": hard_cn_hits,
    }


def main() -> int:
    repo = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not repo.is_dir():
        print(json.dumps({"error": f"Not a directory: {repo}"}))
        return 1

    _, claude_ver = _run(["claude", "--version"], repo)
    _, branch = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"], repo)
    _, remote = _run(["git", "remote", "get-url", "origin"], repo)
    _, dirty = _run(["git", "status", "--porcelain"], repo)
    _, ignored_raw = _run(["git", "ls-files", "--others", "--ignored", "--exclude-standard", "--directory"], repo)

    ignored_entries = [line.strip() for line in ignored_raw.splitlines() if line.strip()]
    suspected_secret_files = [
        item for item in ignored_entries if any(pat.search(item) for pat in SECRET_NAME_PATTERNS)
    ]

    ci_files = []
    for candidate in (
        ".github/workflows",
        ".gitlab-ci.yml",
        "build.sh",
        "Makefile",
        "scripts/check.sh",
    ):
        p = repo / candidate
        if p.exists():
            ci_files.append(candidate)

    owner_files = [
        c for c in (".github/CODEOWNERS", "CODEOWNERS", "elevate/cr.yml") if (repo / c).exists()
    ]

    report = {
        "repo": str(repo),
        "claude_version": claude_ver or "not found",
        "git": {
            "branch": branch,
            "remote": remote,
            "dirty_file_count": len([line for line in dirty.splitlines() if line.strip()]),
        },
        "instructions": {
            "CLAUDE.md": _audit_instruction_file(repo / "CLAUDE.md"),
            "AGENTS.md": _audit_instruction_file(repo / "AGENTS.md"),
        },
        "repo_settings": _summarize_settings_json(repo / ".claude/settings.json"),
        "repo_local_settings": _summarize_settings_json(repo / ".claude/settings.local.json"),
        "user_settings": _summarize_settings_json(Path.home() / ".claude/settings.json"),
        "checks_and_hooks": {
            "scripts_check_sh": (repo / "scripts/check.sh").is_file(),
            "stop_hook_script": (repo / ".claude/hooks/on-stop.sh").is_file(),
            "verify_skill": (repo / ".claude/skills/verify/SKILL.md").is_file(),
            "review_md": (repo / "REVIEW.md").is_file(),
        },
        "ci_and_owners": {
            "ci_entries": ci_files,
            "owner_files": owner_files,
        },
        "ignored_entries_count": len(ignored_entries),
        "suspected_secret_ignored_files": suspected_secret_files[:30],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
