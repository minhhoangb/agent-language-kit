# Deutsch Tracker — implementation specification

This English specification is the current coding-agent reference. The original
Vietnamese document is preserved in `docs/archive/spec-original.vi.md` for history.
User decisions on 2026-11-28: **4 clean weeks**, separable verbs written **an/rufen**,
AI-facing text in English, human-facing text in Vietnamese. These supersede the
original 5-week default, embedded-pipe example and Vietnamese AI-prompt requirement.

## 0. Purpose and scope
Build an offline Python CLI for a Vietnamese student learning German. The learner
cannot code: provide simple setup, step-by-step English README and useful
Vietnamese errors. Minimum daily practice is only three Writing sentences.
Project root: `D:/Language/Germany`. Do not read/write sibling language projects
unless a later explicit user request authorizes cross-project work. Each project
has its own DB, inbox, config, codes and backups. Preserve existing folders/files.

A separate chat AI corrects work, applies rubrics and creates teaching material.
The learner pastes structured results into inbox.txt. Python makes no AI/API calls;
it stores, counts, schedules, summarizes and exports. SQLite is authoritative;
Excel is a read/filter export, never an input. AI uses compact state, not the full DB.

## 1. Language and output audiences

Learner goals are agent-managed Markdown, defined in [the goal protocol](../docs/learning-goals.md): `progress/goals.md` is a short English destination brief; topic details and preserved sources are read on demand. Goals do not establish current levels, create study results, modify thresholds or integrate automatically with CLI context/plans/reports. See `reference/goals-template.md`. Existing assessment and level-confirmation rules remain authoritative.

- English: AGENTS.md, current specification, technical implementation plan, tutoring
  prompts, rubrics, error-code descriptions, generated state.md and plan-*-ai.md.
- README files use English (user decision, 2026-12-04).
- Vietnamese: user conversation, CLI help/errors/status, human weekly plans,
  monthly reports and level-history reports. Teaching explanations are Vietnamese;
  examples are German within the current skill level, de-DE. No English intermediary.
- New AI-authored ISSUE descriptions/tracking notes use concise English. Preserve
  original learner content, meanings, quotes, names and exact existing issue text.
  Do not translate DB/inbox/archive/history merely to apply this policy.
- `docs/progress.md` is a human verification log; archived .vi.md files are history.

## 2. Architecture and constraints
Python 3.10+, Windows 10/11. Use pathlib, UTF-8, sqlite3 and the standard library.
Only external libraries: PyYAML, openpyxl; pytest for tests. No ORM/framework/GUI.
Shared infrastructure: config, DB, inbox, CLI, Excel. Each skill independently
implements ingest(rows), state(), plan_items(), eligibility(); do not share a
generic assessment/priority formula. Six separate current levels, A1–C1.
Business thresholds, weights and intervals belong in config. Time-dependent
business functions receive today. States <350 words; human plans/reports about
one page. Keep code readable with short Vietnamese comments where useful to users.

## 3. Files and folders
Preserve `{Skill}/{Level}/`: Grammar, Listening, Reading, Speaking, Vocabulary,
Writing; each has A1/A2/B1/B2/C1. Leave existing loose A1..C1 folders untouched.

Root: tracker.py (thin entry), config.yaml, inbox.txt, README.md, AGENTS.md,
requirements.txt, run.cmd/run.ps1, install.cmd. Package lang_tracker contains
cli/config/db/inbox/utils/export_excel/reports/levels/backup/materials and modules.
Data: tracker.db, inbox_archive/YYYY-MM-DD.txt, inbox_errors.txt, backups/.
Reference: error_codes.md, rubrics/writing.md and writing_german.md.
Prompts: common_rules plus writing/grammar/vocabulary/reading/listening/speaking.
Progress: plan-YYYY-Www.md (Vietnamese), plan-YYYY-Www-ai.md (English),
report-YYYY-MM.md and level-history.md (Vietnamese). Tests have per-module files
and tests/fixtures/all_tags.txt. Test artifacts stay under the project root.

Write state.md only at the skill's current level. Export tracking.xlsx for every
level with data, filtered by recorded level. Never alter unknown learner files,
cards or old-level states. init creates missing content only, never overwrites.

