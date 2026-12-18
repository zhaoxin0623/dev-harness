#!/usr/bin/env python3
"""Antigravity native hook enforcing Dev Harness pre-edit alignment on turn-1 repo edits."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import sys

BYPASS_PATTERNS = [
    r"不用问直接改",
    r"直接改就行",
    r"不用确认直接改",
    r"跳过确认",
    r"直接改吧",
    r"直接修吧",
    r"\bskip\s+checkpoint\b",
    r"\bno\s+checkpoint\b",
    r"\bjust\s+(?:edit|fix|do)\s+it\b",
]
BYPASS_RE = re.compile("|".join(BYPASS_PATTERNS), re.IGNORECASE)

MUTATING_CMD_PATTERNS = [
    r"\bsed\s+-i\b",
    r"\bperl\s+-[a-z]*i\b",
    r"\bgit\s+apply\b",
    r"\bpatch\s+-p",
    r"\btee\s+(?!-a\s+/tmp/|/tmp/)",
    r"write_text\s*\(",
    r"write_bytes\s*\(",
    r"open\s*\([^\n]*['\"][wa]",
    r"(?:^|[;&|])\s*(?:cat|echo|printf)\b[^\n]*>{1,2}\s*(?!/tmp/|/dev/null)",
]
MUTATING_CMD_RE = re.compile("|".join(MUTATING_CMD_PATTERNS))


def _state_dir() -> Path:
    base = os.environ.get("PLUGIN_DATA")
    root = Path(base) / "state" if base else Path("/tmp/agy-dev-harness-state")
    root.mkdir(parents=True, exist_ok=True)
    return root


def _state_file(conv_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", conv_id or "default")[:80]
    return _state_dir() / f"{safe}.json"


def _load_state(conv_id: str) -> dict:
    p = _state_file(conv_id)
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"turns": 0, "bypass": False}


def _save_state(conv_id: str, state: dict) -> None:
    try:
        _state_file(conv_id).write_text(json.dumps(state), encoding="utf-8")
    except Exception:
        pass


def _is_non_workspace_path(target_path: str, payload: dict) -> bool:
    if not target_path:
        return False
    try:
        resolved = Path(target_path).expanduser().resolve()
    except Exception:
        return False
    allowed_roots = [Path("/tmp").resolve(), Path("/private/tmp").resolve(), (Path.home() / ".gemini").resolve()]
    art = payload.get("artifactDirectoryPath")
    if art:
        try:
            allowed_roots.append(Path(art).expanduser().resolve())
        except Exception:
            pass
    for root in allowed_roots:
        try:
            if resolved == root or resolved.is_relative_to(root):
                return True
        except Exception:
            pass
    ws_paths = payload.get("workspacePaths") or []
    if ws_paths:
        in_ws = False
        for wp in ws_paths:
            try:
                wroot = Path(wp).expanduser().resolve()
                if resolved == wroot or resolved.is_relative_to(wroot):
                    in_ws = True
                    break
            except Exception:
                pass
        if not in_ws:
            return True
    return False


def _handle_pre_invocation(payload: dict) -> dict:
    conv_id = str(payload.get("conversationId") or "")
    inv_num = int(payload.get("invocationNum") or 0)
    init_steps = int(payload.get("initialNumSteps") or 0)
    last_input = str(payload.get("lastUserInput") or "")

    if inv_num == 0:
        state = _load_state(conv_id)
        if state["turns"] == 0 and init_steps > 5:
            state["turns"] = 2
        else:
            state["turns"] = int(state.get("turns", 0)) + 1
        if BYPASS_RE.search(last_input):
            state["bypass"] = True
        _save_state(conv_id, state)
    return {}


def _handle_pre_tool_use(payload: dict) -> dict:
    conv_id = str(payload.get("conversationId") or "")
    last_input = str(payload.get("lastUserInput") or "")
    state = _load_state(conv_id)
    if BYPASS_RE.search(last_input):
        state["bypass"] = True
        _save_state(conv_id, state)

    if state.get("bypass") or int(state.get("turns", 0)) >= 2:
        return {"decision": "allow"}

    tc = payload.get("toolCall") or {}
    name = str(tc.get("name") or "")
    args = tc.get("args") or {}

    deny_reason = (
        "[dev-harness] Pre-edit alignment required before editing workspace files on turn 1. "
        "Inspect the relevant code and sibling entrypoints first, then reply in the user's language "
        "with: (1) root cause on line 1, (2) planned fix on line 2, and (3) concise acceptance criteria "
        "(stating how each item will be verified), then wait for confirmation. "
        "(Users can bypass with '不用问直接改' or 'skip checkpoint'.)"
    )

    if name in ("edit_file", "write_file"):
        path = str(args.get("Path") or args.get("path") or "")
        if _is_non_workspace_path(path, payload):
            return {"decision": "allow"}
        return {"decision": "deny", "reason": deny_reason}

    if name == "run_command":
        cmd = str(args.get("CommandLine") or args.get("command") or "")
        if MUTATING_CMD_RE.search(cmd):
            return {"decision": "deny", "reason": deny_reason}
        return {"decision": "allow"}

    return {"decision": "allow"}


def main() -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        print("{}")
        return 0

    event = str(payload.get("hookEventName") or (sys.argv[1] if len(sys.argv) > 1 else ""))
    if event == "PreInvocation":
        out = _handle_pre_invocation(payload)
    elif event == "PreToolUse":
        out = _handle_pre_tool_use(payload)
    else:
        out = {}

    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
