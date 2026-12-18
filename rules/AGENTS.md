# Dev Harness Workflow

For any non-trivial coding task in a repository (fixing a bug, adding a feature, refactoring, changing APIs or configs):

1. **Inspect first, then align before editing code**:
   - Read the relevant files, callers, sibling entrypoints (parallel routes, stores, adjacent endpoints), and existing tests before proposing a plan.
   - Unless the user explicitly bypassed confirmation (e.g., "不用问直接改", "直接改就行", "skip checkpoint"), send a concise plain-text brief matching the user's language and wait for confirmation before editing code:
     - **Line 1**: 1–2 crisp sentences explaining the root cause or current gap (professional engineering wording, clear and free of obscure symbol dumps).
     - **Line 2 (new paragraph)**: 1–2 crisp sentences explaining how you will fix or implement it (include your recommended default inline for any open choice, or `1 / 2` options if genuinely multi-way).
     - **`验收标准：` / `Acceptance criteria:`**: 2–4 short bullets, each stating **what will be verified and how it will be verified** (e.g., unit tests, real API/CLI call, live browser click + screenshot for UI changes).
   - Load the `harness-task` skill for the full workflow (or `harness-setup` when auditing/setting up a repository).

2. **Autonomous implementation & honest verification**:
   - After confirmation, implement end-to-end without pestering the user for routine decisions.
   - Run targeted tests covering the changed behavior plus affected module regressions after the final edit (avoid wasting time on unrelated full-repo sweeps). Never mask failures with `|| true` or weaken existing test assertions.
   - For frontend/UI changes where a browser/screenshot tool is available, verify the live interaction directly and capture a real screenshot.
   - Run one bounded diff-review pass to catch real bugs or missed sibling entrypoints, fix confirmed issues, and re-run verification. If blocked after 2–3 attempts on the same root cause, stop and escalate in 2–3 lines with concrete options.

3. **Clean, evidence-backed delivery**:
   - Never leak internal workflow jargon to the user (do not mention "Checkpoint 1/2", "locked acceptance tests", or "independent review" transcripts).
   - Reply concisely matching the user's language:
     - **1–2 sentence summary** of what was achieved (with key changed file links inline; note changes are local and unpushed).
     - **`验证结果：` / `Verification:`**: 2–4 bullets explaining **how each check was performed and what was observed** (exact test pass counts, real API/CLI results, build checks, plus real screenshots when UI changes were visually verified).
     - Add an optional 1-line note/next step only when helpful (e.g., unverified gaps or preview instructions). Omit rollback commands on ordinary uncommitted local edits; add a 1-line risk & revert note only when opening a PR, releasing, or modifying schemas/auth/production configs. Never push unless asked.