## 4. Configuration
Canonical shipped defaults: `lang_tracker/resources/defaults.yaml` plus operational
defaults in config.defaults(root). init writes the merged defaults to config.yaml.
Missing/invalid safe values warn in Vietnamese and fall back; unsafe root/YAML
errors stop with guidance. root must match the project containing tracker.py.
language german; variety de-DE; timezone Asia/Ho_Chi_Minh; ISO weeks start Monday.
All six levels default A1; daily budget 60min; minimum Writing 3 sentences.

| Skill | Default thresholds |
|---|---|
| Grammar | ACTIVE after 2 fails; FIXED after 4 clean weeks AND 2 passes ≥7d apart; exercise pass ≥.9; priority weights fails30d=2, fails7d=3, reopened=5, severity2=2, clean14d penalty=3; weekly grammar top3, lexical top5; promotion ≤5 active/reopened, exercise accuracy ≥.8 for 3 consecutive weeks |
| Vocabulary | Leitner days [1,3,7,14,30]; max10 new/week; usable use-box≥3; targets A1=150,A2=350,B1=700,B2=1200 held 3 weeks |
| Reading | Suitable unknown ratio [.02,.05]; promotion accuracy≥.8 for 3 consecutive texts with unknown ratio≤.05; early hint if all 3 are 100% and <.02 unknown; 2 Reading chats/week; daily independent reading is not a chat |
| Writing | Six dimensions grammar/vocabulary/naturalness/clarity/logic/cohesion, scores1–4; stable ≥3 for3 sessions; recurring issue in latest2 sessions; promotion all assessed dimension means≥3 over5 sessions and mean errors/100w≤A1:15,A2:12,B1:8,B2:5 |
| Listening | Promotion main idea≥70%, subtitle=none, matching source level, 3 consecutive sessions |
| Speaking | Promotion all three mean scores≥3 in latest4 sessions |

Reject zero/invalid windows, nonfinite numbers and malformed ratio/interval lists.
Use safe defaults with warnings. C1 has no next level. Operational defaults include
14 daily backups, watch quiet3s/poll1s, max state349 words, max report600 words,
recent averages5/display3, week7d/month28d, Listening inactivity warning>3d.

## 5. Database
SQLite, PRAGMA foreign_keys=ON and PRAGMA user_version migrations. Inbox tables
record id, date ISO, current skill level at ingestion, unique line_hash, created_at.
Keep source text/audio levels separately from recorded learner levels.
Tables: errors, error_items, exercises, writing_sessions, writing_issues,
issue_events, vocab_bank, vocab_reviews, reading_log, listening_log, speaking_log,
level_tests, level_history, meta, inbox_records and error_state_history.
Use DB transactions for writes. Never discard old data during schema changes. Schema 2 transactionally adds/backfills writing_issues.issue_code from existing row IDs, with a unique index and an allocation trigger for new issues. Preserve existing IDs, event content, hashes and recovery receipts. Never delete/rebuild the issue registry.

## 6. Inbox syntax and ingestion
One record/line; case-insensitive tag; trim around |. Ignore blank/# lines.
Every generated inbox block must start with @date YYYY-MM-DD for the actual session date. Use configured local today unless the learner specifies another session date; never reuse stale state dates. If the actual date is unavailable, ask before generating records. The directive applies to following records. Legacy records without a preceding directive still use the existing fallback date, but ingestion prints a Vietnamese warning naming the effective date (once per fallback date per invocation). Empty/comment-only input does not warn; malformed directives remain blocking errors. Recovery retains original dates/hashes and deduplicates committed records; new undated appended records also warn. Content cannot contain
|: use /, including an/rufen. Optional trailing fields can be omitted; leave an
inner optional field empty. Accept BOM/CRLF using utf-8-sig. Full tag formats:

```text
ERR | area | code | wrong | correct | sentence | severity | source
PASS | code_or_wrong | source
WRITE | words | sentences | minutes | scores | focus | verdict | level_note
ISSUE | dimension | text | status
ISSUE | W-017 | resolved
VOCAB | word | pos | meaning_vi | example | word_level | origin | grammar_info
VTEST | word | mode | result
READ | title | level | words | minutes | main=2/2,detail=1/2,infer=0/1,context=1/1 | unknown_words
EXERCISE | module | code_or_topic | correct | total
LISTEN | source | minutes | level | main_pct | detail_pct | verbatim_pct | subtitle | note
SPEAK | topic | minutes | fluency | pronunciation | vocabulary | note
TEST | skill | level | result | note
```

