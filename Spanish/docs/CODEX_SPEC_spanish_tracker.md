# Español Tracker — current implementation specification

Status: the offline CLI is implemented. Maintain the existing project; do not restart milestones.
This English specification preserves the original requirements and incorporates the user's language-policy update.
Historical Vietnamese originals are in `docs/archive/pre-english/`; they are not current agent instructions.

## 0. Scope, learner and responsibility

Project root: `D:/Language/Spanish`. Preserve the existing Skill/Level layout and any loose A1–C1 folders.
Do not read/write sibling language projects without explicit cross-project authorization. Each language has its own
DB, inbox, configuration and error catalog; never share data/cache or import another language's error codes.

The learner is Vietnamese and cannot maintain code. Keep installation straightforward, errors actionable, daily
minimums low (three Writing sentences by default), and plans/reports short. The tutoring chat (Claude/ChatGPT)
assesses work and creates lessons using the prompts and current state. Python never calls AI: it parses structured
results pasted into inbox, stores facts, calculates metrics/priorities, schedules reviews and exports views.

Language policy, latest user decision:
- AI instructions/specifications/prompts/rubrics/code descriptions, state files and AI weekly-plan copies: concise English.
- README files use English (user decision, 2026-12-04).
- User conversation, CLI help/errors/status, human weekly plans/monthly reports: Vietnamese.
- Tutoring prompts explicitly require Vietnamese teaching/explanations and level-appropriate Spanish examples;
  no English intermediary. New AI-authored ISSUE descriptions/tracking notes use English. Reuse existing ISSUE
  codes from state for updates; legacy text updates reuse exact wording. Keep original learner sentences, Spanish words/examples and Vietnamese `meaning_vi` unchanged.
- Preserve historical/custom content and data. Translate generated instructions/views, not database rows or archives.

Design decisions: independent logic and levels for six skills; SQLite authoritative, Excel export-only;
error lifecycle only for grammar/lexical errors; count grammar by code, lexical errors by wrong phrase;
Writing as a session assistant; Listening/Speaking as self-report journals; promotion always learner-confirmed;
report only 3–5 key errors per text. Update current instructions when the user changes decisions. Raise conflicts
that prevent safe work; settle routine implementation choices with the smallest data-safe solution.

## 1. Runtime and architecture

Learner goals are agent-managed Markdown, defined in [the goal protocol](../../docs/learning-goals.md): `progress/goals.md` is a short English destination brief; topic details and preserved sources are read on demand. Goals do not establish current levels, create study results, modify thresholds or integrate automatically with CLI context/plans/reports. See `../reference/goals-template.md`. Existing assessment and level-confirmation rules remain authoritative.

Windows 10/11, Python 3.10+. Use standard library, pathlib, sqlite3, explicit UTF-8; inbox accepts utf-8-sig/BOM/CRLF.
Only external dependencies: PyYAML, openpyxl, pytest (tests). No ORM, heavy framework, GUI, speech recognition,
automatic pronunciation assessment, AI/API calls or runtime network dependency. Scripts do not generate lessons.
Use config/defaults for thresholds, weights, intervals and operational limits. Missing/unsafe configuration values
warn in Vietnamese and use safe defaults; malformed YAML/unsafe root stops before learner-data ingestion.
Business logic receives `today` for deterministic tests; calendar dates follow the configured timezone.

Structure:
- `tracker.py`: thin entry point; `lang_tracker/cli.py`: argparse and orchestration.
- `config.py`, `db.py`, `inbox.py`, `utils.py`: shared infrastructure only.
- `modules/base.py`: Module interface (`ingest`, `state`, `plan_items`, `eligibility`).
- `modules/{grammar,vocabulary,reading,writing,listening,speaking}.py`: independent skill logic.
- `export_excel.py`, `reports.py`, `levels.py`, `backup.py`, `watch.py`, `templates.py`.
- `data/tracker.db`; `data/inbox_archive/YYYY-MM-DD.txt`; `data/inbox_errors.txt`; `data/backups/`.
- `reference/error_codes.md`, `reference/rubrics/{writing,writing_spanish}.md`.
- `prompts/{writing,grammar,vocabulary,reading,listening,speaking,common_rules}.md`.
- `progress/`: weekly plans, monthly reports; `tests/fixtures/`: all-tag sample inbox including invalid rows.

