# Spanish Tracker — track your Spanish learning

This tool runs on Windows. It does not call AI or upload lessons. SQLite is authoritative; Excel is for viewing/filtering only. All six skills have independent levels; A1 is the setup value before diagnostic assessment. Tracker data stays in the configured Spanish directory.

## New learners: get assessed before starting

Ask the AI to assess your Spanish first, then agree on starting levels and a study plan. The AI asks about your goals and experience, offers one short task at a time, and assesses all six skills separately. It must not infer all six levels from one writing sample. The A1 levels in `config.yaml` are not your assessment results.

Skills without evidence remain unassessed. Listening/Speaking are self-reported journals; text answers do not establish listening or pronunciation ability. AI placement is a learning estimate. For a new profile without history, the agent explains the estimate and sets initial levels only with your agreement. Existing profiles retain their history and use the confirmed level-change process.

See the [shared onboarding guide](../README.md). With workspace access, you only chat and complete exercises; the agent handles path configuration, environment checks, and saving real results. The command and copying instructions below are for technical use or chats without workspace access; you do not need to perform them during agent-managed lessons. Never import documentation examples as study results.

## Your Spanish goals

Tell the agent your desired level, practical uses or priorities, or send a readable document and say “This is my Spanish goal.” No special format is required. The agent preserves the source and saves a short English brief at `progress/goals.md`, with exact criteria in topic files read only when needed. Long documents are not loaded every lesson. These personal files stay outside Git under `progress/`.

The [goal template](reference/goals-template.md) and [agent protocol](../docs/learning-goals.md) describe the format. Goals are separate from assessed levels; they do not change config or promotion rules. The agent reads the brief alongside skill context; CLI bundles, plans and reports do not automatically include it.

## Running from another directory

Use the full path to the Spanish project's `run.bat` in PowerShell; you do not need to change directories first:

```powershell
& "D:\Language\Spanish\run.bat" --help
& "D:\Language\Spanish\run.bat" state writing
```

Inside the project directory, use `.\run.bat doctor`. If you move the project, update the path in the command. `run.bat` delegates to `run.cmd`, preserving interpreter discovery, arguments, and exit status; the old launcher still works. When moving to another computer, copy the entire project directory, including the Python package and launchers.

If you run `python tracker.py` where tracker.py does not exist, Python fails before tracker code loads; that message comes from Python and may be in English. Use the absolute run.bat path above to avoid this. Do not change PATH or reinstall Python to fix a working-directory error. Once the tracker loads, missing configuration/local-package messages are in Vietnamese and include a concrete run.bat command.

When `--config` selects another dataset, use an absolute configuration path so changing directories does not change where the file is found.

## One context file per skill

With workspace access, the AI creates/reads context and saves results itself; you only chat, complete exercises, and supply self-reported facts. Without file access, generate a bundle before the lesson and paste the contents of just one file:

```powershell
.\run.bat context writing
```

The output is `progress/context-writing.md`. Replace writing with grammar, vocabulary, reading, listening, or speaking for another skill. Each run refreshes state for the current skill/level and combines the installed prompt, common rules, error codes, required Writing rubric when applicable, skill configuration, and current date/timezone. Documents already embedded verbatim are not inserted again. You do not need to paste separate prompt/state/rubric files.

The bundle includes the matching skill's pending checkpoint and any long task saved through `task_path`; it does not mix sessions or resume a `saved` session. Missing/empty required documents, ambiguous checkpoints, or paths outside the project produce an error and preserve the old bundle. User-owned files with the same name are not overwritten. Bundling does not ingest the inbox, grade work, or change levels. Regenerate before a new session to keep the date/state current; if the learner specifies another date, use that session date in `@date`.

## 1. Starting on this computer

Open `D:\Language\Spanish` in File Explorer, click the address bar, type `powershell`, and press Enter. Run each command:

```powershell
.\run.cmd init
.\run.cmd doctor
.\run.cmd status
```

`init` adds missing directories and preserves existing files. Successful checks mean the tracker is ready. `run.cmd` discovers installed Python even when the Windows `python` shortcut fails. You do not need to edit code.

In every command below, `python tracker.py` can be replaced with `.\run.cmd`. For example, `python tracker.py state writing` is equivalent to `.\run.cmd state writing`.

## 2. Installing on a new Windows computer

