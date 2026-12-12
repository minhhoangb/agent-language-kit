# English Tracker — maintained specification

English reference for coding agents, updated from the user's original specification and subsequent explicit decisions. `AGENTS.md` summarizes working rules; `README.md` explains usage in English. No Downloads file is required at runtime.

## 1. Purpose and implementation status

An offline Python CLI helps a Vietnamese learner track English study. A separate chat AI corrects work, scores exercises, and drafts lessons. The learner pastes structured results into `inbox.txt`; Python saves, counts, prioritizes, schedules, and generates compact state, plans, reports, eligibility checks, and Excel exports.

M1–M6 are complete. Maintain the existing application; do not rebuild from M1. The recorded check on 2026-11-28 was 47 passing tests on Windows/Python 3.14. Python 3.10+ is the target; clean-machine installation and direct Microsoft Excel UI verification remain untested.

Do not add AI API calls, runtime networking, a GUI/web app, generated lessons inside the script, speech recognition, automatic pronunciation scoring, Excel imports, or automatic promotion.

## 2. Language and simplicity

Learner goals are agent-managed Markdown, defined in [the goal protocol](../docs/learning-goals.md): `progress/goals.md` is a short English destination brief; topic details and preserved sources are read on demand. Goals do not establish current levels, create study results, modify thresholds or integrate automatically with CLI context/plans/reports. See `reference/goals-template.md`. Existing assessment and level-confirmation rules remain authoritative.

- English: AGENTS/specification, `prompts/*.md`, rubric/reference descriptions, every generated `state.md`, and `progress/plan-YYYY-Www-ai.md`.
- README files use English (user decision, 2026-12-04).
- Vietnamese: user conversation, CLI help/errors/status/eligibility, human weekly plans, monthly reports, and level-history reports. English prompts must ask the chat AI to teach/explain in Vietnamese.
- Preserve original learner data, identifiers, and Vietnamese `meaning_vi`. New AI-authored ISSUE descriptions/notes use English; updates use stable Writing issue codes; legacy text updates reuse exact wording, including old Vietnamese text.
- State files stay below 350 words; human plans/reports stay about one page. Never ask the tutoring AI to read the full DB or Excel history.
- Prefer standard Python; runtime dependencies are PyYAML/openpyxl, with pytest for tests. Use sqlite3 without an ORM, pathlib, explicit UTF-8, and simple readable code. Short Vietnamese business-rule comments/docstrings are allowed.

## 3. Layout and configuration

Default root is `D:/Language/English`, configured in `config.yaml`. Preserve skill-outside/level-inside organization:

```text
English/
  AGENTS.md, CODEX_SPEC_english_tracker.md, README.md
  config.yaml, inbox.txt, tracker.py, tracker.cmd
  english_tracker/                 # code and bundled resource templates
  data/english.db
  data/inbox_archive/YYYY-MM-DD.txt
  data/inbox_errors.txt
  data/backups/
  reference/error_codes.md
  reference/rubrics/writing.md
  prompts/{common_rules,grammar,writing,vocabulary,reading,listening,speaking}.md
  progress/
  tests/fixtures/
  {Grammar,Listening,Reading,Speaking,Vocabulary,Writing}/{A1,A2,B1,B2,C1}/
```

Each skill has its own level in config. `init` creates missing directories, config, inbox, references/templates, and DB; never overwrite existing files. Generate state only in the current-level directory; export Excel for every level with data. Retain old levels and unknown learner cards/readings/files.

`initialize(root)` must reject an existing `root/config.yaml` whose resolved root differs from the initialization directory, before any file creation or DB connection. Report both paths; never rewrite the config silently. Plain CLI `init` selects the program directory and validates its local config, so a copied config cannot silently redirect initialization to the original dataset. CLI `init --root PATH` selects that directory and its local config, taking precedence over `--config`. Without `--root`, an explicitly supplied `--config PATH` uses that config's root, or its parent directory if it is missing. Explicit selection remains intentional even when PATH equals the default config path. Keep intentional external config/dataset selection working. Relative config roots resolve against the config directory, independently of the working directory. Other commands retain their configured-root behavior.

Keep all thresholds, weights, intervals, and operational settings in config with defaults in `english_tracker/config.py`. Missing/invalid safe settings warn and use defaults. An unsafe/missing root stops rather than writing to an unintended location. Canonical complete defaults are in the code and installed YAML; core defaults are:

