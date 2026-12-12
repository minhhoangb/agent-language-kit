# English Tracker — getting started

This tool saves learning results on your computer. It does not call AI and does not need a network connection to run. With an AI agent that has workspace access, you only chat and complete exercises; the agent reads context, runs commands, and saves results in the background. SQLite at `data/english.db` is authoritative. Excel is for viewing and filtering only.

## New learners: get assessed before starting

Ask the AI to assess your English first, then agree on starting levels and a study plan. The AI asks about your goals and experience, offers one short task at a time, and assesses all six skills separately. It must not infer all six levels from one writing sample. The A1/A2 levels in `config.yaml` are setup values, not your assessed ability.

Skills without evidence remain unassessed. Listening/Speaking are self-reported journals; text answers do not establish listening or pronunciation ability. AI placement is a learning estimate. For a new profile without history, the agent explains the estimate and sets initial levels only with your agreement. Existing profiles retain their history and use the confirmed level-change process.

See the [shared onboarding guide](../README.md). The agent handles path configuration, environment checks, and saving real results. The command and copying instructions below are for technical use or chats without workspace access; you do not need to perform them during agent-managed lessons. Never import documentation examples as study results.

## Your English goals

Tell the agent your desired level, practical uses or priorities, or send a readable document and say “This is my English goal.” No special format is required. The agent preserves the source and saves a short English brief at `progress/goals.md`, with exact criteria in topic files read only when needed. Long documents are not loaded every lesson. These personal files stay outside Git under `progress/`.

The [goal template](reference/goals-template.md) and [agent protocol](../docs/learning-goals.md) describe the format. Goals are separate from assessed levels; they do not change config or promotion rules. The agent reads the brief alongside skill context; CLI bundles, plans and reports do not automatically include it.

## Language conventions

- **English documentation and AI context:** this README, `prompts/*.md`, `reference/error_codes.md`, `reference/rubrics/writing.md`, every `state.md`, and `progress/plan-YYYY-Www-ai.md`. AI context is concise to reduce the amount of text to paste.
- **Vietnamese tutoring and user output:** CLI help/messages, status/check-level results, `plan-YYYY-Www.md`, and monthly reports. Although prompts are written in English, the AI must still teach, explain, and respond to you in Vietnamese.
- **Preserve study data:** English work, Vietnamese `meaning_vi` glosses, error codes, dates, scores, and your original entries. New AI-authored ISSUE descriptions and notes use English. To update an existing ISSUE, use its stable code from Writing state; legacy updates by text must match the original description exactly.

You do not need to translate prompts or state yourself. In the manual fallback, paste them as supplied. Skill names, error codes, and technical column names retain their exact spelling so the program can recognize them.

## Asking Codex to maintain the project

Open `D:\Language\English` as the Codex project. [AGENTS.md](AGENTS.md) contains concise coding-agent instructions; [CODEX_SPEC_english_tracker.md](CODEX_SPEC_english_tracker.md) is the English specification updated to match the current project. These files are for development agents; you do not need to paste them into your tutoring chat. For lessons, use the skill context bundle described below; the separate prompt/state files remain available for reference.

## Running from another directory

Use the full path to the English project's `run.bat` in PowerShell; you do not need to change directories first:

```powershell
& "D:\Language\English\run.bat" --help
& "D:\Language\English\run.bat" state writing
```

Inside the project directory, use `.\run.bat doctor`. If you move the project, update the path in the command. `run.bat` delegates to `tracker.cmd`, preserving interpreter discovery, arguments, and exit status; the old launcher still works. When moving to another computer, copy the entire project directory, including the Python package and launchers.

If you run `python tracker.py` where tracker.py does not exist, Python fails before tracker code loads; that message comes from Python and may be in English. Use the absolute run.bat path above to avoid this. Do not change PATH or reinstall Python to fix a working-directory error. Once the tracker loads, missing configuration/local-package messages are in Vietnamese and include a concrete run.bat command.

When `--config` selects another dataset, use an absolute configuration path so changing directories does not change where the file is found.

## One context file per skill

With workspace access, the AI creates/reads context and saves results itself; you only chat, complete exercises, and supply self-reported facts. Without file access, generate a bundle before the lesson and paste the contents of just one file:

```powershell
.\run.bat context writing
```

The output is `progress/context-writing.md`. Replace writing with grammar, vocabulary, reading, listening, or speaking for another skill. Each run refreshes state for the current skill/level and combines the installed prompt, common rules, error codes, required Writing rubric when applicable, skill configuration, and current date/timezone. Documents already embedded verbatim are not inserted again. You do not need to paste separate prompt/state/rubric files.