ERR area: grammar/vocab/collocation/preposition/spelling/punctuation/cohesion/style.
severity 1/2 (2 impairs meaning); source writing(default)/exercise. PASS source
defaults exercise and must identify a prior error unambiguously. WRITE scores are
dimension=integer pairs; omit unassessed dimensions. verdict better/same/worse.
ISSUE open/resolved. VOCAB word_level A1..C1; origin reading/writing/listening/
speaking/other; grammar_info optional. VTEST recognize/use, pass/fail. READ question
counts are nonnegative correct≤positive total; unknown_words comma-separated.
LISTEN percentages0–100, subtitle none/en/vi. SPEAK scores integers1–4. TEST skill
is one of six skills, result pass/fail; recording a TEST never changes levels.

Validate fields/types/codes/dates. Unknown German codes (e.g. G-TENSE-PRESENT)
are rejected; G-CASE-DAT is valid. An invalid @date blocks following records until
a valid date directive. Persist valid rows in one transaction; DB failure rolls
back the whole batch and preserves inbox. Reject invalid rows individually with
Vietnamese line-numbered errors, keep them in inbox and inbox_errors.txt.
Deduplicate by effective date+line content hash; report added/invalid/duplicate
counts. Archive successful/duplicate rows with original effective dates before
removal. Persist pending commit/cleanup receipts so a failed archive followed by
next-day retry cannot duplicate undated rows. If inbox changes during ingestion,
preserve newer bytes and re-arm watch. Atomic important writes and project locks.

## 7. Grammar and lexical error tracking
Group errors by (area,key): code for grammar/punctuation/cohesion/style, normalized
wrong phrase for vocab/collocation/preposition/spelling. Keep individual fail/pass
events, total fails, first/last dates, display examples, initial level, reopen count.
Normalize NFC, trim, lower; never strip marks or casefold. uber≠über, Straße≠Strasse.
Same grammar code with different wrong sentences remains one item.

NEW after first fail, ACTIVE after threshold; PRACTICING when chosen in this week's
plan; recalculate after week change. FIXED needs both clean interval and spaced
passes after latest fail. A fail after FIXED becomes REOPENED. Pure lifecycle
replays events against explicit today. Recalculate after ingest/state/plan.
EXERCISE above configured accuracy contributes a pass; do not double-count a
separate PASS for that same attempt. Missing/ambiguous PASS targets are rejected.
Refresh reconciles exercise-derived pass evidence by the exercise's stable hash
against failures dated at or before that exercise, across levels. Backdated ERR
imports therefore recover missing evidence without reimporting exercises. Reuse
the same matching/ambiguity rules; retract only derived evidence if a recovered
failure makes its target ambiguous. Preserve explicit PASS rows and ingestion
receipts. Repeated refresh must not duplicate passes or unchanged status history;
the lifecycle still enforces latest-failure boundaries, spacing and clean weeks.

Priority = fails30d*w30 + fails7d*w7 + reopened bonus + recent severity2 bonus
− clean14d penalty. Exclude FIXED; maintain separate grammar and lexical rankings.
Plan uses grammar top3 and lexical top5 by default; show card path when present,
otherwise request AI drafting. Active/reopened problems carry across level changes.
Promotion uses actual weekly exercise evidence; empty weeks are insufficient.

## 8. Writing
Track sessions and six independent scores, nullable when unassessed. ISSUE identity
uses a stable, unique issue_code such as W-017 from state for updates; dimension+normalized text remains the legacy matching key. Unknown codes stay in inbox. Track first/last/times/status and raw event history. Codes are project-local and survive refresh, backdating, reopen and level changes.
errors_count counts same-date ERR source=writing, regardless of current Grammar
level. Compute words, words/sentence, errors/100 words, sessions7d and daily streak.
Priority: recurring open recent issues, active/reopened Writing-related old errors,
lowest recent dimension, longest-neglected dimension. Reduce effort for stable
dimensions. Choose one time-appropriate exercise, never default daily to grammar.
State includes latest3 sessions, means5 across6 dimensions, max5 open issues and
old errors, reduced/neglected dimensions, this/last-week error rates, sentence
length, streak, ordered priorities and exercise/time options. AI chooses final task.
End each session by assessing improvement and deciding next-session continuation.
Use general rubric plus German-specific notes. No double-counting one error.

