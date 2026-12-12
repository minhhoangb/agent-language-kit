# English Tracker — coding-agent instructions

## Study entry point

The opened folder already selects English; do not ask for a language or scan siblings. For chat-first tutoring, follow `../AGENTS.md` once if not already loaded. Handle files/commands for the learner; read only this skill's context. The specifications below are for maintenance, not every lesson.

## Learner goals

At session entry, read `progress/goals.md` if present; reuse it while current. Capture learner-supplied goals using [the shared goal protocol](../docs/learning-goals.md) and [local template](reference/goals-template.md). Read topic details only when needed; never reload the full source by default. Desired levels are not assessed levels. Goals remain personal files under `progress/`; no CLI/config/assessment changes are implied.

## Scope and status

Applies to this English project and its subdirectories, not sibling Germany/Spanish projects. Open `D:/Language/English` as the Codex project/working directory so this guidance is discovered.

This offline Python CLI is implemented: M1–M6 are complete. Do not restart milestones, recreate learner data, or assume the project is empty. The recorded 2026-11-28 suite had 47 passing tests on Windows/Python 3.14. Python 3.10+ is the compatibility target; clean-machine installation and direct Excel UI checks remain unverified.

Read `CODEX_SPEC_english_tracker.md` for requirements and `README.md` for user workflows. Verification records are historical, not proof for new changes. Follow the user's latest explicit decisions when they update these documents. Resolve routine implementation details with the smallest data-safe solution and briefly explain material decisions. Ask only when missing information or an unresolved conflict prevents safe progress.

## Product and language

- During chat-first study, the agent tutors the learner and manages inbox/state in the background; manual copy/paste remains a fallback. Python stores, counts, schedules, and summarizes; it makes no AI/API calls and needs no network at runtime.
- Keep agent instructions, specification, tutoring prompts, rubrics, error-code descriptions, generated states, and `plan-*-ai.md` in concise English.
- README files use English (user decision, 2026-12-04).
- Communicate with the user in concise Vietnamese. CLI help/errors/status, human weekly plans, monthly reports, and level-history reports stay Vietnamese. English tutoring prompts must request Vietnamese teaching/explanations.
- Preserve original study data, identifiers, and Vietnamese `meaning_vi`. New AI-authored ISSUE descriptions/notes use English; update existing issues by stable W-017 codes from Writing state; legacy text updates reuse the exact original wording.

Every generated inbox block must start with @date YYYY-MM-DD for the actual session date.
Use configured local today unless the learner specifies another date; never reuse stale state dates.
Undated legacy ingestion remains supported with a Vietnamese warning naming the effective date.
Preserve original dates and deduplication on recovery.

Vocabulary state lists are capped at 5 due and 5 forgotten entries; lower display limits remain valid.
Keep full queues/counts/storage; previews alone are shortened. Fetch exact stored words before
logging reviews for truncated entries. Output size is bounded, not byte/token invariant.

Reading cadence: two chats/week with the current weekly_texts=2. Daily independent
reading is self-study, excluded from chat counts. Daily Reading minute allocations
are study budgets, not extra chats. Only assessed exercises create READ results.

## Design invariants

- Preserve `{Skill}/{Level}/`: Grammar, Listening, Reading, Speaking, Vocabulary, Writing; levels A1/A2/B1/B2/C1. Each skill has its own current level in `config.yaml`.
- Keep skill-specific tracking units, scores, priorities, state, and eligibility separate; share infrastructure only. Do not impose one assessment formula on all skills.
- Grammar/lexical errors alone use NEW/ACTIVE/PRACTICING/FIXED/REOPENED. Count grammar/punctuation/cohesion/style by code, lexical/preposition/spelling errors by normalized wrong phrase. Vocabulary-bank recognize/use schedules are independent.
- Grammar lifecycle counts PASS/EXERCISE only on dates strictly later than the latest ERR. A failure invalidates all same-day successes; replay failures first to avoid transient FIXED/REOPENED states. Receipt order is ingestion order, not attempt order. Preserve this date-only policy for refresh and historical replay.
- English Writing scoring requires reference/rubrics/writing.md; the inline prompt table is a summary. Read the rubric with workspace access; if unavailable, continue unscored practice.
- Writing tracks six dimensions, recurring issues, unresolved old errors, weak/neglected dimensions, reduced effort on stable dimensions, one time-appropriate task, and end-session progress. Do not default every session to grammar/vocabulary.
- Listening/Speaking are self-reported journals, not generated lessons, speech recognition, or automatic pronunciation assessment.
- Keep thresholds, weights, intervals, and operational limits in config/defaults. States stay under 350 words; human plans/reports stay about one page. Never require the tutoring AI to read the DB or entire workbook.

