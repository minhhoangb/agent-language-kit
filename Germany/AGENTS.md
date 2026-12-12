# Germany Tracker — coding-agent instructions

## Study entry point

The opened folder already selects German; do not ask for a language or scan siblings. For chat-first tutoring, follow `../AGENTS.md` once if not already loaded. Handle files/commands for the learner; read only this skill's context. The specifications below are for maintenance, not every lesson.

Scope: this project and its subdirectories only. Work from `D:/Language/Germany`.
Do not inspect/edit sibling English/Spanish projects unless the user explicitly
requests cross-project work. Keep all runtime writes beneath the configured root.

## Learner goals

At session entry, read `progress/goals.md` if present; reuse it while current. Capture learner-supplied goals using [the shared goal protocol](../docs/learning-goals.md) and [local template](reference/goals-template.md). Read topic details only when needed; never reload the full source by default. Desired levels are not assessed levels. Goals remain personal files under `progress/`; no CLI/config/assessment changes are implied.

## Current product
The offline Python CLI is implemented; do not restart M1–M6 or recreate learner
data. Read `CODEX_SPEC_germany_tracker.md` for requirements and `README.md` for
human workflows. Historical test counts are not proof for new changes.
Python stores structured results from a separate tutoring chat; it never calls AI
or requires network at runtime. SQLite `data/tracker.db` is authoritative; Excel
is export-only. No GUI, audio recognition or automatic pronunciation assessment.

## Language policy (user decision, 2026-11-28)
- AI-facing instructions, technical specifications, tutoring prompts, rubrics,
  code descriptions, generated `state.md`, and `plan-*-ai.md`: concise English.
- README files use English (user decision, 2026-12-04).
- User conversation, CLI help/errors/status, human weekly plans, monthly
  reports and level-history reports: Vietnamese.
- English tutoring prompts explicitly require Vietnamese explanations and German
  examples within the current skill level, de-DE. Never teach through English.
- New AI-authored ISSUE descriptions/tracking notes: English. Preserve original
  learner text and Vietnamese `meaning_vi`. Update issues by stable W-017 codes from
  Writing state; legacy text updates reuse exact wording. Schema 2 migrates old issues safely.
- Never translate or rewrite database rows, inbox/archive records, custom learning
  content, or historical states merely to enforce this policy.
- `docs/progress.md` is a Vietnamese human verification log. `docs/archive/*.vi.md`
  preserves original historical documents; use the current English specification.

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

## Invariants and safety
- Preserve `{Skill}/{Level}/`, levels A1/A2/B1/B2/C1, and each skill's separate level.
  Existing loose A1..C1 folders and unknown learner files remain untouched.
- Keep skill-specific assessment, priorities and eligibility separate. Share
  infrastructure only. Writing has six dimensions, recurring/old issues,
  reduced effort on stable dimensions, one suitable exercise, end-session verdict.
- Grammar/lexical errors alone use NEW/ACTIVE/PRACTICING/FIXED/REOPENED. Group
  grammar/punctuation/cohesion/style by code; lexical errors by normalized phrase.
  NFC + trim + lower; never strip accents or use casefold (ß must differ from ss).
- Grammar FIXED: **4 clean weeks**, at least two qualifying passes ≥7 days apart
  after the latest fail. Record separable verbs as `an/rufen`, never embedded `|`.
- Vocabulary recognize/use schedules are independent. Wrong use resets use box.
  German nouns need article/plural; missing grammar_info warns but does not reject.
- Keep thresholds/weights/intervals in config. States <350 words; human plans and
  reports about one page. AI never needs the full database/workbook.
- Use transactions, atomic writes, SQLite backup API and UTF-8; inbox accepts BOM.
  Archive before removing successful lines; preserve invalid lines/effective dates.
  Retain pending-ingest receipts across crashes/day changes and level-change recovery.
- Locked Excel must not undo ingestion. `init` creates missing files only; preserve
  custom prompts/cards/references. Never erase data/history to fix setup problems.
- Promotion requires `--test-passed` and y/n; demotion y/n. Never change levels
  automatically. Time-dependent business logic takes `today`.
- Standard library + PyYAML/openpyxl; pytest for tests; Python 3.10+ target.

Use run.bat as the common Windows entry point; it delegates to the existing run.cmd without duplicating interpreter discovery. A quoted absolute run.bat path works from other directories. Keep old entry points working. Missing config/local-package diagnostics use Vietnamese and point to run.bat; distinguish local package failures from third-party dependencies. Do not claim repository code can localize Python/shell errors emitted before tracker.py is found or loaded.

`run.bat context <skill>` builds progress/context-<skill>.md from fresh selected-skill state,
current config/date, installed/custom prompt/common rules/error codes and required Writing rubrics.
Use it internally in chat-first sessions; manual single-file paste is a fallback only.
Never treat context creation as a completed study session or import its syntax examples.
Pending checkpoints identify skill with the slash metadata header or a skill: line and a valid status.
For a saved long exercise, write task_path: <project-relative .md/.txt path> in the checkpoint.
A matching primary checkpoint wins; otherwise use a unique pending progress/sessions/*.md checkpoint.
Saved checkpoints are not resumed. Preserve ambiguous sessions, source customizations and user-owned output files.

## Work and verification
Inspect touched code first. Complete authorized work without routine approval
stops. Ask only for missing information/conflicts that prevent safe progress.
Keep this file and the current specification aligned with user decisions.
For behavioral changes add meaningful regressions, run the full suite, inspect
the actual result, and briefly report in Vietnamese. Documentation-only edits
need consistency/reference checks, not new tests. Tests must use temporary DBs,
never learner data. State unverified limits explicitly.

```powershell
python -m pytest
.\run.cmd doctor
```

If the Windows Store alias fails:
```powershell
& "$env:USERPROFILE\AppData\Local\Python\pythoncore-3.14-64\python.exe" -m pytest
```