| Setting | Default |
|---|---|
| Time/levels | Asia/Ho_Chi_Minh; monday; Grammar/Vocabulary/Reading/Writing A2; Listening/Speaking A1 |
| Daily plan | 60 minutes; at least 3 written sentences |
| Grammar lifecycle | ACTIVE after 2 fails; FIXED after 4 clean weeks and 2 passes spaced ≥7 days; exercise pass accuracy ≥0.9 |
| Grammar priority | 30d fails ×2 + 7d fails ×3 + reopened bonus 5 + recent severity-2 bonus 2 − clean-14d penalty 3 |
| Grammar targets | Top 3 grammar and up to 5 lexical errors; promotion ≤5 active/reopened and exercise accuracy ≥0.8 over 3 completed weeks |
| Vocabulary | Leitner [1,3,7,14,30] days; ≤10 new words/week; usable box_use ≥3; A1/A2/B1/B2 promotion counts 150/300/600/1000 over 3 completed weeks |
| Reading | Unknown ratio 0.02–0.05 appropriate; promotion accuracy ≥0.8 over 3 texts; early-easy ratio <0.02; 2 Reading chats/week; daily independent reading is not a chat; recent window 5 |
| Writing | Six dimensions, scores 1–4; stable ≥3 over 3 sessions; recurring-issue window 2; promotion means ≥3 over 5 sessions; max errors/100 words A1/A2/B1/B2=12/9/6/4 |
| Listening | Promotion main comprehension ≥70% for 3 consecutive qualifying attempts; reminder after >3 days |
| Speaking | Promotion means ≥3 in all three dimensions over 4 sessions |
| Operations | Keep 14 daily backups; watch quiet 3 seconds/poll 1 second; state <350 words |

Additional configured weights support unequal time allocation and output limits. C1 is the highest tracked level; missing C1 promotion thresholds do not imply a higher level.

## 4. Code and database responsibilities

`tracker.py` is a thin entry point; `tracker.cmd` locates an installed Python when Windows aliases fail. Package: `cli.py` coordinates commands; `config.py` validates/initializes; `db.py` owns connections/schema/migrations; `inbox.py` validates/imports/archives/cleans; `modules/base.py` defines ingest(rows), state(), plan_items(), eligibility(), and optional refresh(). Six module files implement independent skill rules. `reports.py`, `levels.py`, `export_excel.py`, `backup.py`, `utils.py`, `resources.py`, and `assets/` have their named infrastructure roles.

SQLite `data/english.db` is authoritative. Enable foreign_keys, use transactions and `PRAGMA user_version` migrations, and check integrity. Log ISO date, skill level at ingestion, ID, creation timestamp, and unique line_hash on inbox-derived events. Source reading/listening levels and word levels are separate metadata.

Serialize complete project operations with the nonblocking OS lock in `data/.tracker.lock`, covering DB opening/migrations, recovery, backup/retention, inbox snapshots, archives, receipt cleanup, configuration and generated outputs. Nested calls reuse ownership in the same thread; different resolved roots remain independent. Conflicting one-shot commands fail with a Vietnamese message; watch retries later and releases ownership during idle waits. Release before level-confirmation input, then reacquire/reload/recover and reject a changed skill level before applying the confirmed transition. Exceptions and process termination release the OS handle; the lock file persists. See `docs/process-coordination.md` for command boundaries and deterministic concurrency tests.

Schema 2 adds unique writing_issues.issue_code (W-017, derived from persistent row ID); schema-1 migration backfills codes transactionally and preserves events/receipts. A trigger assigns codes to new issues. Never delete/rebuild the issue registry during refresh; resolved issues keep their code. Codes are project-local and survive backdated events, reopen and level changes.

Shared tables: meta, level_history, inbox_records, level_tests. Skill tables: errors/error_items/exercises/practice_plan/error_status_history; writing_sessions/writing_issues/issue_events; vocab_bank/vocab_reviews; reading_log/listening_log/speaking_log. Exact columns are declared in `db.py`. Journals/receipts support recovery and historical calculations; never discard them as redundant aggregates.

## 5. Inbox contract and safety