The bundle includes the matching skill's pending checkpoint and any long task saved through `task_path`; it does not mix sessions or resume a `saved` session. Missing/empty required documents, ambiguous checkpoints, or paths outside the project produce an error and preserve the old bundle. User-owned files with the same name are not overwritten. Bundling does not ingest the inbox, grade work, or change levels. Regenerate before a new session to keep the date/state current; if the learner specifies another date, use that session date in `@date`.

## 1. First-time setup

Python and dependencies are already installed on this computer, and the project is at `D:\Language\English`. You can proceed to section 2.

On a new Windows 10/11 computer:

1. Install Python 3.10 or later from python.org. Enable the option to add Python to PATH if offered.
2. Copy the entire English directory, including english_tracker and requirements.txt.
3. Open English in File Explorer, click the address bar, type `powershell`, and press Enter. The terminal opens in that directory.
4. Run each line, pressing Enter after each:

```powershell
python --version
python -m pip install -r requirements.txt
python tracker.py init
python tracker.py doctor
```

Installing dependencies requires a network connection initially; daily tracker use does not. If `python` fails, try `py -3` instead in every command. On this computer, the actual interpreter is:

```powershell
& "$env:USERPROFILE\AppData\Local\Python\pythoncore-3.14-64\python.exe" tracker.py doctor
```

You can also use `tracker.cmd`, which discovers Python automatically:

```powershell
.\tracker.cmd doctor
.\tracker.cmd state writing
```

If you move the project, change `root` in config.yaml to the new English directory, keeping quotes and using forward slashes, for example `root: "E:/English"`. Do not edit root just to change levels; use promote/demote. The init command preserves existing files and creates any missing directories among the 30 skill/level combinations.

Plain `init` selects the program directory, independently of your working directory. If its local `config.yaml` points to another root after a copy, initialization stops before creating files or opening a DB; it never rewrites the configuration. `init --root PATH` selects that directory and its own `config.yaml`, taking precedence over `--config`, with the same root check. External configurations and datasets remain supported: an explicitly supplied `--config PATH init` intentionally selects that configuration's `root`, or its parent directory if the configuration is missing. This explicit selection also works when PATH is the default config path. A relative `root` is resolved against the configuration's directory. After copying a project, update its `root` before recording results; other commands still use the configured dataset.

## 2. A Writing session from start to finish

1. Open PowerShell in the English directory and create the session bundle:

```powershell
.\run.bat context writing
```

2. In the manual fallback, paste only `progress/context-writing.md` into the chat. It already includes state, the prompt/common rules, error codes, and `reference/rubrics/writing.md`, which is required before scoring. The summary table in the prompt does not replace the full rubric. With workspace access, the AI reads the bundle itself. If the rubric is unavailable, continue practice without scores. Empty state is normal at first. Do not paste the database or Excel. Separate files can still be combined when needed for reference.
3. State your available time, for example “I have 20 minutes.” Complete the exercise and revise with the AI's guidance.
4. In the manual fallback, the AI returns a final block of result lines. Copy only the contents inside the code block, append them to inbox.txt in Notepad, and save as UTF-8 (Ctrl+S). The following is an illustration only; use actual session results:

```text
@date YYYY-MM-DD
ERR | grammar | G-SVA | he go | he goes | He go home. | 1 | writing
WRITE | 100 | 6 | 20 | grammar=2,vocabulary=3,naturalness=2,clarity=3,logic=2,cohesion=2 | logic | better | supporting reasons still missing
ISSUE | logic | missing reasons supporting the main idea | open
```

5. Run:

```powershell
python tracker.py ingest
python tracker.py status
python tracker.py state writing
```

6. Check added/error/duplicate counts. Successful lines are stored in the DB and archived before removal from the inbox. Invalid lines remain for correction; reasons appear in data/inbox_errors.txt. Regenerate the context bundle before the next session. You can open Writing/A2/tracking.xlsx to filter the data.

For another skill, replace writing with grammar, vocabulary, reading, listening, or speaking and use the corresponding prompt. Listening and Speaking are self-reported journals; the script does not listen, recognize speech, or grade automatically.

## 3. Common commands

Use lowercase skill names: grammar, vocabulary, reading, writing, listening, speaking.

