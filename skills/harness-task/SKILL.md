---
name: harness-task
description: >-
  Run a verification-first autonomous development workflow for non-trivial engineering
  tasks: bug fixes, feature implementation, refactoring, API/contract alignment, and
  multi-file repository changes (修 bug、排查修复、加功能、重构、接口契约对齐). Use this
  skill whenever the user asks to fix a bug, implement a feature, change behavior across
  endpoints or modules, refactor existing logic, or investigate and patch a codebase
  issue — even if they do not explicitly mention "harness" or "acceptance tests". It
  aligns risk-based acceptance criteria with the user before editing production code,
  locks those tests against weakening, runs real verification after the final edit,
  performs a fresh independent diff review, and hands back concise evidence.
license: Apache-2.0
metadata:
  author: AgentEval Contributors
  version: "1.2.2"
  category: dev-harness
  tags: "harness, verification, acceptance-tests, code-review, workflow"
---

# Verification-First Task Loop

Modern coding agents readily produce plausible code whose unit tests pass while real user flows, sibling endpoints, rejection paths, or legacy invariants quietly break. This workflow prevents "fake green" deliveries while minimizing human interruption to **two fixed checkpoints** (before implementation and at final handoff) plus **one fail-fast escalation exit** when blocked.

Do not micromanage the user during implementation, and do not force the user to inspect hundreds of lines of raw diff to find out whether the change actually works.

## Phase 1 — Checkpoint 1: Align Scope, Risks & Acceptance Criteria

Before modifying any production code, investigate first and align with the user:

1. **Inspect the real surface**: Read the target files, their callers, shared clients/helpers, sibling entrypoints (for example, parallel routes, CLI vs API handlers, or shared contract/client layers), existing tests, and relevant git history. When a bug originates in a shared client or core helper used by multiple modules, check whether fixing it at the shared layer fixes all callers consistently rather than patching only one caller.
2. **Surface concrete "looks fine, still wrong" risks and factual unknowns**: Identify 3–5 specific failure modes where a naive fix could look green yet break real behavior — such as mutating state on disk before returning an error, fixing only one caller of a shared client, breaking backward compatibility for existing callers, drifting field names across related endpoints, or mishandling empty/malformed/oversized inputs. Explicitly list any **external or domain facts that cannot be deduced from the code** (such as exact upstream/third-party error messages, boundary policies, or which sibling endpoints are in vs out of scope).
3. **Propose compact, outside-in acceptance checks**: Turn blank-page spec writing into a quick review for the user by presenting:
   - What is in scope, what is out of scope, and the specific factual unknowns you need the user to confirm (e.g., exact upstream error patterns, shared-layer vs single-caller placement, security/rejection boundaries).
   - A small set of concrete acceptance checks covering:
     - the primary real-world flow (end-to-end or integration level, not mocked internals),
     - at least one negative/rejection path (exact error handling and no partial dirty side effects), and
     - regression invariants that must stay unchanged (for refactors or migrations, propose capturing a baseline differential snapshot from current code before editing; see `references/verification-and-review.md`).
   - Which test paths and repo check gates will be treated as locked once confirmed.
4. **Stop and wait for a free-text confirmation**: Present the Risk & Acceptance Proposal plus any open factual questions in a **plain message and end your turn cleanly** without editing any repository files yet. Prefer ending your turn over a closed multiple-choice `AskUserQuestion` widget whenever external facts, exact error strings, or nuanced boundaries may need free-text clarification from the user — closed radio buttons prevent the user from supplying details you did not anticipate. A prompt like "investigate and fix this bug" describes the symptom, not the full acceptance criteria. Never assume a direct fix request implies skipping Checkpoint 1; the only exception is when the user explicitly writes that acceptance criteria are already fixed and instructs you not to ask before editing.

Note that the plugin's `PreToolUse` Checkpoint 1 gate deterministically pauses repository `Edit`/`Write` calls on turn 1 until the user replies, then opens fully for autonomous implementation in Phase 2.