One record per line, trimming whitespace around `|`. Tags are case-insensitive. Ignore blank lines and lines starting `#`. Every generated inbox block must start with @date YYYY-MM-DD for the actual session date. Use configured local today unless the learner specifies another session date; never reuse stale state dates. If the actual date is unavailable, ask before generating records. The directive applies to following records. Legacy records without a preceding directive still use the existing fallback date, but ingestion prints a Vietnamese warning naming the effective date (once per fallback date per invocation). Empty/comment-only input does not warn; malformed directives remain blocking errors. Recovery retains original dates/hashes and deduplicates committed records; new undated appended records also warn. Read BOM/CRLF with `utf-8-sig`. Replace content pipes with `/`. Optional trailing fields can be omitted; empty middle fields keep their separators.

```text
ERR | area | code | wrong | correct | sentence | severity | source
PASS | code_or_wrong | source
WRITE | words | sentences | minutes | scores | focus | verdict | level_note
ISSUE | dimension | text | status
ISSUE | W-017 | resolved
VOCAB | word | pos | meaning_vi | example | word_level | origin
VTEST | word | mode | result
READ | title | level | words | minutes | main=2/2,detail=1/2,infer=0/1,context=1/1 | unknown_words
EXERCISE | module | code_or_topic | correct | total
LISTEN | source | minutes | level | main_pct | detail_pct | verbatim_pct | subtitle | note
SPEAK | topic | minutes | fluency | pronunciation | vocabulary | note
TEST | skill | level | result | note
```

Validate fields/types/ranges/dates before accepting records:

- ERR area: vocab/grammar/collocation/preposition/spelling/punctuation/cohesion/style; severity 1/2; source writing (default) or exercise. Grammar codes must exist in the editable reference.
- PASS requires an unambiguous existing error; source defaults exercise. WRITE scores are comma-separated dimension=integer pairs; omit unassessed dimensions. focus is one of six dimensions; verdict better/same/worse (omitted verdict defaults same).
- ISSUE status open/resolved. New issues use dimension/text; legacy updates match normalized dimension/text case-insensitively. Prefer existing issue_code from Writing state for updates; unknown codes are rejected and retained in inbox. VOCAB level A1–C1; origin reading/writing/listening/speaking/other (default other). VTEST mode recognize/use and result pass/fail; the word must exist for that date.
- READ scores are separate type counts; at least one question is required. unknown_words is comma-separated. EXERCISE has positive total and correct within 0..total. LISTEN percentages 0–100, subtitles none/en/vi. SPEAK scores are integers 1–4. TEST result pass/fail.

Write valid records and their immutable inbox journal in one transaction; semantic line failures may be isolated with savepoints. A DB failure rolls back the transaction and keeps inbox unchanged. Invalid lines stay in inbox and are described with line numbers/Vietnamese reasons in `data/inbox_errors.txt`.

Hash effective date plus normalized tag/fields. Known hashes are skipped. After commit, append processed records with explicit dates to the daily archive before removing their inbox lines. Retain invalid lines with date context; pin undated retained errors to their original date. Remove date directives belonging to completed groups, avoiding stale dates for new sessions. Invalid date directives block subsequent records until a valid directive.

Persist pending snapshot/effective-date receipts with DB changes so archive failure or next-day retry cannot duplicate already committed sessions. If inbox changes during processing, preserve it and retry through deduplication. Watch must not mark unseen edits as processed. Print per-tag additions, error/duplicate counts, and unknown-word reminders in Vietnamese.

## 6. Error codes and Grammar

`reference/error_codes.md` contains the original 36 code/area definitions plus user additions, as `CODE | area | English description`; initial definitions live in `resources.py`. Preserve identifiers and custom codes; prompts never invent codes.

An error item is `(area,key)`: use code for grammar/punctuation/cohesion/style; normalized wrong phrase for vocab/collocation/preposition/spelling. Store individual fail/pass history and aggregate dates, counts, status, reopen count, and original level. Do not merge lexical errors with vocabulary-bank words.

Lifecycle: one fail NEW; configured fails ACTIVE; weekly selected items PRACTICING; FIXED requires the full clean period plus enough spaced passes after the most recent fail. PASS or matching sufficiently accurate grammar EXERCISE supplies a success; do not double-count one attempt through both tags. A new fail after FIXED becomes REOPENED. Pure, time-testable lifecycle calculation runs after ingest and during state/plan. Unresolved errors carry across levels.

