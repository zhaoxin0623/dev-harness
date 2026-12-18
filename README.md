# dev-harness

A lightweight Claude Code plugin that moves quality and safety from step-by-step babysitting into a verifiable engineering harness, grounded in the four pillars of modern autonomous development: **Steering, Approving, Checking, and Orchestrating**.

## Included Skills

- **`harness-setup`** — One-time repository bootstrap and 10-point audit. Safely inspects existing settings without reading secret files, trims bloated instructions, sets up deterministic fast checks (`scripts/check.sh`), a remote-gated `Stop` hook, a repo-specific `.claude/skills/verify/SKILL.md`, a concise `REVIEW.md`, code-owner protection, and repo-level `permissions.deny` rules, then proves the `exit 0` / `exit 2` loop works in a fresh temporary clone.
- **`harness-task`** — Everyday autonomous development loop with **two fixed human checkpoints plus one fail-fast escalation exit**:
  1. **Checkpoint 1 (Before editing production code)**: Inspect code and callers, surface concrete "looks fine, still wrong" failure modes, propose outside-in acceptance checks (and baseline differential snapshots when modifying legacy behavior), and pause for the user to confirm.
  2. **Autonomous Loop**: Write failing acceptance tests first, lock them against weakening, implement the real fix, run deterministic checks and real end-to-end verification (including a negative/rejection path), and run one round of fresh independent two-stage diff review. Escalate immediately if blocked, after 3 failed attempts, if an acceptance check itself is contradictory, or before irreversible external actions.
  3. **Checkpoint 2 (Handoff)**: Present concise verification evidence, review findings, residual risk, and revert steps — leaving push/merge to the user.

## Design Principles

- **Explain why, never shout**: Avoid all-caps commands that over-trigger modern models; enforce unbreakable boundaries with deny rules, hooks, and CI.
- **Deterministic Checkpoint 1 gate (`hooks/harness_gate.py`)**: A lightweight plugin hook (`UserPromptSubmit` + `PostToolUse` + `PreToolUse` on `Edit|Write`) pauses premature turn-1 repository edits until `dev-harness` is loaded and the user confirms Checkpoint 1 (or explicitly opts out), without blocking read-only exploration, temp files, or autonomous Phase 2 implementation.
- **No hook bypass of local sandboxes**: `on-stop.sh` is gated on `CLAUDE_CODE_REMOTE=true` so tests never execute outside the local OS sandbox.
- **Small and inspectable**: Every check runs deterministically from a fresh clone, and every skill stays lean with bundled scripts for repeatable verification.