Each skill directory is Grammar/Listening/Reading/Speaking/Vocabulary/Writing, each with A1/A2/B1/B2/C1.
Generate `state.md` only in the skill's current level. Export `tracking.xlsx` for all levels with data, plus the
current level. Preserve old-level files and all unknown learner files/cards. `init` creates missing files only.

## 2. Configuration defaults

Canonical template: `lang_tracker/templates/config.yaml`; operational additions: `config.py:DEFAULTS`.
`init` writes their merged defaults, using the actual project directory as root. Defaults:
- language=spanish, variety=es-419, level_scale=[A1,A2,B1,B2,C1], timezone=Asia/Ho_Chi_Minh,
  week_starts_on=monday; every skill starts A1 independently.
- weekly_plan: minutes_per_day=60; min_daily_writing_sentences=3.
- grammar: active_after_fails=2; fixed_after_weeks_clean=4; fixed_min_exercise_accuracy=.9;
  fixed_min_passes=2; fixed_pass_spacing_days=7; weekly_top_n=3.
  Priority weights: w_fail_30d=2, w_fail_7d=3, bonus_reopened=5, bonus_severity2=2, penalty_clean_14d=3.
  Promotion: max_active_items=5, min_exercise_accuracy=.8, consecutive_weeks=3.
- vocabulary: leitner_intervals_days=[1,3,7,14,30], weekly_new_words_max=10,
  promote_targets={A1:150,A2:320,B1:650,B2:1100}, consecutive_weeks=3.
- reading: ok_unknown_word_ratio=[.02,.05], promote_min_accuracy=.8, promote_consecutive_texts=3,
  easy_unknown_ratio=.02, weekly_texts=2 (two Reading chats/week; independent daily reading does not count as a chat).
- writing: dimensions=[grammar,vocabulary,naturalness,clarity,logic,cohesion], score_scale=[1,4],
  good_score=3, good_streak_sessions=3, recurring_issue_sessions=2, promote_min_score=3,
  promote_window_sessions=5, errors_per_100_words_max={A1:14,A2:10,B1:7,B2:4}.
- listening: promote_main_idea_min=70, promote_consecutive_sessions=3, remind_after_days=3.
- speaking: promote_min_score=3, promote_window_sessions=4.
- backup_keep=14; watch settle_seconds=3, poll_seconds=1.
- limits: state_words=349, text_preview_chars=65, state_recent=3, recent_window=5,
  state_items=5, vocab_due=15, vocab_error_top=5, report_words=650, plan_words=650.

Validate types/ranges: positive counts/intervals, ratios 0..1, scores 1..4, percentages 0..100;
priority weights may be zero. Root must match the project containing tracker.py. Reject paths escaping it,
including through symlinks. Do not silently alter valid learner settings.

## 3. Inbox protocol

One record per line: TAG | field1 | field2 ... . Trim surrounding whitespace; tags are case-insensitive.
Blank lines/# comments are ignored. Every generated inbox block must start with @date YYYY-MM-DD for the actual session date. Use configured local today unless the learner specifies another session date; never reuse stale state dates. If the actual date is unavailable, ask before generating records. The directive applies to following records. Legacy records without a preceding directive still use the existing fallback date, but ingestion prints a Vietnamese warning naming the effective date (once per fallback date per invocation). Empty/comment-only input does not warn; malformed directives remain blocking errors. Recovery retains original dates/hashes and deduplicates committed records; new undated appended records also warn.
An invalid date directive invalidates subsequent rows until a valid directive; never silently reassign dates.
Use / rather than | inside fields. Keep delimiters for empty optional middle fields; optional tails may be omitted.