## 9. Vocabulary, Reading, Listening, Speaking

Vocabulary state display lists have default and maximum 5 entries each (due/most-forgotten). Keep smaller configured limits; clamp larger legacy values with a Vietnamese warning. Display setting: vocabulary.due_top_n and vocabulary.forgotten_top_n. Word previews are at most 25 characters and meaning previews at most 35 characters. German also keeps its existing 3-word/4-word preview bounds. Stored words/glosses and complete scheduling queues/counts remain intact. Retrieve exact stored text before logging a review from a shortened preview. List/preview size is bounded independently of history; sparse lists, content and numeric counters can still vary output size. Verify 30/180/365-day histories and long Unicode input without relying on global state truncation.
Vocabulary: normalized unique words plus original display, POS, Vietnamese meaning,
example, word level, origin, grammar_info. Warn but accept nouns lacking article/
grammar_info. Recognize/use have independent boxes1..5 and due dates; new words
start1 and due tomorrow. Pass moves up (max5), fail resets1; intervals in config.
If ERR vocab/collocation correct matches a bank word, reset use to1 due that date.
Refresh reconciles qualifying fail events on or after the earliest word addition
and through today, including ERR imported before its backdated VOCAB. Each source
ERR produces at most one implicit `:writing-reset` review; PASS does not reset.
Replay by study date, then source inbox receipt ID for same-day events, so delayed
resets retain their position relative to real VTEST attempts. Legacy reviews
without receipts fall back to review ID; missing same-day provenance cannot be
reconstructed. Historical snapshots exclude events before addition or after the
cutoff. Implicit resets remain distinct from real VTEST attempts in retention.
Store above-level words but do not schedule them; cap weekly new-word selection.
State: due counts separately, max5 due words/meanings, top5 forgotten, box counts,
usable words versus target. Historical eligibility must use review history.

Recover the earliest `added_date` from accepted VOCAB receipts and the stored addition date, independently of description updates. Descriptions (including display spelling and grammar_info) follow study date, then receipt ID for same-day corrections; cutoff plans/eligibility use the last description at or before that date. Refresh repairs existing aggregates from receipts and replays recognize/use histories independently. Monthly new-word counts use `added_date`, while the bank's original `date`, level, ID and source hash retain import provenance. No schema change is required. Legacy words without VOCAB receipts retain stored metadata/date as fallback; missing descriptions, actual dates or rejected reviews cannot be reconstructed without their original records. Retry retained reviews after recovering the earlier VOCAB.

Reading cadence: two tutor chats/week under the current reading.weekly_texts=2. Daily independent reading is self-study and does not add chats or completed assessed READ records. Daily Reading minute allocations are study budgets, not invitations to open another chat. Human and AI weekly plans must distinguish these concepts.

Reading: retain title/source level, words/minutes, correct/total by main/detail/
infer/context, unknown list/count, wpm and unknown ratio. Compute overall and
per-type accuracy; weakest type in latest5 is next focus. State shows latest3,
means and suitability. Remind learner to add unknown words with VOCAB; never
auto-add words lacking meanings. Promotion uses consecutive matching-level texts.

Listening: self-report source, minutes, source level, three percentages, subtitles,
notes. State: minutes7/28d, mean main% by subtitles, four-week trend, recent sources,
last date and inactivity reminder. Consecutive promotion sequence is interrupted
by subtitles/mismatched level/insufficient comprehension. No generated lessons.

Speaking: self-report topic/minutes/three scores/notes. Normalize topic identity;
compare first versus latest attempt. State: minutes7/28d, means4, weakest dimension,
oldest never-repeated topic and repeat comparisons. No audio grading.

## 10. CLI

