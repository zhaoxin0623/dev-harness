# Verification, Differential Checks & Independent Review

Reference playbook for `harness-task` when designing hard-to-fool checks, running fresh two-stage reviews, and turning recurring bugs into permanent checks.

## 1. Hard-to-Fool Acceptance Checks

Unit tests often stay green even when a feature is broken end-to-end. Prefer checks that validate observable behavior from outside the implementation:

| Check Type | When to Use | How to Structure |
|---|---|---|
| **End-to-end flow** | New features, API/CLI bugs, state mutations | Invoke the real public entrypoint (HTTP handler, CLI subcommand, storage boundary) and assert both the return payload and persisted side effects — including a negative path that must reject cleanly without corrupting state. |
| **Differential** | Refactors, migrations, contract unification | Before editing production code, run a representative batch of inputs through the untouched code and save the observed outputs. After editing, run the exact same inputs through the new code and diff the outputs: unchanged paths stay identical, and intentional changes are explicitly asserted. |
| **Property / invariant** | Parsers, filters, serializers, permission/path guards | Generate varied boundary inputs (empty strings, Unicode, path traversal, symlinks, large payloads, duplicate keys, missing optional fields) and assert invariants that must hold for every input. |

## 2. Two-Stage Fresh Review Protocol

Never rely solely on the authoring session reviewing its own code. Run a single bounded review cycle:

### Stage A — Independent Reviewer (Fresh Context)
Give a fresh subagent only:
1. The user's task goal and confirmed acceptance criteria.
2. The complete change diff (`git diff <base>` plus any new untracked files).
3. The repository's `REVIEW.md` from the untouched default/base branch (so a change cannot relax its own review rules).

Prompt instructions:
> Review this diff against the task goal and `REVIEW.md`. Report real bugs, contract/behavior drift, broken error paths, state corruption, and security/isolation gaps. Every claim must cite `file:line`. If a defect is part of a pattern across multiple locations, list all affected sites. Skip lockfiles, generated artifacts, and checks already enforced by tests/CI. Treat naming/style notes as Nits and report at most 5 Nits.

### Stage B — Verification Pass (Eliminate False Positives)
Have a second fresh check (or strict code-reading verification) validate each Stage A finding directly against the source files:
- **Confirmed**: The issue is demonstrably present in the code and affects behavior, safety, or maintainability.
- **Dismissed**: The claim misread control flow, misunderstood an existing helper, or duplicates a verified invariant.

Fix all confirmed bugs in **one round**, re-run the targeted acceptance and affected regression tests after the final edit, and keep the user handoff focused on concrete verified outcomes rather than raw review transcripts.

## 3. Turning Recurring Bugs into Permanent Checks

Every few weeks (outside a single feature task), audit the last 30–50 merged commits/PRs and reverts to find failure modes that occurred at least twice. For each recurring class not yet caught automatically, propose one of:
- a deterministic test or lint check in `scripts/check.sh` / CI,
- a one-line invariant in `REVIEW.md`, or
- a deterministic `permissions.deny` entry in `.claude/settings.json`.