| Tag | Fields in order |
|---|---|
| ERR | area, code, wrong, correct, sentence, severity, source |
| PASS | code_or_wrong, source |
| WRITE | words, sentences, minutes, scores, focus, verdict, level_note |
| ISSUE | dimension, text, status (legacy/new); or existing issue_code, status |
| VOCAB | word, pos, meaning_vi, example, word_level, origin, grammar_info |
| VTEST | word, mode, result |
| READ | title, text_level, words, minutes, questions, unknown_words |
| EXERCISE | module, code_or_topic, correct, total |
| LISTEN | source, minutes, source_level, main_pct, detail_pct, verbatim_pct, subtitle, note |
| SPEAK | topic, minutes, fluency, pronunciation, vocabulary, note |
| TEST | skill, test_level, result, note |

- ERR areas: vocab/grammar/collocation/preposition/spelling/punctuation/cohesion/style.
  severity 1/2 (2 impairs meaning); source writing/exercise, default writing. Codes must exist and match area.
- PASS source defaults exercise; identify an existing code/wrong phrase. Ambiguous matches remain invalid.
- WRITE scores e.g. grammar=3,vocabulary=2,clarity=3; omit unassessed dimensions. Scores integer 1–4;
  focus one dimension; verdict better/same/worse. words/sentences positive integers, minutes positive.
- ISSUE status open/resolved. Update by existing W-017 code from state; unknown codes stay in inbox. Legacy/new records match dimension + normalized text; legacy updates reuse exact wording. Codes are project-local and survive refresh, backdating, reopen and level changes.
- VOCAB word_level A1–C1; origin reading/writing/listening/speaking/other. Missing noun article/grammar_info
  warns but does not reject. VTEST mode recognize/use, result pass/fail, word must already exist.
- READ questions e.g. main=2/2,detail=1/2,infer=0/1,context=1/1. Unknown words comma-separated.
- EXERCISE module is one of the six skills; correct integer 0..total, total positive. Grammar code must exist.
- LISTEN percentages 0..100; subtitle none/en/vi. SPEAK three integer self-ratings 1–4.
- TEST result pass/fail; logging a test never automatically changes levels.

Validate each line, then ingest valid records in one explicit transaction with per-row validation savepoints.
Database errors rollback the complete batch and retain inbox. Invalid rows remain in inbox and are described
with line number/reason in `data/inbox_errors.txt` in Vietnamese. Archive processed lines with their effective
dates before removing them; append to the daily archive. Hash date + canonical line to deduplicate globally.
Report added counts by tag, invalid count and duplicate count in Vietnamese. Processed duplicate rows may be removed.
Retain pending-cleanup receipts so retries after commit, crashes or day changes never duplicate a previous batch.
When all records are processed, remove obsolete date directives; preserve date context for remaining invalid rows.
If the user saves more input concurrently, preserve changes; never overwrite uncertain contents silently.

## 4. Database and error catalog

Use SQLite foreign_keys=ON and PRAGMA user_version migration (current schema 2). Journals have id, ISO date,
recorded skill level, unique line_hash, created_at. Aggregates/meta are derived structures. Store READ/LISTEN
content levels separately from recorded skill level. Main tables:
- level_history(skill,from_level,to_level,date,note), meta(key,value), global inbox_records(tag,payload,...).
- errors(item_id,area,code,wrong,correct,sentence,severity,source,result,...).
- error_items(area,key,code,display_wrong,display_correct,status,fail_count_total,first_seen,last_fail,last_pass,
  reopened_count,level_first_seen,practicing_week), unique(area,key); error_status_history.
- exercises(module,code_or_topic,correct,total,...).
- writing_sessions(words,sentences,minutes,focus,verdict,level_note,six score_* columns,errors_count,...).
- writing_issues(dimension,text,text_key,status,first_seen,last_seen,times_seen,issue_code); writing_issue_events.
  Schema-1 migration transactionally backfills unique W-017 codes from persistent issue IDs. A trigger allocates codes for new issues; preserve IDs, event content, hashes and recovery receipts. Never delete/rebuild the issue registry.