| Command | When to use it |
|---|---|
| `python tracker.py init` | Create missing structure/files without overwriting existing files |
| `python tracker.py doctor` | Check configuration, DB, dependencies, directories, and write access |
| `python tracker.py ingest` | After appending and saving the inbox |
| `python tracker.py watch` | Keep the window open; ingest after 3 seconds without inbox changes; Ctrl+C stops it |
| `python tracker.py status` | View levels, streak, outstanding errors, and due vocabulary |
| `python tracker.py state vocabulary` | Generate/print the skill's state at its current level |
| `.\run.bat context writing` | Create one Writing context file; substitute the required skill |
| `python tracker.py state all` | Generate all six states, each under 350 words |
| `python tracker.py plan` | Create a Vietnamese learner plan and an English -ai.md copy for the AI; Sundays target next week |
| `python tracker.py report 2026-11` | Compare that month with the previous month |
| `python tracker.py report 2026-11 --level A2` | Report only records at A2 |
| `python tracker.py check-level reading` | Show each eligibility condition without changing levels |
| `python tracker.py promote reading --test-passed` | After passing a test, enter y to advance one level or n to cancel |
| `python tracker.py demote reading` | Enter y to drop one level if the current level is too difficult |
| `python tracker.py export` | Regenerate Excel for every level with data |
| `python tracker.py backup` | Back up SQLite, retaining 14 daily copies |
| `python tracker.py ingest --help` | View help for a command |

Generated files: English state at `{Skill}/{Level}/state.md`; Excel in each level with data; plans/reports/level history in progress. Read the Vietnamese `plan-YYYY-Www.md`. The English `plan-YYYY-Www-ai.md` is optional context for discussing the weekly plan separately; do not paste it into every lesson using a context bundle. User-added files are preserved. Program-generated files (state, Excel, both copies of a given week's plan, and a given month's report) are replaced when the corresponding command runs.

To use another configuration, place `--config` before the command:

```powershell
python tracker.py --config "E:/English/config.yaml" status
python tracker.py init --root "E:/English"
```

Initializing another root creates data/documents only; it does not copy the program. To use another computer, copy the package and tracker.py too.

## 4. Inbox format

Use one record per line, with fields separated by ` | `. Replace literal content pipes with `/`. Blank lines and lines starting with `#` are ignored. Do not paste the code block's triple backticks. Every session block must start with `@date YYYY-MM-DD` for the actual study date. Use the configured local date for today's session unless you specify another date; never treat an old state date as today. Legacy undated records still use the default date, but ingestion prints a Vietnamese warning naming that date. Recovery preserves original dates and avoids duplicate imports.

To import an older session, put its date before its records. The date remains effective until the next directive. If invalid records from an older session remain, add today's `@date` before appending new records. The script retains only date directives needed for remaining errors; fully imported groups have their directives removed to prevent an old date carrying into a new session. New sessions still require their own `@date`.

Supported tags (optional trailing fields can be omitted; empty middle fields retain their separators):