## Data safety

- SQLite `data/english.db` is authoritative; Excel is export-only. A locked workbook must not invalidate ingestion.
- Use transactions, atomic writes, and SQLite backup APIs. Archive processed records before removing inbox lines; retain invalid records and their effective dates. Preserve deduplication and pending-cleanup receipts across crashes/day changes.
- Preserve the project OS lock across complete command lifecycles, including recovery, backups, archive/inbox writes, receipt cleanup and generated outputs. Never hold it across level-confirmation input or watch idle waits. See `docs/process-coordination.md`; low-level ingestion callers supply current config and level recovery, while `cli.run_ingest` coordinates the complete lifecycle.
- Never delete or rewrite learner files, custom prompts/cards/references, or history without explicit authorization. `init` creates missing files only. Preserve historical eligibility and recoverable level changes.
- `initialize(root)` rejects an existing local config pointing elsewhere before creating files or opening a DB. Plain CLI `init` selects the program directory, so a copied local config cannot redirect it to the original dataset. `init --root` selects that root and its local config, overriding `--config`. Without `--root`, an explicitly supplied `--config` selects its configured root, preserving intentional external datasets; a missing config selects its parent. Relative config roots resolve against the config directory.
- Promotion requires `--test-passed` and interactive y/n; demotion requires y/n. Never change levels automatically.
- Use pathlib, explicit UTF-8 (`utf-8-sig` for inbox), sqlite3, and the standard library. External dependencies are PyYAML/openpyxl; pytest is for development. Time-dependent business logic accepts `today`.

Use run.bat as the common Windows entry point; it delegates to the existing tracker.cmd without duplicating interpreter discovery. A quoted absolute run.bat path works from other directories. Keep old entry points working. Missing config/local-package diagnostics use Vietnamese and point to run.bat; distinguish local package failures from third-party dependencies. Do not claim repository code can localize Python/shell errors emitted before tracker.py is found or loaded.

`run.bat context <skill>` builds progress/context-<skill>.md from fresh selected-skill state,
current config/date, installed/custom prompt/common rules/error codes and required Writing rubrics.
Use it internally in chat-first sessions; manual single-file paste is a fallback only.
Never treat context creation as a completed study session or import its syntax examples.
Pending checkpoints identify skill with the slash metadata header or a skill: line and a valid status.
For a saved long exercise, write task_path: <project-relative .md/.txt path> in the checkpoint.
A matching primary checkpoint wins; otherwise use a unique pending progress/sessions/*.md checkpoint.
Saved checkpoints are not resumed. Preserve ambiguous sessions, source customizations and user-owned output files.

## Work and verification

Inspect relevant files before editing. Complete authorized work continuously: do not stop for approval after every milestone or routine decision. Give brief Vietnamese progress/results and name unverified limits. Keep this file and the specification aligned when requirements change.

For code changes, add meaningful regression coverage and run the full suite. Tests use temporary DBs/directories, never real learner data. For documentation-only edits, check references, commands, and consistency; new tests are unnecessary. Read actual output before claiming success.

Run from this directory:

```powershell
python -m pytest -q
.\tracker.cmd doctor
```

If the Windows `python` alias fails, use the installed interpreter:

```powershell
& "$env:USERPROFILE\AppData\Local\Python\pythoncore-3.14-64\python.exe" -m pytest -q
```