- vocab_bank(word unique,pos,meaning_vi,example,word_level,origin,grammar_info,added_date,
  box_recognize,box_use,due_recognize,due_use,last_review,passes_total,fails_total,...);
  vocab_reviews(word_id,mode,result,...), vocab_updates, vocab_resets.
- reading_log(title,text_level,words,minutes,{main,detail,infer,context}_{ok,total},unknown_count,
  unknown_words,wpm,unknown_ratio,...).
- listening_log(source,source_level,minutes,main_pct,detail_pct,verbatim_pct,subtitle,note,...).
- speaking_log(topic,topic_key,minutes,fluency,pronunciation,vocabulary,note,...); level_tests.

`reference/error_codes.md` is the editable authoritative whitelist, originally 49 Spanish codes. Preserve all
code identifiers and area assignments; translating descriptions does not add/remove codes. G-SER-ESTAR is valid;
G-TENSE-PRESENT is invalid. User-added codes are allowed when present in the local table. Init never overwrites it.
Grammar/punctuation/cohesion/style key = code; vocab/collocation/preposition/spelling key = normalized wrong phrase.
Normalization: Unicode NFC + trim + lower; NEVER strip accents or use casefold. esta and está must differ.

## 5. Writing module

Track six dimensions plus recurring issues. Each session's errors_count equals all ERR failures on the same date
with source=writing, regardless of the independently configured Grammar level. Recount when errors arrive later.
Metrics: words, words/sentence, errors/100 words, weekly rates, sessions in last 7 days, consecutive writing days.
One WRITE/day is recommended: the protocol has no session ID and same-day sessions share error counts/issues.
Streak includes yesterday if today has no writing yet.

Focus order:
1. Open issues recurring in at least recurring_issue_sessions consecutive recent sessions.
2. Old ACTIVE/REOPENED errors associated with Writing.
3. Lowest mean dimension in the last five sessions.
4. Longest-neglected focus dimension.
5. Dimensions scoring >=good_score for good_streak_sessions consecutively: reduce time, exclude from broad focus.
Concrete old errors still require repair even when overall dimension scores are stable.

Choose exactly one task: <=10 min sentence repair; 11–25 min paragraph rewrite; >25 min develop an outline.
End with better/same/worse and continue/switch decision. Do not automatically focus grammar/vocabulary.
State (<350 words): current level/variety/date, last 3 sessions, last-5 means for all dimensions,
up to 5 open issues with codes and old errors, reduce-time and neglected dimensions, weekly errors/100 words
this vs previous week, mean sentence length, streak, ranked focus, time/task guide.
Eligibility: at least promote_window_sessions recent current-level sessions; mean of EVERY assessed dimension
>=promote_min_score and mean session errors/100 words <= current-level threshold. Do not fabricate missing scores.

## 6. Grammar and lexical error module

Pure lifecycle function takes history, today, config and optional practicing week; recompute after ingest/state/plan.
NEW: first fail. ACTIVE: >=active_after_fails. PRACTICING: selected in the active weekly plan; expires when the
week ends without further practice. FIXED requires both no fail for fixed_after_weeks_clean weeks and at least
fixed_min_passes qualifying passes after the last fail, separated by >=fixed_pass_spacing_days. Passes come from
PASS or grammar EXERCISE accuracy >=fixed_min_exercise_accuracy. A fail after FIXED becomes REOPENED and increments
reopened_count; replay chronological history to recover transitions even with backdated records.
Refresh reconciles derived passes from stored grammar EXERCISE records using the
existing exercise-hash/item-ID identity. Match exact item keys (uppercase code or
normalized phrase) against actual failures dated at or before the exercise, not
the cached first_seen value. Exercises retain their multi-item matching behavior;
standalone PASS still rejects ambiguous targets. Lexical codes do not match lexical
phrases merely because their error codes agree. Repair missing derived evidence
across levels without reimport; remove only obsolete exercise-owned passes, never
standalone PASS or receipts. Repeated refresh preserves pass IDs and unchanged
status history; spacing, clean weeks and latest-failure boundaries still apply.