Grammar lifecycle uses effective dates, not time-of-day or ingestion order: a qualifying PASS or EXERCISE must have a date strictly later than the latest ERR. Any failure invalidates all success evidence for that item on the same date, regardless of inbox line order or import batch. Replay failures before successes within each date so same-day successes cannot produce a transient FIXED/REOPENED transition. Inbox receipt IDs record ingestion sequence, not attempt sequence; do not compare IDs across errors/exercises or synthesize end-of-day exercise ordering. Apply this policy identically to refresh, historical eligibility and monthly transitions, including backdated imports. Pass spacing and clean periods remain measured in calendar days; preserve original events and deduplication receipts.

Use the configured priority formula in section 3, exclude FIXED items, and keep grammar/lexical rankings separate. Severity bonus requires a severity-2 fail in the last 30 days. Plans select top configured items and reference `Grammar/{level}/cards/{CODE}.md`, or ask the chat AI to draft the missing card. Eligibility checks active/reopened limits and mean grammar exercise accuracy for each required completed week, reconstructing history rather than projecting today's aggregates backward; missing samples do not qualify.

## 7. Writing

Track nullable 1–4 scores for grammar, vocabulary, naturalness, clarity, logic, cohesion, plus recurring issues. Sessions record original words/sentences/minutes, focus/verdict/note and error count. ERR remains in the shared log; source=writing links by date and Writing level at ingestion. Multiple WRITE records on the same date/level share errors proportional to word counts so totals are not duplicated. Late-arriving ERR must update metrics.

Calculate words, mean words/sentence, errors/100 words, sessions in 7 days, and day streak (which may continue through yesterday when today has no writing). Suggest focus in order: recurring open issues; unresolved old errors; lowest recent mean dimensions; least recently practiced dimensions. Reduce time on stable dimensions and exclude them from dimension suggestions; specific unresolved old errors may still be highlighted. ISSUE has no session ID, so recurrence uses distinct session dates.

Suggest one task by configurable time boundaries: sentence correction ≤10 min, paragraph rewrite 11–25 min, outline-to-developed-ideas >25 min. State includes last 3 sessions, recent dimension means, up to 5 open issues/old errors, stable and neglected dimensions, this/last week's error rate, sentence length, streak and priorities. Eligibility requires enough current-level sessions, every assessed dimension's mean at threshold, and mean session errors/100 words within the level limit. An unassessed window does not qualify.

## 8. Vocabulary

Vocabulary state display lists have default and maximum 5 entries each (due/most-forgotten). Keep smaller configured limits; clamp larger legacy values with a Vietnamese warning. Display setting: vocabulary.state_due_limit. Word previews are at most 25 characters and meaning previews at most 25 characters. Stored words/glosses and complete scheduling queues/counts remain intact. Retrieve exact stored text before logging a review from a shortened preview. List/preview size is bounded independently of history; sparse lists, content and numeric counters can still vary output size. Verify 30/180/365-day histories and long Unicode input without relying on global state truncation.

Normalize unique words/phrases. Store part of speech, Vietnamese meaning, example, word level, origin, added date, independent recognize/use boxes and due dates. New words start at box 1 due after the first interval. Pass advances one box to a maximum of 5; fail resets to 1. Schedule from the resulting box's interval. Reviews retain mode/result/date for historical replay.

ERR vocab/collocation with correct matching a bank word resets use to 1 and due immediately on that event's date. Re-entering VOCAB updates descriptions without resetting reviews. Historical eligibility uses the word metadata valid at its cutoff, not later word_level edits.

Recover the earliest `added_date` from accepted VOCAB receipts and the stored addition date, independently of description updates. Descriptions follow study date, then receipt ID for same-day corrections; cutoff plans/eligibility use the last description at or before that date. Refresh repairs existing aggregates from receipts and replays recognize/use histories independently. Monthly new-word counts use `added_date`, while the bank's original `date`, level, ID and source hash retain import provenance. No schema change is required. Legacy words without VOCAB receipts retain stored metadata/date as fallback; missing descriptions, actual dates or rejected reviews cannot be reconstructed without their original records. Retry retained reviews after recovering the earlier VOCAB.

Review planning filters above-level words and applies the weekly new-word limit. State shows due counts by mode, up to 5 word/meaning pairs, 5 most-forgotten words, per-mode box counts and usable words versus target. Eligibility reconstructs usable counts at each required completed week's cutoff. Monthly 7/30-day retention uses reviews spaced at least that long since the previous same-mode review, with sample counts; missing data is not 0%.

