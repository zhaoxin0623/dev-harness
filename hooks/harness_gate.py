#!/usr/bin/env python3
"""Deterministic Checkpoint 1 gate for the dev-harness plugin.

Enforces the core harness rule without verbose prompt yelling:
- Before editing repository files on turn 1 of a session (via Edit/Write/NotebookEdit
  or repo-mutating Bash commands), require loading a dev-harness skill and giving the
  user one chance to confirm acceptance criteria (via a follow-up user turn or
  AskUserQuestion).
- Never blocks read-only work, tests, temp files under /tmp or $TMPDIR (or Python
  tempfile scratch scripts), or any edits once the user has confirmed (turn >= 2,
  AskUserQuestion answered, or explicit skip phrase in the user prompt).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import sys

BYPASS_RE = re.compile(
    r"(skip\s+checkpoint|without\s+(asking|waiting|confirmation)|no\s+confirmation\s+needed|"
    r"do\s+not\s+ask\s+before\s+(coding|editing)|不用问直接改|无需确认直接改|跳过确认)",
    re.I,
)

# Detect shell commands that mutate repository files in place.
BASH_MUTATION_PATTERNS = (
    re.compile(r"\b(?:write_text|write_bytes)\s*\("),
    re.compile(r"\bopen\s*\([^)]*,\s*['\"][wa]"),
    re.compile(r"(?:^|[;&|]\s*)sed\s+(?:-[A-Za-z]*i|--in-place)\b"),
    re.compile(r"(?:^|[;&|]\s*)perl\s+-[A-Za-z]*p[A-Za-z]*i\b"),
    re.compile(r"(?:^|[;&|]\s*)(?:git\s+apply|patch)\b"),
    re.compile(r"(?:^|[;&|]\s*)tee\s+(?:-a\s+)?(?!/(?:private/)?tmp/)(?!/dev/null)\S+"),
)

# Shell redirection like `cat ... > path` or `echo ... >> path` outside /tmp and /dev/null.
SHELL_REDIRECT_RE = re.compile(r"(?:^|[^0-9&])>>?\s*(['\"]?)([^\s'\"|;&]+)\1")


def _state_path(session_id: str) -> Path:
    safe_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", session_id or "default")[:96]
    base = Path(os.environ.get("TMPDIR") or "/tmp") / "dev-harness-gate"
    base.mkdir(parents=True, exist_ok=True)
    return base / f"{safe_id}.json"


def _load_state(session_id: str) -> dict:
    p = _state_path(session_id)
    if p.is_file():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (OSError, json.JSONDecodeError):
            pass
    return {"turns": 0, "skill_loaded": False, "confirmed": False}


def _save_state(session_id: str, state: dict) -> None:
    try:
        _state_path(session_id).write_text(json.dumps(state), encoding="utf-8")
    except OSError:
        pass


def _is_temp_path(file_path: str) -> bool:
    if not file_path:
        return False
    if file_path.startswith(("/dev/null", "/tmp/", "/private/tmp/", "$TMPDIR/", "${TMPDIR}")):
        return True
    p = os.path.abspath(os.path.expanduser(file_path))
    tmp_roots = ["/tmp", "/private/tmp"]
    env_tmp = os.environ.get("TMPDIR")
    if env_tmp:
        tmp_roots.append(os.path.abspath(env_tmp))
    for root in tmp_roots:
        r = root.rstrip("/") + "/"
        if p.startswith(r):
            return True
    return False


def _bash_mutates_repo(command: str) -> bool:
    if not command:
        return False
    # Allow self-contained scratch scripts that only write inside tempfile / /tmp.
    uses_tempfile_only = bool(re.search(r"\btempfile\.(?:mkdtemp|TemporaryDirectory)\b", command))
    if not uses_tempfile_only:
        for pat in BASH_MUTATION_PATTERNS:
            if pat.search(command):
                return True
    # Check shell redirections outside heredoc bodies (first line / non-heredoc commands).
    first_line = command.splitlines()[0]
    for m in SHELL_REDIRECT_RE.finditer(first_line):
        target = m.group(2)
        if target in ("&1", "&2", "/dev/null") or target.startswith("&"):
            continue
        if not _is_temp_path(target):
            return True
    return False


def _block_turn1(state: dict) -> int:
    if not state.get("skill_loaded"):
        print(
            "dev-harness pre-edit gate: before editing repository files, invoke "
            "`dev-harness:harness-task` (or `dev-harness:harness-setup` for repo setup), "
            "inspect the codebase and sibling entrypoints, state the root cause and planned fix "
            "on separate lines with concise acceptance criteria (including how each will be verified), "
            "and wait for user confirmation before editing code.",
            file=sys.stderr,
        )
        return 2
    print(
        "dev-harness pre-edit gate: repository edits are paused until the user confirms your "
        "brief. Finish read-only inspection (including sibling entrypoints), present the root cause "
        "and planned fix on separate lines plus concise acceptance criteria (stating how each item "
        "will be verified) in plain text matching the user's language, and wait for their reply.",
        file=sys.stderr,
    )
    return 2


def main() -> int:
    event_arg = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    if not isinstance(payload, dict):
        return 0

    event = str(payload.get("hook_event_name") or event_arg)
    session_id = str(payload.get("session_id") or "default")
    state = _load_state(session_id)

    if event == "UserPromptSubmit":
        state["turns"] = int(state.get("turns") or 0) + 1
        prompt = str(payload.get("prompt") or "")
        if state["turns"] >= 2 or BYPASS_RE.search(prompt):
            state["confirmed"] = True
        _save_state(session_id, state)
        return 0

    if event == "PostToolUse":
        tool_name = str(payload.get("tool_name") or "")
        tool_input = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
        if tool_name == "Skill":
            skill_name = str(tool_input.get("skill") or "")
            if "harness-task" in skill_name or "harness-setup" in skill_name:
                state["skill_loaded"] = True
                _save_state(session_id, state)
        elif tool_name == "AskUserQuestion":
            state["confirmed"] = True
            _save_state(session_id, state)
        return 0

    if event == "PreToolUse":
        if state.get("confirmed"):
            return 0
        tool_name = str(payload.get("tool_name") or "")
        tool_input = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
        if tool_name in ("Edit", "Write", "NotebookEdit"):
            target_path = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
            if _is_temp_path(target_path):
                return 0
            return _block_turn1(state)
        if tool_name == "Bash":
            command = str(tool_input.get("command") or "")
            if _bash_mutates_repo(command):
                return _block_turn1(state)
            return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
