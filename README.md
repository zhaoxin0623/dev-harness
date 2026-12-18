# dev-harness

A lightweight, verification-first engineering harness plugin for **Claude Code** and **Antigravity (AGY)**.

Grounded in modern autonomous coding best practices (*Steering, Approving, Checking, and Orchestrating*), `dev-harness` keeps AI coding sessions aligned before editing, prevents "fake green" deliveries through real execution checks, and keeps human communication concise and readable.

## What's Inside

- **`harness-setup`** — One-time repository bootstrap and 10-point audit. Safely inspects existing settings without reading secret files, trims bloated instructions, sets up deterministic fast checks (`scripts/check.sh`), a remote-gated `Stop` hook, a repo-specific `.claude/skills/verify/SKILL.md`, a concise `REVIEW.md`, code-owner protection, and repo-level `permissions.deny` rules, then proves the `exit 0` / `exit 2` loop works in a fresh temporary clone.
- **`harness-task`** — Everyday autonomous development loop with **two lightweight human touchpoints plus one fail-fast escalation exit**:
  1. **Pre-edit alignment**: Inspect the full blast radius (including callers and sibling entrypoints), explain the root cause and planned fix on separate lines in clear engineering language, list concise acceptance criteria (including *how* each item will be verified), and pause for confirmation.
  2. **Autonomous implementation & honest verification**: Write failing acceptance checks first, implement the root-cause fix across all affected entrypoints, run targeted verification + real end-to-end checks (never masking failures with `|| true`; capture live screenshots for UI changes when browser tools are available), and run one bounded independent diff review. Escalate fast if blocked after 2–3 focused attempts.
  3. **Evidence-backed delivery**: Deliver a short summary of what changed, concrete verification results (explaining how each check was verified, with screenshots for UI changes when captured), and next steps — reserving risk/revert notes for PRs, releases, or high-risk changes.
- **Deterministic pre-edit hooks** — Lightweight turn-1 edit gates for both runtimes (`hooks/hooks.json` + `hooks/harness_gate.py` for Claude Code; root `hooks.json` + `hooks/agy_harness_gate.py` for Antigravity) that pause premature repo edits before user confirmation without blocking read-only inspection, temp files, or explicit bypass phrases (`skip checkpoint`, `不用问直接改`).

## Installation

### Claude Code

Add as a marketplace or load directly with `--plugin-dir`:

```bash
# Option 1: Install from GitHub marketplace
claude plugin marketplace add zhaoxin0623/dev-harness
claude plugin install dev-harness@dev-harness-marketplace

# Option 2: Load a local clone directly
git clone https://github.com/zhaoxin0623/dev-harness.git
claude --plugin-dir ./dev-harness
```

### Antigravity (AGY)

Clone directly into `~/.gemini/config/plugins/dev-harness`:

```bash
git clone https://github.com/zhaoxin0623/dev-harness.git ~/.gemini/config/plugins/dev-harness
```

Antigravity automatically discovers `plugin.json`, `skills/`, `rules/AGENTS.md`, and `hooks.json` on the next turn (and lets you toggle the plugin live under **Customizations / Plugins**).

## Design Principles

- **Explain why, never shout**: Avoid brittle all-caps prompts; enforce hard boundaries with hooks, deny rules, and deterministic checks.
- **Inner rigor, outer clarity**: Keep TDD, sibling-entrypoint audits, and diff review disciplined behind the scenes while speaking plainly and concisely to the user.
- **Targeted verification, zero fake green**: Run affected tests + real end-to-end verification after the final edit; never silence failures or weaken tests.
- **No hook bypass of local sandboxes**: `on-stop.sh` is gated on `CLAUDE_CODE_REMOTE=true` so tests never execute outside the local OS sandbox.

## License

Apache-2.0