## 9. Reading, Listening and Speaking

Reading cadence: two tutor chats/week under the current reading.weekly_texts=2. Daily independent reading is self-study and does not add chats or completed assessed READ records. Daily Reading minute allocations are study budgets, not invitations to open another chat. Human and AI weekly plans must distinguish these concepts.



Reading records title/source level/words/minutes, main/detail/infer/context correct and total counts, unknown words/count, wpm=words/minutes and unknown_ratio=count/words. Calculate overall and separate question-type accuracies. Target the weakest measured type in the last 5 texts. State includes last 3 texts, type accuracies, mean speed/unknown ratio, difficulty judgment and next target. Eligibility requires consecutive texts meeting accuracy and upper unknown-ratio limits; perfect accuracy with very few unknown words suggests an early test. READ only reminds the learner to add VOCAB with meanings; never adds unknown words automatically.

Listening logs source/minutes/source level, main/detail/verbatim percentages, subtitles and note, all self-reported. State shows 7/28-day minutes, mean main comprehension per subtitle condition over 28 days, four weekly trends, recent sources, last date and inactivity reminder. Eligibility checks consecutive no-subtitle attempts at current-level sources meeting the threshold; low scores or unsuitable source levels break that filtered sequence. Written summaries do not measure hearing/pronunciation.

Speaking logs normalized topic/minutes and self-rated fluency/pronunciation/vocabulary. State shows 7/28-day minutes, recent dimension means, weakest dimension, oldest unrepeated topic and first/latest comparisons for repeated topics. Ask the learner to replay recordings; no automatic assessment. Eligibility requires the full current-level session window and all three means meeting threshold.

## 10. CLI and output

