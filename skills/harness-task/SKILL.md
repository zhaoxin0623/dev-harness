---
name: harness-task
description: >-
  Run a verification-first autonomous development workflow for non-trivial engineering
  tasks: bug fixes, feature implementation, refactoring, API/contract alignment, and
  multi-file repository changes (修 bug、排查修复、加功能、重构、接口契约对齐). Use this
  skill whenever the user asks to fix a bug, implement a feature, change behavior across
  endpoints or modules, refactor existing logic, or investigate and patch a codebase
  issue — even if they do not explicitly mention "harness" or "acceptance tests". It
  aligns clear acceptance criteria with the user before editing production code,
  implements and verifies with real execution, runs a bounded independent diff review,
  and delivers concise evidence-backed results.
license: Apache-2.0
metadata:
  author: AgentEval Contributors
  version: "1.2.5"
  category: dev-harness
  tags: "harness, verification, acceptance-tests, code-review, workflow"
---

# Verification-First Task Loop

Modern coding agents readily produce plausible code whose unit tests pass while real user flows, sibling endpoints, rejection paths, or legacy invariants quietly break. This workflow prevents "fake green" deliveries while keeping human communication crisp and respectful: **two lightweight touchpoints** (before editing and at delivery) plus **one fail-fast escalation exit** when genuinely blocked.

Keep all engineering rigor behind the scenes. Never recite internal workflow jargon to the user (do not mention "Checkpoint 1/2", "locked acceptance tests", "independent diff review", or "happy/reject path" labels in user-facing replies).

## Phase 1 — Pre-Edit Alignment

Before modifying any production code, investigate thoroughly and align with the user:

1. **Inspect the full blast radius**: Read the target files, their callers, shared clients/helpers, **all sibling entrypoints** (parallel routes, CLI vs API handlers, shared stores/schemas, adjacent endpoints such as `/test` or `/duplicate` next to `/save`), existing tests, and relevant git history. Grep across the module for related fields or artifacts so a fix never lands in only one entrypoint.
2. **Identify real risks and decisions**: Spot concrete "looks fine, still wrong" failure modes (partial updates, broken backward compatibility, missing sibling endpoints, unchecked error paths, secret leaks) and any domain/product choices that cannot be deduced from code.
3. **Send a concise, professional pre-edit brief**: Write in the **same language as the user** (never mix English labels into a Chinese reply or vice versa). Keep the tone engineering-grade yet immediately readable — no raw symbol walls (avoid listing six internal helper names unless the task itself is about specific API/CLI fields) and no bureaucratic form headings. Follow this exact structure:

   - **Line 1 (Root cause / current state)**: 1–2 crisp sentences explaining why the issue happens or what is missing.
   - **Line 2 (New paragraph — planned fix)**: 1–2 crisp sentences explaining how you will fix or build it. If there is an ambiguous product choice, state your recommended default inline (or present 2 numbered options `1 / 2` when genuinely multi-way).
   - **Acceptance criteria (`验收标准：` / `Acceptance criteria:`)**: 2–4 short bullets, each stating **what behavior is expected AND how it will be verified** (e.g., unit tests, real API/CLI call, live browser click + screenshot for UI changes).
   - **Closing line**: One natural sentence asking to proceed (noting how to override the default choice if any).

   Example shape (adapt wording naturally to the user's language and task):
   ```markdown
   [1–2 sentences: clear diagnosis of the root cause or current gap.]

   [1–2 sentences on a new line: planned change and recommended default for any open choice.]

   **Acceptance criteria:**
   - [Observable behavior 1] ([how it will be verified, e.g., live click + screenshot / real CLI run])
   - [Error or edge-case behavior] ([how it will be verified, e.g., unit test + real error-path call])
   - [Build / regression guarantee]

   Ready to proceed with this plan? (Let me know if you'd prefer [alternative].)
   ```

4. **Stop and wait for confirmation**: End your turn cleanly without editing repository files yet. Prefer plain text over closed multiple-choice widgets when free-text clarification may be useful. The only exception is when the user explicitly tells you not to ask before editing (e.g., "skip checkpoint", "不用问直接改").

## Phase 2 — Autonomous Implementation & Verification Loop

Once the user confirms, work autonomously without interrupting for routine decisions:

1. **Write failing acceptance checks first**: Add targeted tests covering the confirmed acceptance criteria (or capture a baseline differential snapshot for refactors) and confirm they fail before the fix. Treat those acceptance test paths as immutable — never weaken, skip, or delete them to make a run pass.
2. **Implement the root-cause fix completely**: Fix the underlying cause in the shared layer where appropriate and update every affected sibling entrypoint found in Phase 1. Keep changes scoped to the task without unnecessary abstractions.
3. **Run targeted, honest verification**:
   - Run the new acceptance tests plus **affected module regression suites** (and `scripts/check.sh` if fast and relevant). Do **not** burn time running unrelated full-repo test suites or looping endlessly on unrelated failures.
   - **Never mask failures**: Never append `|| true`, `; true`, or discard exit codes on verification commands. Every reported pass must come from a real exit-code-0 run executed **after your very final code edit**.
   - **Real end-to-end check**: Exercise the actual entrypoint (real HTTP request, CLI command, or live page) on both a passing input and a failing/invalid input. For **frontend or visible UI changes**, when a browser/screenshot tool is available, open the live page, verify the interaction directly, and capture a real screenshot to include in the final reply.
4. **Fail-fast escalation**: Stop immediately and ask the user — in 2–3 plain lines stating the blocker, what was ruled out, and 2 numbered options (with a recommendation) — if:
   - Checks still fail after 2–3 focused fix attempts on the same blocker.
   - An agreed acceptance criterion contradicts real code or environment facts.
   - A required service, credential, or tool is unavailable, or proceeding requires an irreversible external action (push, merge, publish, deploy, live traffic).

## Phase 3 — One Bounded Independent Review

Before handing off, run **one fast, bounded review pass** (see `references/verification-and-review.md`):

1. Inspect the full diff (`git diff` + new files) from a fresh perspective (using a single reviewer subagent if available, or a strict diff-first self-audit against `REVIEW.md` and every agreed acceptance criterion).
2. Check specifically for real bugs, missed sibling entrypoints, broken error paths, unverified edge cases, and subtle regressions. Skip formatting nits already handled by linters/formatters; never loop more than one fix round.
3. Fix confirmed real bugs, then re-run the targeted acceptance + affected regression tests so the final disk state is 100% verified.

## Phase 4 — Clean, Evidence-Backed Delivery

Present results cleanly in the **same language as the user** (typically 5–8 lines, scannable, professional, zero internal-process narration):

- **Opening summary (1–2 sentences)**: State clearly what was achieved (with clickable links to key changed files inline; note if changes are local and unpushed).
- **Verification (`验证结果：` / `Verification:`)**: 2–4 concise bullets explaining **how each check was actually performed and what was observed** (exact test suites & pass/fail counts, real API/CLI call results, build checks). **For frontend/UI changes verified in a browser, embed or attach the real verification screenshot right here.**
- **Optional 1-line note / next step**: Include only when genuinely helpful — e.g., anything that could not be verified, or an environment note such as needing a preview port/restart to try the change.
- **Risk & revert (conditional only)**: Omit rollback commands for ordinary uncommitted local edits. Include a 1-line risk & revert note **only** when opening a PR, releasing, or changing database schemas, auth/permissions, or production/staging configs.

Leave `git push`, PR/CR merging, publishing, and live/staging regression runs to the user unless explicitly authorized.