```text
@date YYYY-MM-DD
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

ERR area: grammar, vocab, collocation, preposition, spelling, punctuation, cohesion, style; severity=1/2; source defaults to writing, or use exercise. PASS source defaults to exercise; the item must already have an ERR. WRITE scores use `grammar=3,logic=2`; score only dimensions with evidence. Focus is one dimension; verdict is better/same/worse. ISSUE status is open/resolved. VOCAB levels are A1–C1; origin defaults to other. VTEST mode is recognize/use and result is pass/fail. READ unknown words are comma-separated and are not automatically added to the vocabulary bank. LISTEN subtitle is none/en/vi and percentages are 0–100. SPEAK uses integer scores 1–4. TEST result is pass/fail.

Records with the same date and content after normalizing whitespace around separators are skipped as duplicates. If you actually repeat an exercise on the same day with identical results, distinguish it using a different note/sentence where supported. Do not emit both PASS and EXERCISE for the same success. Incorrect content already stored in a valid format cannot be corrected by pasting it again; back up and ask for help adjusting it rather than editing SQLite yourself.

## 5. Settings and conventions

Reading uses TWO chats per week under the current configuration (`reading.weekly_texts: 2`). Daily independent reading is self-study and does not add chats. Reading minutes in daily allocations are self-study budgets, not chat counts. Record READ only after an actual text and answers have been assessed; do not create completed results for unassessed self-study.

Vocabulary state displays at most 5 due and 5 most-forgotten words. Smaller configured limits are preserved; legacy values of 15 or other values above 5 are clamped to 5 with a warning. Only displayed word/meaning previews are shortened; no words, schedules, or due counts are removed. Full content remains in the DB; never use a truncated word as a VTEST key. Output size does not grow with the full history but can vary with content and the number of digits in statistics.

Each skill has its own level in config.yaml. Business thresholds, weights, and review intervals are configured there. Missing/unsafe settings produce warnings and safe defaults. An invalid root stops processing to prevent writes to the wrong location. Do not indent YAML with tabs. `week_starts_on` accepts monday or sunday.

Grammar: only passes after the latest failure count toward FIXED, separated by at least 7 days by default. Old errors carry into new levels. PRACTICING applies only to the selected week. Multiweek conditions use each completed week's evidence rather than projecting current statistics backward.

Each Writing ISSUE has a stable code such as `W-017` in state, scoped to its language project. Close it with `ISSUE | W-017 | resolved`; record/reopen it with `ISSUE | W-017 | open`. Use an existing code rather than inventing one. New issues still use `ISSUE | dimension | text | open`; legacy syntax remains supported. Opening a schema 1 DB automatically migrates it to schema 2, assigning codes to old issues while preserving history and receipts. Refreshing state or importing backdated records does not change codes.

Writing: ERR records with source=writing are linked to WRITE by date and the Writing level at ingestion. Multiple WRITE records on one day share errors in proportion to word count. Because ISSUE has no session identifier, recurring issues are confirmed across distinct session dates. Stable dimensions are excluded from dimension suggestions, though a specific unresolved old error can still be mentioned. A streak remains active if you wrote yesterday but have not written today.

Vocabulary: recognize/use boxes are independent; a pass advances one box and a failure resets it to 1. A vocab/collocation ERR whose correct field matches a known word resets use to 1, due immediately. Reviews have separate history. Reimporting VOCAB updates descriptions while preserving schedules. Retention after 7/30 days uses reviews separated from the previous same-mode review by at least 7/30 days and shows sample counts; no samples is not reported as 0%. Above-level words stay in the bank but are not selected for review yet. Each record's level is the skill level at ingestion; reading/listening source levels and word levels have separate columns.

check-level only suggests eligibility for a test. promote requires the flag and y/n; it does not test you or advance levels automatically. You may confirm an actually passed test even if the journal lacks enough samples. C1 is the maximum level. demote requires y/n but no passed-test flag.

## 6. Troubleshooting and recovery

- **Another command is processing this project:** wait for it to finish, then retry. Each import, backup, recovery, or generated-output command uses a project OS lock. `watch` releases it between imports and retries contention automatically. Level-change confirmation does not hold the lock; if the level changed while you answered, run the command again. Restart existing watchers after upgrading. The persistent `data/.tracker.lock` file is normal; do not delete it. See [process coordination](docs/process-coordination.md) for command boundaries and regression coverage.
- **Python is missing or opens Microsoft Store:** use `py -3`, `tracker.cmd`, or the actual Python path in section 1. Disable the Microsoft Store Python aliases if you want to use `python` in Terminal.
- **Missing dependencies:** run `python -m pip install -r requirements.txt` with the interpreter used by the tracker. Prepare installation packages beforehand for an offline computer.
- **Invalid configuration:** check the key named in the warning. Edit YAML in Notepad; compare defaults in english_tracker/config.py if needed. Run doctor afterward.
- **Excel is open:** DB results are already saved. Close tracking.xlsx and run `python tracker.py export`. Do not import Excel edits back into the tracker.
- **Invalid inbox lines:** correct the remaining lines using data/inbox_errors.txt and rerun ingest. That file describes the latest attempt, not full history; successful history remains in the archive and DB.
- **Power loss/archive write failure:** keep the inbox and rerun. DB receipts prevent duplicates; archival succeeds before inbox cleanup. If the inbox changes during ingestion, the tracker preserves it and asks you to retry.
- **Interrupted level change:** the intended change is stored with DB history. The next command completes config/state recovery. Check status before requesting another promotion.
- **Damaged DB:** stop watch/close the tracker. Do not delete english.db. Rename it to english-damaged.db to preserve it. Copy the latest data/backups/english-YYYY-MM-DD.db to data/english.db; do not move the backup. Run doctor. Automatic backups are created before the day's first ingest, so replay missing sessions from later archive entries. Duplicates are skipped. Copy archive content into the inbox; do not edit the original archive.
- **Write permissions/full disk:** free space or fix directory permissions, keep the inbox, and retry. A temporary file that has not been renamed does not replace authoritative data.

Periodically copy the entire English directory to another drive to protect the DB, configuration, lesson cards, and notes. Automatic backups protect SQLite only and do not replace a full-directory copy.

## 7. Running tests (optional for daily use)

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Tests use temporary directories and do not write to real learner data. The fixture tests/fixtures/all_tags.txt contains sample data and intentionally invalid lines; never import it into the real study DB. Implementation decisions are recorded in docs/implementation-plan.md.