Priority = fails_30d*w_fail_30d + fails_7d*w_fail_7d + bonus_reopened(if REOPENED)
+ bonus_severity2(if any severity 2 fail in 30d) - penalty_clean_14d(if no fail in 14d).
Exclude FIXED. Keep grammar-code and lexical-phrase rankings separate. Plan selects grammar.weekly_top_n grammar
items and at most five lexical items. Link Grammar/<level>/cards/<CODE>.md if present, otherwise ask tutor to draft.
Eligibility: ACTIVE/REOPENED count <=max_active_items and mean exercise accuracy >=min_exercise_accuracy for
consecutive_weeks. Require actual current-level exercises as evidence in each week; carry unresolved errors across levels.

## 7. Vocabulary module

Vocabulary state display lists have default and maximum 5 entries each (due/most-forgotten). Keep smaller configured limits; clamp larger legacy values with a Vietnamese warning. Display setting: limits.vocab_due. Word previews are at most 25 characters and meaning previews at most 35 characters. Stored words/glosses and complete scheduling queues/counts remain intact. Retrieve exact stored text before logging a review from a shortened preview. List/preview size is bounded independently of history; sparse lists, content and numeric counters can still vary output size. Verify 30/180/365-day histories and long Unicode input without relying on global state truncation.

recognize and use are independent Leitner tracks. New words start box 1, due after the first configured interval.
VTEST pass moves up one box (max 5); fail resets to box 1. Schedule by the resulting box's configured interval.
When ERR vocab/collocation correction matches a stored word, reset use to box 1 and due on the error date.
Replay events chronologically, preserving same-day input order; backdated input must not corrupt current boxes.

Review only words whose word_level <= current Vocabulary level. Store above-level words without scheduling.
The weekly new-word allowance limits plan suggestions, never storage. State: due counts by mode, up to 5 due
words/glosses, five most forgotten, box distributions, usable count (use box>=3) vs target. Keep Vietnamese glosses.
Eligibility: usable words >=promote_targets[current level], sustained each day of consecutive_weeks.

## 8. Reading module

The Reading prompt includes both READ and optional VOCAB formats; VOCAB uses origin=reading and supports optional grammar_info (article/gender for nouns). Unknown words are added only with actual meanings/examples.

Reading cadence: two tutor chats/week under the current reading.weekly_texts=2. Daily independent reading is self-study and does not add chats or completed assessed READ records. Daily Reading minute allocations are study budgets, not invitations to open another chat. Human and AI weekly plans must distinguish these concepts.



Each READ is one text. wpm=words/minutes; unknown_ratio=unknown_count/words; accuracy overall and separately
for main/detail/infer/context. Within ok_unknown_word_ratio is suitable, below too easy, above too hard.
Next target is lowest accuracy question type in the last five texts. Unknown words generate a Vietnamese reminder
to add VOCAB with meanings; never automatically add words without meanings.
State: last three texts, last-five type accuracy/mean pace/unknown ratio/fit, next question target.
Eligibility: promote_consecutive_texts consecutive current-level records with accuracy>=promote_min_accuracy
and unknown_ratio<=upper fit bound. Suggest early test if all have 100% accuracy and ratio<easy_unknown_ratio.

## 9. Listening and Speaking modules

Listening is a self-report journal: no generated audio/lessons. Group main_pct averages by subtitles for the last
28 days; show minutes last 7/28d, four-week minutes/comprehension trends by subtitle group, recent sources,
last listening date, and a gentle reminder after remind_after_days. Progress means understanding more with
fewer subtitles; never combine unlike subtitle conditions into a misleading score.
Eligibility: promote_consecutive_sessions consecutive sessions with main_pct>=promote_main_idea_min,
subtitle=none, source_level=current Listening level. Intervening subtitled attempts break the sequence.

