# Spanish Tracker — coding-agent instructions

## Study entry point

The opened folder already selects Spanish; do not ask for a language or scan siblings. For chat-first tutoring, follow `../AGENTS.md` once if not already loaded. Handle files/commands for the learner; read only this skill's context. The specifications below are for maintenance, not every lesson.

Scope: `D:/Language/Spanish` and its subdirectories only. Open this directory as
the Codex project. Do not inspect/edit sibling language projects unless the user
explicitly requests cross-project work. Keep all runtime writes under this root.

## Learner goals

At session entry, read `progress/goals.md` if present; reuse it while current. Capture learner-supplied goals using [the shared goal protocol](../docs/learning-goals.md) and [local template](reference/goals-template.md). Read topic details only when needed; never reload the full source by default. Desired levels are not assessed levels. Goals remain personal files under `progress/`; no CLI/config/assessment changes are implied.

## Existing product
This is an implemented offline Python CLI; inspect the current code, config,
README and local specification if present before changing anything. Do not
restart milestones, initialize over learner data, or copy another language's
database/config/error table. Language: Spanish; configured variety: es-419.
Use actual config values rather than assuming defaults or importing German rules.
Canonical requirements: `docs/CODEX_SPEC_spanish_tracker.md` (English).
`docs/implementation-plan.md` is the English implementation record;
`docs/verification.md` is the Vietnamese human verification log.
`docs/archive/pre-english/` holds historical Vietnamese originals, not current instructions.

## Language policy (user decision, 2026-11-28)
- AI-facing instructions, specifications, tutoring prompts, rubrics, error-code
  descriptions, generated states and AI plan copies: concise English.
- README files use English (user decision, 2026-12-04).
- User conversation, CLI help/errors/status, human plans, monthly reports
  and level-history reports: Vietnamese.
- Tutoring prompts must require Vietnamese explanations and level-appropriate
  Spanish examples in the configured variety; no English teaching intermediary.
- New AI-authored ISSUE descriptions and tracking notes use English; preserve
  original learner content and Vietnamese meanings. Update issues by stable W-017
  codes from Writing state; legacy text updates reuse exact wording. Schema 2
  migrates old issues without rewriting history.
- Do not rewrite database rows, inbox/archive data, custom content or historical
  files solely to translate them. Generate separate AI/human views when needed.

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

## Design and data safety
- SQLite is authoritative; Excel is export-only. No AI/API calls or network at
  runtime; no GUI or audio recognition. Listening/Speaking are self-report journals.
- Preserve `{Skill}/{Level}/`, A1/A2/B1/B2/C1 and each skill's separate level.
  Keep assessment/priorities/eligibility specific to each skill; share infrastructure.
- Writing tracks six dimensions, recurring/old problems, weak/neglected dimensions,
  reduced time on stable dimensions, one exercise and an end-session verdict.
- Grammar/lexical errors alone have an error lifecycle; vocabulary recognize/use
  schedules are independent. Use this project's own error codes and thresholds.
- Normalize Unicode NFC + trim + lower. Preserve accents and ñ; do not strip marks
  or use casefold. Keep Spanish grammar_info and variety-specific rules intact.
- Transactions for DB writes; atomic important files; archive successful inbox
  records before removing them. Keep invalid lines and effective dates. Preserve
  deduplication, crash/day-change recovery, history and recoverable level changes.
- `init` creates missing files only. Never erase or overwrite learner files,
  custom prompts/cards/references or history without explicit authorization.
- Locked Excel must not undo ingestion. Use SQLite backup APIs and configured
  retention. Promotion requires --test-passed and y/n; demotion requires y/n.
- Keep thresholds/weights/intervals in config. AI state <350 words; human plans/
  reports about one page. Never require full DB/Excel in the tutoring chat.
- Python 3.10+, pathlib, UTF-8 (BOM-tolerant inbox), sqlite3. External runtime
  dependencies only PyYAML/openpyxl; pytest for tests. Pass today into time logic.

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
Use the smallest complete change. Finish authorized work continuously; ask only
when a missing fact/conflict prevents safe progress. Explain results in concise
Vietnamese and name unverified limits. Keep instructions aligned with user decisions.
Add meaningful regression coverage for behavior changes and run the full suite;
use temporary DBs, never real learner data. Documentation-only edits need reference/
consistency checks, not new tests. Historical test results are not current proof.

```powershell
python -m pytest
.\run.cmd doctor
```

If the Windows python alias fails:
```powershell
& "$env:USERPROFILE\AppData\Local\Python\pythoncore-3.14-64\python.exe" -m pytest
```