1. Install Python **3.10 or later** from the official Python website. Enable the option to add Python to PATH if offered. Reopen Terminal after installation.
2. Copy this entire directory to `D:\Language\Spanish`; do not copy just `tracker.py`.
3. Open PowerShell there as in section 1. Check `python --version`. If unavailable, try `py --version` and substitute `py` for `python` in the installation commands below.
4. Create a private environment and install the three dependencies. Installation requires a network connection; daily use does not:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
.\.venv\Scripts\python.exe tracker.py init
.\.venv\Scripts\python.exe tracker.py doctor
```

The standard dependency command is `pip install -r requirements.txt`; using `python -m pip` above ensures the correct interpreter. Environment activation is unnecessary; `run.cmd` prefers `.venv` when present.

If you move the project, set `root` in `config.yaml` to the directory containing `tracker.py`. Use forward slashes in YAML paths, for example `root: D:/Language/Spanish`. The program rejects configuration pointing outside the project.

## 3. A Writing session from start to finish

1. Create the session bundle:

```powershell
.\run.bat context writing
```

2. In the manual fallback, paste only `progress/context-writing.md` into the chat. It includes state at the correct level, the prompt/common rules, the six-dimension rubric, Spanish notes, and complete error codes. With workspace access, the AI generates and reads the bundle itself; do not paste separate prompt/state/rubric files or DB/Excel.

   This README and AI-facing prompts, rubrics, error codes, and state use English. AI context remains concise and still requires explanations in Vietnamese with Spanish examples. Vietnamese meanings and stored study content are preserved.

3. State your available minutes and submit at least 3 sentences. The AI reviews the previous session and suggests one focus and one exercise. At the end, it scores the six dimensions separately where supported by evidence and prepares a block of records.
4. In the manual fallback, open `inbox.txt` in Notepad and paste the lines inside the AI's code block; **do not paste the triple backticks**. Save as UTF-8. Every session block must start with `@date YYYY-MM-DD` for the actual study date. Use the configured local date for today's session unless you specify another date; never treat an old state date as today. Legacy undated records still use the default date, but ingestion prints a Vietnamese warning naming it. Recovery preserves original dates and prevents duplicates. Example:

```text
@date 2026-11-28
ERR | grammar | G-SER-ESTAR | soy cansado | estoy cansado | Estoy cansado. | 1 | writing
WRITE | 30 | 3 | 10 | grammar=2,vocabulary=3,clarity=3 | grammar | same | first session
ISSUE | clarity | unclear idea; needs an example | open
```

This is an illustration only; use real results. Replace the date and word/sentence/minute counts with actual session facts.

5. Save/close Notepad and run:

```powershell
.\run.cmd ingest
.\run.cmd state writing
```

6. For invalid lines, check `data\inbox_errors.txt`. Correct only the remaining lines in `inbox.txt` and rerun `ingest`. Successfully saved lines have been archived and removed from the inbox. Date directives remain while invalid lines need them and are removed when fully processed. Same-date duplicates are skipped.
7. Optionally view `Writing\A1\tracking.xlsx`; close Excel before the next import so the view can be updated.

Other skills use the same workflow with the corresponding prompt/state. Listening and Speaking only journal your self-ratings; AI does not automatically listen or grade pronunciation.

## 4. Common commands

All commands have `--help`, for example `.\run.cmd promote --help`.

| Command | When to use it / result |
|---|---|
| `python tracker.py init` | First-time setup; safe to rerun without overwriting existing files |
| `python tracker.py doctor` | Check dependencies, configuration, DB, directories, and write access |
| `python tracker.py ingest` | Import inbox data, update errors and Excel, and back up the DB daily |
| `python tracker.py watch` | Ingest after the saved inbox is stable for at least 3 seconds; Ctrl+C stops it |
| `python tracker.py status` | Show independent skill levels, Writing streak, errors, and due words |
| `.\run.bat context writing` | Create one Writing context file; substitute the required skill |
| `python tracker.py state writing` | Generate/print Writing memory at its current level |
| `python tracker.py state all` | Generate memory for all six skills |
| `python tracker.py plan` | Create a weekly plan in `progress`, allocating time by level and weaknesses |
| `python tracker.py report 2026-11` | Briefly compare November 2026 with the preceding month |
| `python tracker.py report 2026-11 --level A1` | Filter by the skill level recorded at ingestion |
| `python tracker.py check-level reading` | Explain each condition for taking a level test |
| `python tracker.py promote reading --test-passed` | After passing a test, answer `y` to advance one level |
| `python tracker.py demote reading` | If the level is too difficult, answer `y` to drop one level |
| `python tracker.py export` | Regenerate Excel for all levels with data and current levels |
| `python tracker.py backup` | Back up the DB now; retain 14 daily copies by default |

Skill names: `grammar`, `vocabulary`, `reading`, `writing`, `listening`, `speaking`. They need not share a level. Promotion does not remove old errors or history. C1 is the maximum level.

`plan` creates two copies: `progress\plan-YYYY-Www.md` in Vietnamese for the learner and `progress\plan-YYYY-Www-ai.md` in English for the AI. Monthly reports and CLI messages remain in Vietnamese. A Vietnamese error-code reference is available at `reference\error_codes_vi.md`.

For level changes, `y` confirms; `n` or any other answer cancels. Promotion without `--test-passed` is rejected before confirmation. Eligibility statistics only suggest taking a test; your confirmation of a genuinely passed test is decisive even if statistical history is incomplete.

## 5. Inbox and vocabulary

Each line has one tag with fields separated by `|`. Replace literal content pipes with `/`. Lines starting with `#` are comments. `@date 2026-11-28` sets the date for following lines. Do not alter actual dates to create a streak.