Speaking: separate self-ratings for fluency/pronunciation/vocabulary. Normalize topics; compare first/latest
attempts on repeated topics, suggest the oldest unrepeated topic. State: minutes last 7/28d, last-four dimension
means, weakest dimension, repeat suggestion, comparisons. Eligibility: promote_window_sessions recent sessions
and all three dimension means>=promote_min_score. Do not infer pronunciation from text or perform speech recognition.

## 10. CLI, levels, backup, Excel

context <skill> writes progress/context-<skill>.md using fresh selected-skill state and current level/date/timezone/variety/skill settings. Bundle installed/custom skill prompt, common rules, full local error-code reference and required Writing rubric(s); omit exact documents already embedded. Do not rewrite custom source files, invent sessions or include DB/workbook/inbox/archive dumps. A matching pending progress/session.md takes precedence; otherwise select exactly one matching pending progress/sessions/*.md checkpoint. Checkpoints identify skill through the slash header or skill: metadata, status through status:, and long exercises through task_path: <project-relative .md/.txt file>. Skip saved checkpoints; refuse ambiguous/invalid pending metadata or unsafe paths. Include referenced task text in the same file. Validate nonempty required sources before state/publish; atomic UTF-8 output replaces only a generated file with its context marker. Preserve previous context on failure, source customizations, study logs, levels and ingestion receipts. Only the state has the compact word limit; a complete context bundle is larger because it includes references. This is a one-file manual-paste fallback, not a requirement that chat-first learners manage files. Regenerate for each new session; never use a stale package date as today.



run.bat is the common Windows entry and delegates to the existing project launcher. Invoke its quoted absolute path from any cwd; preserve argument quoting, project-root anchoring, interpreter discovery and exact exit status. Retain legacy entry points and direct absolute tracker.py launches. Missing config/local-project-package diagnostics are Vietnamese with a concrete run.bat command. Third-party dependency failures retain installation guidance. A relative python tracker.py with no such file in cwd fails inside Python before project code loads; that interpreter/shell diagnostic cannot be translated by this repository. Document this boundary and recommend the absolute run.bat command; do not change global PATH/shell configuration.



Commands (`python tracker.py <command>` or `.\run.cmd <command>`), all with Vietnamese --help:
- init, doctor, ingest, watch, status, state <skill|all>, plan, report YYYY-MM [--level A1..C1],
  check-level <skill>, promote <skill> --test-passed, demote <skill>, export, backup.
- watch waits >=3 quiet seconds after an inbox change; Ctrl+C stops safely. Serialize concurrent commands.
- doctor checks configuration, dependencies, DB integrity/openability, directory completeness and write access.
- check-level explains every criterion and actual numbers, never automatically promotes.
- promote requires --test-passed AND interactive y; demote requires y. Preserve config, level_history and old-level
  data. User confirmation of passing is authoritative even if statistical evidence is incomplete. C1 is the ceiling.
- Recover a pending level change if DB committed before config; do not overwrite concurrent manual changes blindly.
- SQLite backup API, one daily pre-ingest backup; explicit backup refreshes that day's copy. Keep 14 daily copies
  by default, prune only generated backup filenames, never arbitrary user files.
- Excel is export-only. Export per Skill/Level, filtering recorded level. Locked workbook: print Vietnamese recovery
  instructions, skip export, keep successful ingestion. Use atomic files and keep library temp writes under root.
  Preserve Unicode; neutralize formula-like text and XML-invalid controls only in Excel, retaining original DB text.
- Corrupt/unopenable DB: stop with Vietnamese restoration instructions, preserve damaged DB and inbox.

## 11. Plans and reports

Weekly plan: at most about one page. Rank skills by lowest level first, then recent skill-specific evidence;
do not allocate equal time. Daily Writing minimum always applies. List ranked skill minutes, Writing focus/reduced
effort, grammar priorities/fail counts/status/cards, due vocabulary/top five lexical errors, Reading count/question
target, Listening/Speaking minute goals, seven-day schedule and short checklist. At A1–A2 emphasize Spanish
agreement, ser/estar, conjugation, pronoun omission, por/para, ¿ ¡. Selecting errors marks PRACTICING.
Sunday plans the next week; otherwise plan the current Monday-based week.
Generate Vietnamese `progress/plan-YYYY-Www.md` for the learner and compact English `plan-YYYY-Www-ai.md` for the tutor.

Monthly `report-YYYY-MM.md` stays Vietnamese, about one page, comparing with the preceding month:
- Writing: six means, errors/100 words, words, sentence length, new/resolved recurring issues.
- Grammar: newly FIXED/opened/REOPENED items, top five repeats this/previous month, old errors no longer recurring.
- Vocabulary: new/usable words, retention after 7/30 days (pass rate after actual same-mode gaps >=7/30 days).
- Reading: text count, per-question accuracy, wpm and unknown ratio.
- Listening/Speaking: minutes, self-ratings/comprehension by subtitle group, explicit changes/trends.
- Overall: each skill level and test eligibility. Support --level filtering by recorded skill level, preserving history.
Default report includes all levels; no-data metrics say so rather than implying zero performance.
The overview intentionally uses current configured skill levels, including for eligibility, as documented in the README.
Label these levels with the report-generation date and label eligibility as using current levels with evidence only
through the earlier of today and month-end. This overview is not a historical level snapshot and may change after
promotion/demotion. --level filters event metrics only and does
not replace any of the six independent configured levels or filter eligibility evidence.

## 12. Tutor prompts and Spanish specifics

Each prompt is standalone English instructions containing role, state-based focus selection, its own assessment
rubric/procedure, correction rules, and exact final inbox-line format. `common_rules.md` covers shared constraints.
Writing prompt includes all six assistant behaviors, concrete 1–4 anchors for each dimension, plus Spanish notes.
Listening/Speaking prompts remain short and journal-only; optional Listening summary feedback is allowed.
Prompts require Vietnamese explanations, Spanish examples within current level, no English teaching intermediary,
valid local error codes, 3–5 key errors, preserved intent, gentle repeated-error reminders and end-session verdict.

Spanish priorities: noun gender/article/adjective agreement; ser/estar; person conjugation and subject omission;
pretérito/imperfecto and subjuntivo from B1; por/para/fixed prepositions/object pronouns/gustar; accents/ñ/¿ ¡;
tú/usted and regional vosotros/ustedes. Respect es-419/es-ES; valid variants are not errors.
Nouns should include article/gender (el problema (m), la mano (f)); missing information warns, not rejects.
grammar_info examples: poder, puedo (o>ue); tener, tengo; gustar + a + person; levantarse.
S-ACCENT belongs to vocabulary/notes rather than grammar; PU-INVERTED severity 1; Spanish weekdays/months/
languages/nationalities are lowercase (PU-CAPITAL). See both English Writing rubric files for all anchors.

## 13. Verification and delivery

Original milestones are complete; maintain their acceptance behaviors:
M1 init twice, parsing/validation/archive/dedup/rollback; M2 NEW/ACTIVE/FIXED/REOPENED and insufficient-pass cases;
M3 eight-session Writing state <350 words with correct focus order; M4 independent Leitner/reset/Reading accuracy;
M5 plan/levels/backup/watch/Excel lock safety; M6 complete prompts/rubrics and beginner README.
Tests use temporary DBs/directories, never learner data. Cover valid G-SER-ESTAR vs invalid G-TENSE-PRESENT,
code-based grouping despite different wrong sentences, NFC/case grouping without accent stripping,
noun warnings without rejection, exact default levels/targets, Vietnamese/Spanish Unicode DB/Excel roundtrip,
and path-write auditing across full workflows. Time functions accept today; include all tags and malformed fixtures.

For code changes, reproduce meaningful regressions, implement the smallest complete fix, run pytest and inspect
results. Documentation-only work needs consistency/reference checks. Report briefly in Vietnamese: changes,
commands, actual tests/results, material design decisions and genuine unanswered questions. Historical test counts
are not proof for later edits. Record limitations honestly: separate clean Windows/Python 3.10 installation remains
unverified; printed Markdown page count depends on viewer/font. Never claim to have tested an unrun scenario.