context <skill> writes progress/context-<skill>.md using fresh selected-skill state and current level/date/timezone/variety/skill settings. Bundle installed/custom skill prompt, common rules, full local error-code reference and required Writing rubric(s); omit exact documents already embedded. Do not rewrite custom source files, invent sessions or include DB/workbook/inbox/archive dumps. A matching pending progress/session.md takes precedence; otherwise select exactly one matching pending progress/sessions/*.md checkpoint. Checkpoints identify skill through the slash header or skill: metadata, status through status:, and long exercises through task_path: <project-relative .md/.txt file>. Skip saved checkpoints; refuse ambiguous/invalid pending metadata or unsafe paths. Include referenced task text in the same file. Validate nonempty required sources before state/publish; atomic UTF-8 output replaces only a generated file with its context marker. Preserve previous context on failure, source customizations, study logs, levels and ingestion receipts. Only the state has the compact word limit; a complete context bundle is larger because it includes references. This is a one-file manual-paste fallback, not a requirement that chat-first learners manage files. Regenerate for each new session; never use a stale package date as today.



run.bat is the common Windows entry and delegates to the existing project launcher. Invoke its quoted absolute path from any cwd; preserve argument quoting, project-root anchoring, interpreter discovery and exact exit status. Retain legacy entry points and direct absolute tracker.py launches. Missing config/local-project-package diagnostics are Vietnamese with a concrete run.bat command. Third-party dependency failures retain installation guidance. A relative python tracker.py with no such file in cwd fails inside Python before project code loads; that interpreter/shell diagnostic cannot be translated by this repository. Document this boundary and recommend the absolute run.bat command; do not change global PATH/shell configuration.



Use `python tracker.py COMMAND` or `./tracker.cmd COMMAND`. Help/messages are Vietnamese. Global `--config PATH` precedes the command.

| Command | Behavior |
|---|---|
| init [--root PATH] | Create missing structure/files/DB only |
| ingest | Daily backup before first import, validate/import, refresh, summarize, export Excel |
| watch | Ingest after configured quiet period; Ctrl+C exits; ignore own cleanup but retry unseen edits |
| status | Independent levels, writing streak, error-state counts and due vocabulary modes |
| state SKILL / state all | Generate/print English current-level states |
| plan | Generate short Vietnamese human plan and English `-ai.md` companion |
| report YYYY-MM [--level LEVEL] | Compare with previous month, optionally filtering event levels |
| check-level SKILL | Explain each condition/evidence without changing levels |
| promote SKILL --test-passed | Require flag and y/n; advance one level, persist history/config, generate new-level state |
| demote SKILL | Require y/n, lower one level, preserve history, generate state; no passed-test flag |
| export | Re-export every skill/level with data; no Excel import |
| backup | SQLite backup API, atomic finalization, retain 14 daily copies |
| doctor | Check config/DB/directories/libraries/timezone/write access; Vietnamese repair guidance |

Eligibility suggests when to take a test. Explicitly confirmed real tests may justify promotion with incomplete diary samples; TEST records alone never change levels. C1/A1 are bounds. Commit pending-level intent with history so interrupted config/state writes recover without overwriting unrelated later config edits.

## 11. Plans, monthly reports and Excel

On Sunday, plan the following week; otherwise the current week, respecting configured week start. Prioritize lower-level skills, then weaker recent performance; allocate unequal time accordingly. Include Writing focus/reduced time, grammar targets/card paths, due words/lexical errors, Reading count/target, listening/speaking minutes, seven-day schedule, daily minimum writing and a checklist. Mark selected errors for that plan's week. The learner reads `plan-YYYY-Www.md` and pastes the English `plan-YYYY-Www-ai.md` with state to the chat AI.

Monthly comparison uses skill-specific metrics: Writing dimension means/error rate/words/sentence length/issues; Grammar FIXED/new/REOPENED counts, top 5 repeated errors versus previous month, old errors not recurring; Vocabulary new/usable counts and 7/30-day retention; Reading count/type accuracy/wpm/unknown ratio; Listening/Speaking minutes/self-ratings/trends. End with levels and eligibility at the report cutoff (the earlier of today and month-end). Reconstruct each skill's level from level_history in date/ID order: start with its earliest from_level and apply changes through the cutoff. Skills without history fall back to their configured levels, explicitly noted in the report. Use the reconstructed configuration for both displayed levels and eligibility, including the C1 bound. --level filters event metrics only; it does not replace historical skill levels. Never collapse skills into one score.

Export `tracking.xlsx` inside every skill/level with data, filtering event level, with readable headers/filters/frozen rows. Write temporary workbooks then replace. Remove XML 1.0 illegal characters only from exported strings; preserve SQLite, inbox and archived learner text, legal Unicode and text cell typing. Keep learner strings as text, not formulas. Locked Excel produces Vietnamese instructions to close/export again; DB ingestion remains successful. Report ingestion counts before export diagnostics; do not suppress unexpected programming errors. Never touch unrelated files.

## 12. Resources, recovery and maintenance

`init` installs missing common_rules/grammar/writing/vocabulary/reading/listening/speaking prompts and Writing rubric. English templates in `english_tracker/assets/` and installed defaults must remain aligned when explicitly updated; preserve custom edits/backups. The full reference/rubrics/writing.md is required before English Writing scoring; the inline anchor table is only a summary. Read it directly with workspace access; otherwise supply it through the manual fallback. If unavailable, continue unscored practice. Each prompt supplies role, state-based priorities, independent assessment/rubric, corrections, Vietnamese teaching, and exact final inbox block. Writing covers all six tutoring steps and concrete 1–4 anchors. Keep only 3–5 important errors, preserve meaning, use supplied codes, assess better/same/worse with evidence, and never invent data. Listening/Speaking stay short self-report guidance.

Explain failures in Vietnamese. DB corruption/open failure stops with backup recovery guidance; never delete damaged DB/inbox. Archive failure retains inbox plus pending receipts for safe retry. Atomic writes must not expose partially rewritten important files. Daily DB backups do not replace copying the full project to protect config/cards/custom files.

Completed acceptance groups: M1 config/DB/init/doctor/inbox and rollback; M2 pure grammar lifecycle/separate priorities/exercises; M3 eight-session Writing focus/state/metrics; M4 Leitner/reset/Reading questions/Listening/Speaking; M5 plans/reports/levels/Excel locks/watch/backups/historical recovery; M6 complete prompts/rubric/non-coder README. Later language and recovery regressions cover the agreed follow-up changes.

For code changes, use temporary DBs/directories, injected `today`, meaningful regressions, and the full pytest suite; never test against actual learner data. For documentation-only changes, verify references/commands/consistency without unnecessary new tests. Report actual verification and unverified limits in concise Vietnamese. Continue authorized work without stopping for routine milestone approvals, and update AGENTS/specification together when user decisions change.