Supported tags: `ERR`, `PASS`, `WRITE`, `ISSUE`, `VOCAB`, `VTEST`, `READ`, `EXERCISE`, `LISTEN`, `SPEAK`, `TEST`. Each prompt provides its required syntax. The complete format is in [section 3 — Inbox protocol](docs/CODEX_SPEC_spanish_tracker.md#3-inbox-protocol); section 6 covers Grammar and lexical errors.

```text
@date YYYY-MM-DD
VOCAB | la mano | noun | bàn tay | Mi mano está limpia. | A1 | reading | la mano (f)
VTEST | la mano | recognize | pass
VTEST | la mano | use | fail
```

The `meaning_vi` field intentionally contains a Vietnamese gloss.

Import VOCAB before VTEST. Nouns should include article and gender; missing information warns but still saves. Accents are preserved: `esta` and `está` are distinct. `recognize` and `use` have separate schedules; success advances a box, failure resets it to 1. Misusing a known word resets its use box to 1 and makes review due immediately. Above-level words are saved but not selected for review yet. Weekly new-word limits guide plan suggestions; they do not block saving words.

PASS applies only to an existing error item. If a phrase matches several items, use an unambiguous code/phrase; the tracker will not guess a pass. A qualifying grammar EXERCISE creates a pass for its code automatically; do not add PASS for the same exercise.

## 6. Configuration and calculations

Reading uses TWO chats per week under the current configuration (`reading.weekly_texts: 2`). Daily independent reading is self-study and does not add chats. Reading minutes in daily allocations are self-study budgets, not chat counts. Record READ only after an actual text and answers have been assessed; do not create completed results for unassessed self-study.

Vocabulary state displays at most 5 due and 5 most-forgotten words. Smaller configured limits are preserved; legacy values of 15 or other values above 5 are clamped to 5 with a warning. Only displayed word/meaning previews are shortened; no words, schedules, or due counts are removed. Full content remains in the DB; never use a truncated word as a VTEST key. Output size does not grow with the full history but can vary with content and the number of digits in statistics.

Open `config.yaml` in Notepad. Keep key names unchanged and use spaces rather than tabs. Common settings:

- `levels`: independent skill levels. Use promote/demote to preserve level-change history; manual edits are suitable only for initial setup.
- `weekly_plan.minutes_per_day`: total daily time; default 60.
- `weekly_plan.min_daily_writing_sentences`: default 3 sentences.
- `variety`: defaults to `es-419`; `es-ES` is also supported. Current state takes precedence over an older prompt naming another variety.
- Module thresholds, review intervals, priority weights, and backup retention are all in config.

Missing/unsafe settings produce warnings and safe defaults. Malformed YAML or an invalid `root` stops processing before ingestion. `init` does not overwrite customized config/prompts.

Each Writing ISSUE has a stable code such as `W-017` in state, scoped to its language project. Close it with `ISSUE | W-017 | resolved`; record/reopen it with `ISSUE | W-017 | open`. Use an existing code rather than inventing one. New issues still use `ISSUE | dimension | text | open`; legacy syntax remains supported. Opening a schema 1 DB automatically migrates it to schema 2, assigning codes to old issues while preserving history and receipts. Refreshing state or importing backdated records does not change codes.

Interpretation notes:

- ISSUE records are date-based and have no session identifier. If studying several times on one day, combine the work into one WRITE for the clearest recurring-issue tracking. Under the specification, every same-day WRITE references all that day's source=writing ERR records.
- The Writing streak runs through today, or yesterday if you have not written today. Weeks start on Monday. Running plan on Sunday targets the following week.
- Grammar eligibility requires exercise evidence in each week; Vocabulary checks usable-word counts maintained daily across the required weeks. History survives level changes.
- Reading/Listening store text/source level separately from the skill level at ingestion.
- Retention after 7/30 days counts only reviews separated from the previous same-mode review by at least 7/30 days; insufficient samples are reported as unavailable. Monthly reports aggregate all levels to compare total activity. Their overview explicitly shows current configured skill levels at report generation, even for past months; eligibility uses those current levels with evidence only through the earlier of today and month-end. The overview may therefore change after promotion/demotion. `--level` filters recorded event metrics, without changing overview levels or eligibility evidence.
- State stays under 350 words. Plans/reports target about one page; printed page count depends on the Markdown viewer's font and paper settings.

## 7. Data, backups, and troubleshooting

`data\tracker.db` is authoritative. Do not edit the DB through Excel. Copy the entire Spanish directory for a full manual backup, including config, prompts, cards, and history. Automatic backups cover the DB only, one per day; an explicit backup command updates that day's copy. The default retention is 14 daily copies.

| Message / situation | Resolution |
|---|---|
| Python not found | Use `.\run.cmd`; if Python is not installed, follow section 2 |
| Missing yaml/openpyxl | Install `requirements.txt` with the interpreter used by the tracker; see section 2 |
| Invalid error code | Use `reference\error_codes.md`, for example G-SER-ESTAR; do not use G-TENSE-PRESENT |
| Invalid score or date | Correct the remaining inbox line; see Vietnamese reasons in inbox_errors.txt |
| Excel is open | Close it and run `.\run.cmd export`; imported data is already saved in the DB |
| Another command is running | Wait for it; watch and ingestion do not overwrite each other's writes |
| Empty state | No session has been imported at this level yet; check config and status |
| Damaged/unopenable DB | Stop watch, preserve the damaged DB, and restore a backup as below |
| Computer shuts down during ingestion | Rerun ingest; hashes and recovery receipts prevent duplicates, including on the next day |
| inbox_pending.json / level_change_pending.json exists | Keep it and rerun so recovery can finish. If manual edits are reported, first copy inbox/config and pending files to a backup within Spanish before comparing them |

To restore the DB:

1. Stop watch with Ctrl+C and close running tracker windows.
2. Rename `data\tracker.db` to `tracker-damaged.db` to preserve it.
3. Select `data\backups\tracker-YYYY-MM-DD.db` and **copy** it to `data\tracker.db`.
4. Run `.\run.cmd doctor`, then `state all` and `export`. Compare the backup date with config levels; reconcile levels if they changed after the backup.
5. A backup taken before the day's first ingest may omit newer sessions. Replay only missing records after the backup from archive to inbox when needed, preserving original `@date` directives. Existing records are skipped.

Do not delete `data\inbox_archive` or unknown study files. Existing root-level A1–C1 directories are preserved; the tool adds the specified `Grammar\A1`, `Writing\A1`, and other skill/level directories.

## 8. Testing (never use real study data)

With dependencies installed:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp .test_tmp
```

If you did not create `.venv`, substitute a working Python interpreter. All test DBs use temporary directories. The sample fixture `tests\fixtures\inbox_all.txt` contains all 11 tags and invalid lines. Do not copy it into a real inbox merely to test the tracker.

Code is divided into six modules in `lang_tracker\modules`. Agent guidance is in `AGENTS.md`; the current English specification and implementation notes are `docs\CODEX_SPEC_spanish_tracker.md` and `docs\implementation-plan.md`. Human-readable verification results are in `docs\verification.md`. Historical Vietnamese originals are retained in `docs\archive\pre-english` for comparison.