context <skill> writes progress/context-<skill>.md using fresh selected-skill state and current level/date/timezone/variety/skill settings. Bundle installed/custom skill prompt, common rules, full local error-code reference and required Writing rubric(s); omit exact documents already embedded. Do not rewrite custom source files, invent sessions or include DB/workbook/inbox/archive dumps. A matching pending progress/session.md takes precedence; otherwise select exactly one matching pending progress/sessions/*.md checkpoint. Checkpoints identify skill through the slash header or skill: metadata, status through status:, and long exercises through task_path: <project-relative .md/.txt file>. Skip saved checkpoints; refuse ambiguous/invalid pending metadata or unsafe paths. Include referenced task text in the same file. Validate nonempty required sources before state/publish; atomic UTF-8 output replaces only a generated file with its context marker. Preserve previous context on failure, source customizations, study logs, levels and ingestion receipts. Only the state has the compact word limit; a complete context bundle is larger because it includes references. This is a one-file manual-paste fallback, not a requirement that chat-first learners manage files. Regenerate for each new session; never use a stale package date as today.



run.bat is the common Windows entry and delegates to the existing project launcher. Invoke its quoted absolute path from any cwd; preserve argument quoting, project-root anchoring, interpreter discovery and exact exit status. Retain legacy entry points and direct absolute tracker.py launches. Missing config/local-project-package diagnostics are Vietnamese with a concrete run.bat command. Third-party dependency failures retain installation guidance. A relative python tracker.py with no such file in cwd fails inside Python before project code loads; that interpreter/shell diagnostic cannot be translated by this repository. Document this boundary and recommend the absolute run.bat command; do not change global PATH/shell configuration.


`python tracker.py <command>`, Vietnamese --help for every command. run.cmd is a
Windows convenience launcher when Store aliases fail.
init, doctor, ingest, watch (Ctrl+C), status, state <skill|all>, plan,
report YYYY-MM, check-level <skill>, promote <skill> --test-passed,
demote <skill>, export, backup.
Promote requires the flag and interactive y/n; demote requires y/n. Change config,
record history, ensure new folder and regenerate its state; preserve all old data.
Recover interrupted config/DB level changes. Eligibility suggests testing only;
actual confirmed test completion may override insufficient tracked practice.

## 11. Plans, reports, backups
Plan: weakest level first, then recent skill-specific evidence. Allocate more
time to weaker skills, not equal shares. Keep daily Writing minimum. Include
Writing priorities/reduction, grammar card paths, vocabulary reviews/errors,
Reading target, self-report listening/speaking minutes, seven-day schedule and
short checklist. Mark selected errors PRACTICING. Generate Vietnamese human view
and English AI companion from the same computed choices, not a second scoring pass.

Monthly report compares previous month with skill-specific metrics: Writing six
means/error rate/words/sentence length/new and resolved issues; Grammar fixed/new/
reopened counts, top5 repeats and old nonrecurring errors; Vocabulary new/usable,
retention after≥7/30d; Reading count/per-type accuracy/wpm/unknown ratio;
Listening/Speaking minutes/scores/trends; historical levels and eligibility.
Use historical cutoffs rather than today's mutable status.
Daily backup via SQLite backup API on ingest; manual backup command too. Keep14
daily snapshots, validate integrity. Corrupt DB stops with recovery guidance.
Locked Excel skips export with a Vietnamese close-and-export message, preserving DB.

## 12. AI materials
Seven complete English prompts. Each defines role, state-based focus, its own
rubric/rules and valid inbox output in a final code block. Vietnamese teaching,
level-appropriate German, de-DE, no invented codes, max3–5 important errors.
Writing includes both full rubrics and all six assistant behaviors. Grammar cards
for the learner use Vietnamese. Listening/Speaking prompts remain short journals.
Embed allowed codes in relevant prompts; preserve user-added codes on init.

## 13. Verification and milestones
Original M1–M6 are implemented; do not restart them. For changes: meaningful
regression first, actual test run, minimal implementation, full suite and relevant
sample CLI. Vietnamese progress/results state work, commands, evidence, material
decisions and unresolved questions. Tests use temporary DBs, never learner data.
Required coverage: init twice; valid/invalid/duplicate inbox; DB rollback; archive
failure/day-change retry; lifecycle and spaced passes; eight-session Writing
priorities/state length; Leitner/reset; per-type reading; Unicode files/DB/Excel;
promotion confirmations; locked Excel; backup retention; write confinement; watch
debounce and concurrent saves; invalid config; English AI versus Vietnamese human
outputs while preserving original learner data. Verify current output, not old counts.
