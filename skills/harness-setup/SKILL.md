---
name: harness-setup
description: >-
  Set up or audit a repository for safe, verifiable long-running AI coding sessions
  (搭建仓库 harness、精简 CLAUDE.md、配置 deny 规则、Stop hook、REVIEW.md 或 verify 验收).
  Use whenever the user asks to configure a development harness, harden Claude Code
  settings, audit or trim CLAUDE.md, add deny rules or a remote-gated Stop hook,
  create scripts/check.sh, author a repo verify skill or REVIEW.md, or prepare a
  codebase so autonomous sessions can run safely and produce trustworthy PRs.
license: Apache-2.0
metadata:
  author: AgentEval Contributors
  version: "1.2.2"
  category: dev-harness
  tags: "harness, setup, verification, safety, ci"
---

# Repository Harness Setup

Move safety and quality out of step-by-step prompting and into deterministic repository setup: lean instructions, irreversible-action deny rules, fast repeatable checks, a remote-gated Stop hook, real verification steps, CI protection, and a concise reviewer guide.

A small setup the user fully understands beats a large configuration they cannot trust. Explain why each change matters and keep every edit inspectable.

## Ten-Point Target State

Translate these principles to the repository's actual stack and hosting platform (GitHub Actions + `CODEOWNERS`, internal CI + CR owner rules, etc.):

1. **Lean instructions (`CLAUDE.md` / `AGENTS.md`)**: Keep only facts not discoverable from the code (external constraints, hidden legacy dependencies, exact test commands) and state why each kept rule exists. Drop folder tours, generic effort reminders, all-caps emphasis, and stale bug workarounds. Move unbreakable rules to deny rules, hooks, or CI.
2. **Auto mode & personal hygiene**: Remind the user to prune stale `permissions.allow` rules in `.claude/settings.local.json` (specific allow rules like `Bash(git push *)` bypass the auto-mode classifier) and configure trusted hosts/repos in personal `~/.claude/settings.json` with `"$defaults"` preserved.
3. **Repo deny rules (`.claude/settings.json`)**: Block actions that cannot be undone once wrong — `Read` rules for ignored or committed secret files, `Bash` rules for destructive git/publish/deploy/production commands, and `Edit` rules protecting `.claude/hooks/**`, `.claude/settings*.json`, and `scripts/check.sh`. Remember that Bash rules match command text only, so they complement (not replace) auto mode and sandboxing.
4. **Local OS sandbox (user-owned config)**: Provide a snippet for personal `~/.claude/settings.json` (`sandbox.enabled: true`, `failIfUnavailable: true`, `allowUnsandboxedCommands: false`, `autoAllowBashIfSandboxed: false`, `credentials.envVars` deny entries for shell tokens, plus `Read(~/.ssh/**)` and `Read(~/.aws/**)`). Never put a test runner or broad command in `excludedCommands`.
5. **Isolated cloud or container environment**: Recommend minimal network allowlists, fast setup scripts (under five minutes), fake test values in environment variables, and real keys only as scoped network secrets injected outside the sandbox.
6. **Fast deterministic checks (`scripts/check.sh`) & repo `verify` skill**:
   - `scripts/check.sh` must run cleanly from a fresh clone with zero real secrets, finish within ~2 minutes, and exit non-zero on any failure. Leave slow full suites or release rehearsals for CI.
   - `.claude/skills/verify/SKILL.md` (the only repo skill needed for verification) documents exact commands to start the project with test data, exercise the changed path, try at least one failing path, and capture real output or screenshots.
7. **Remote-gated Stop hook (`.claude/hooks/on-stop.sh`)**: Copy `assets/on-stop.sh` and wire it into `.claude/settings.json` (see `assets/settings.json.template`). Keep the `[ "$CLAUDE_CODE_REMOTE" = "true" ] || exit 0` guard intact: hooks execute outside the local OS sandbox, so running test suites in a local Stop hook bypasses sandbox isolation.
8. **Mandatory CI & protected checks**: Ensure CI runs the exact same `scripts/check.sh` on every PR/CR plus slow checks omitted from the fast script. Protect the default branch (including admins where supported) and add a code-owner file (`CODEOWNERS` or internal CR owner config) covering every file that decides what passes plus high-risk paths.
9. **Fresh independent review (`REVIEW.md`)**: Add a short `REVIEW.md` (under 15 lines, based on `assets/REVIEW.md.template`) stating what counts as a severe failure in this repo, requiring `file:line` evidence, skipping items CI already checks, and capping style/naming Nits at 5 so review-fix loops terminate quickly.
10. **Multi-session / cloud thread awareness**: Note that some cloud thread runners skip repo `.claude/settings.json` deny rules and hooks, so CI and branch protection remain the non-negotiable final gate.

## Interactive 4-Phase Workflow

### Phase 1: Look First (Read-Only Audit)

Run the bundled read-only auditor from the repository root:

```bash
python3 <skill-dir>/scripts/audit_repo.py .
```

Keep secret files closed throughout the audit: never open `.env*`, `~/.claude.json`, credential files, or live deployment secret configs. `audit_repo.py` only lists git-ignored file names and counts top-level JSON keys/rules.

Present a compact 10-row table showing **Have / Missing / N/A** for each point, and call out the **three riskiest gaps** and why they matter in this specific repo.

### Phase 2: Clarify Unknowns Once

Before editing anything, ask only what cannot be determined from the repo, with your best guess attached:
- What commands or actions here are irreversible (publishing, deploying, touching live/staging traffic, deleting data)?
- Which files hold real secrets (including tracked internal configs, if any)?
- Which paths are highest risk and who should review changes to them?
- Can a merge or comment trigger a deploy?
- What is the first real task the user wants to run through this harness?

Propose a concise plan of what to implement now vs skip. Wait for the user's go-ahead.

### Phase 3: Implement on a New Branch (Riskiest First)

Check that the working tree is clean (or ask how to handle uncommitted changes), then create a dedicated branch.

Apply changes in order of risk reduction. For each change, state in two sentences what failure it prevents, show the diff, and commit once confirmed:
1. Fast `scripts/check.sh` (deterministic, fresh-clone safe, zero real secrets).
2. Repo-specific `.claude/skills/verify/SKILL.md` (verified by actually running it).
3. Concise `REVIEW.md` and code-owner / CI wiring proposal.
4. Lean `CLAUDE.md` trim (keep plain one-sentence explanations for rules moved to deny/hook/CI).
5. `.claude/hooks/on-stop.sh` (executable, copied from `assets/on-stop.sh`).
6. `.claude/settings.json` (`Stop` hook + `permissions.deny`) — **add deny rules last in a single edit**, because edit deny rules take effect immediately and can block your own subsequent edits.

### Phase 4: Prove It Works & Hand Off User-Only Steps

Prove the Stop hook loop in a fresh temporary clone (so ignored local files and secrets are absent):
1. Run `.claude/hooks/on-stop.sh` with `CLAUDE_CODE_REMOTE=true` and `CLAUDE_PROJECT_DIR=<temp-clone>` as-is → confirm exit code `0`.
2. Deliberately break one fast test in the temp clone and rerun → confirm exit code `2` and actionable stderr output.
3. Clean up `/tmp/check.tries`, `/tmp/check.log`, and the temp clone.

Leave pushing, branch protection settings, and personal `~/.claude/settings.json` edits to the user. Finish with a short checklist of the exact commands and snippets they need to apply themselves (e.g., pruning `.claude/settings.local.json`, configuring personal `autoMode` / `sandbox`, enabling branch rules, and noting anything that could not be verified locally).