## Phase 2 — Autonomous Implementation & Verification Loop

Once Checkpoint 1 is confirmed, work autonomously without interrupting the user for routine decisions:

1. **Write failing acceptance tests first**: Add the confirmed acceptance tests (or capture the baseline differential snapshot) and run them against the untouched codebase. Confirm they fail for the expected reason — if a new acceptance test passes before any fix, it cannot detect the bug. Record the exact acceptance test paths (and baseline git ref if in a git repo) as **locked**.
2. **Implement the root-cause fix**: Fix the underlying problem cleanly rather than hardcoding around test inputs. Keep changes scoped to the confirmed task and avoid introducing unnecessary abstraction or platform-specific forks where a shared layer belongs.
3. **Iterate against deterministic checks**: Run the locked acceptance tests, the repository's fast check script (`scripts/check.sh` if present), and all affected regression test suites. Read real stdout, stderr, and exit codes after every change — and re-run the full relevant acceptance + regression test suite **after your very final code edit** so your reported verification evidence matches the exact final state on disk.
4. **Protect locked checks**: Never weaken, skip, delete, or relax confirmed acceptance tests, `scripts/check.sh`, or `.claude/` rules to make a run go green. Before finishing, verify locked paths stayed intact (you can run `python3 <skill-dir>/scripts/check_locked_paths.py` when using a baseline git ref, or inspect `git diff`).
5. **Run real verification**:
   - If the repository has `.claude/skills/verify/SKILL.md`, follow it.
   - Otherwise, run the real entrypoint (CLI command, HTTP handler, or realistic workflow) on both a passing scenario and a failing/rejected scenario, and keep the exact observed output as evidence.
6. **Fail-fast escalation (circuit breaker)**: Stop immediately and report to the user — without working around the problem or loosening tests — if any of the following occur:
   - Checks still fail after 3 focused fix attempts on the same blocker.
   - A confirmed acceptance test turns out to contradict reality or repository requirements.
   - A required tool, service, credential, or network host is unavailable.
   - Proceeding requires an irreversible external action (pushing to a shared/default branch, merging, publishing packages, deploying, or hitting live/staging traffic).

## Phase 3 — Fresh Independent Review (One Round)

The agent that wrote a change shares the blind spots that created its bugs. Before handing off, run one fresh review pass following `references/verification-and-review.md`:

1. **Find issues with fresh context**: If subagents are available, spawn a fresh reviewer subagent given only the task description, the full diff (`git diff`), and the repository's `REVIEW.md` (read from the base branch / untouched copy if present). If subagents are unavailable, perform a clean diff-first audit strictly against `REVIEW.md` and the confirmed acceptance criteria. Every finding must cite `file:line`; skip formatting/lint already covered by automated checks; cap style/naming Nits at 5.
2. **Verify findings against real code**: Spawn a second check (or explicitly re-read each cited file and line) to confirm whether each reported issue is real rather than a false positive.
3. **Fix verified real issues in one round**: Patch the confirmed bugs, re-run the locked acceptance tests and affected suites to confirm everything stays green after the final edit, and record any dismissed or deferred findings with clear reasons. Do not loop endlessly on nits.

## Phase 4 — Checkpoint 2: Evidence-Backed Handoff

Present a short, factual handoff so the user can decide in minutes without reading every line of code:

1. **Changes & key decisions**: What changed and any non-obvious design tradeoffs.
2. **Verification evidence**: Exact commands executed after the final edit, observed exit codes and pass counts (including both happy path and negative/rejection path), and confirmation that locked acceptance tests were not modified or weakened.
3. **Independent review outcome**: Verified issues caught and fixed, plus any dismissed or deferred findings with reasons.
4. **Residual risk & revert plan**: Remaining edge risks or unverified environments (e.g., staging/CI-only checks) and how to revert cleanly.

Leave `git push`, PR/CR merging, publishing, and live/staging regression runs to the user unless explicitly authorized.
