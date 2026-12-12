# German Tracker — track your German learning

You study with Claude/ChatGPT; this tool only stores and summarizes results. It does not call AI and does not need a network connection during use. Project data stays in `D:\Language\Germany`. Excel is exported for viewing only; editing Excel does not update tracker data.

## New learners: get assessed before starting

Ask the AI to assess your German first, then agree on starting levels and a study plan. The AI asks about your goals and experience, offers one short task at a time, and assesses all six skills separately. It must not infer all six levels from one writing sample. The A1 levels in `config.yaml` are setup values, not your assessed ability.

Skills without evidence remain unassessed. Listening/Speaking are self-reported journals; text answers do not establish listening or pronunciation ability. AI placement is a learning estimate. For a new profile without history, the agent explains the estimate and sets initial levels only with your agreement. Existing profiles retain their history and use the confirmed level-change process.

See the [shared onboarding guide](../README.md). With workspace access, you only chat and complete exercises; the agent handles path configuration, environment checks, and saving real results. The command and copying instructions below are for technical use or chats without workspace access; you do not need to perform them during agent-managed lessons. Never import documentation examples as study results.

**Language conventions:** this README is in English. AI-facing files (`AGENTS.md`, technical specifications, `prompts/`, `reference/`, `state.md`, and `*-ai.md` plans) use concise English. In the manual fallback, paste them unchanged; the AI must still explain in Vietnamese and use German examples. CLI messages, learner plans, and reports remain in Vietnamese. Stored study content and Vietnamese vocabulary meanings are preserved.

## Your German goals

Tell the agent your desired level, practical uses or priorities, or send a readable document and say “This is my German goal.” No special format is required. The agent preserves the source and saves a short English brief at `progress/goals.md`, with exact criteria in topic files read only when needed. Long documents are not loaded every lesson. These personal files stay outside Git under `progress/`.

The [goal template](reference/goals-template.md) and [agent protocol](../docs/learning-goals.md) describe the format. Goals are separate from assessed levels; they do not change config or promotion rules. The agent reads the brief alongside skill context; CLI bundles, plans and reports do not automatically include it.

## Running from another directory

Use the full path to the Germany project's `run.bat` in PowerShell; you do not need to change directories first:

```powershell
& "D:\Language\Germany\run.bat" --help
& "D:\Language\Germany\run.bat" state writing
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

## 1. First-time setup (Windows 10/11)

1. Install Python **3.10 or later** from [python.org](https://www.python.org/downloads/windows/). Select **Add python.exe to PATH** in the installer, then reopen PowerShell.
2. Open File Explorer at `D:\Language\Germany`. Click the address bar, type `powershell`, and press Enter to open a terminal in that directory.
3. Run each line and press Enter:

   ```powershell
   python --version
   python -m pip install -r requirements.txt
   python tracker.py init
   python tracker.py doctor
   ```

   If `python` is not found or opens Microsoft Store, double-click **install.cmd** to create a private `.venv` and install the three dependencies. Then use the convenience commands below. Python and dependencies are already installed on the current computer; use `run.cmd` without reinstalling.

4. Convenient PowerShell commands:

   ```powershell
   .\run.cmd init
   .\run.cmd doctor
   .\run.cmd status
   ```

   `run.cmd` discovers the actual Python interpreter, avoiding the Microsoft Store alias. Any `python tracker.py ...` example in this guide can be replaced by `.\run.cmd ...`. You do not need to edit Python files. Existing A1..C1 directories are preserved; the tracker uses `Skill\Level`, for example `Writing\A1`.

## 2. A Writing session from start to finish

1. Run `.\run.bat context writing`.
2. In the manual fallback, paste only `progress/context-writing.md` into the chat. It contains the prompt, state at the correct level, common rules, rubric, German notes, and error codes. With workspace access, the AI handles this itself; do not read Excel/DB or paste separate files.
3. Tell the AI: “I have 15 minutes today. Choose an exercise based on my state.” When busy, write just **3 sentences**. Do the work yourself, then ask the AI to correct it and summarize.
4. In the manual fallback, copy the AI's final result block into `inbox.txt` using Notepad and save as **UTF-8**. This illustrates the format; use your actual learning results:

   ```text
   @date YYYY-MM-DD
   WRITE | 30 | 3 | 15 | grammar=2,vocabulary=3,clarity=3 | grammar | same
   ERR | grammar | G-CASE-DAT | mit der Mann | mit dem Mann | Ich spreche mit dem Mann. | 1 | writing
   ISSUE | grammar | Incorrect dative after mit | open
   ```

5. Run `python tracker.py ingest`. Read the summary: added / invalid / duplicates skipped. Successful lines are archived; invalid lines remain in the inbox with reasons in `data\inbox_errors.txt`. Correct invalid lines and retry; do not delete the database.
6. Run `python tracker.py state writing` to prepare memory for the next session. Optionally open `Writing\A1\tracking.xlsx` for detailed statistics. Close Excel before the next export; if you forget, DB results are still saved.

Every session block must start with `@date YYYY-MM-DD` for the actual study date. Use the configured local date for today's session unless you specify another date; never treat an old state date as today. Legacy undated records still use the default date, but ingestion prints a Vietnamese warning naming it. Recovery preserves original dates and prevents duplicates. For older results, use the original session date. That date applies until the next `@date`. The script may retain a date directive after ingestion; add a directive for the actual new session date before appending new records.

## 3. All commands

Run from `D:\Language\Germany`. Append `--help` to a command for usage.

| Command | When to use it |
|---|---|
| `python tracker.py init` | Create missing files; rerunning preserves existing files |
| `python tracker.py doctor` | Check configuration, DB, dependencies, directories, and write access |
| `python tracker.py ingest` | Import the inbox, update errors, create daily backups, and export Excel |
| `python tracker.py watch` | Ingest after the saved inbox is unchanged for 3 seconds; Ctrl+C stops it |
| `python tracker.py status` | View separate skill levels, streak, errors, and due words |
| `.\run.bat context writing` | Create one Writing context file; substitute the required skill |
| `python tracker.py state writing` | Generate/print Writing memory; substitute the required skill |
| `python tracker.py state all` | Generate all six states at their current levels |
| `python tracker.py plan` | Create a Vietnamese weekly plan and an English `*-ai.md` copy for the AI |
| `python tracker.py report 2026-11` | Compare that month with the previous month |
| `python tracker.py check-level grammar` | Show each condition for taking a level test |
| `python tracker.py promote grammar --test-passed` | After actually passing a test, enter `y` to confirm |
| `python tracker.py demote grammar` | Drop one level if the current level is too difficult; confirm with `y` |
| `python tracker.py export` | Export Excel for all levels with data |
| `python tracker.py backup` | Create a consistent SQLite backup for today |

Skill names: `grammar`, `vocabulary`, `reading`, `writing`, `listening`, `speaking`. Levels progress A1 → A2 → B1 → B2 → C1 independently for each skill. `TEST` records a result without changing levels. Eligible statistics only suggest taking a test; `--test-passed` confirms you actually passed one. You can confirm promotion even if the history has too few sessions. There is no automatic promotion command, and no API key is needed.

## 4. Results for each skill

Reading uses TWO chats per week under the current configuration (`reading.weekly_texts: 2`). Daily independent reading is self-study and does not add chats. Reading minutes in daily allocations are self-study budgets, not chat counts. Record READ only after an actual text and answers have been assessed; do not create completed results for unassessed self-study.

| Skill | Source prompt (included in the context bundle) | State/Excel location | End-of-session records |
|---|---|---|---|
| Writing | `prompts/writing.md` | `Writing/<level>/` | WRITE, ISSUE, ERR |
| Grammar | `prompts/grammar.md` | `Grammar/<level>/` | ERR, PASS, EXERCISE |
| Vocabulary | `prompts/vocabulary.md` | `Vocabulary/<level>/` | VOCAB, VTEST |
| Reading | `prompts/reading.md` | `Reading/<level>/` | READ, optional VOCAB |
| Listening | `prompts/listening.md` | `Listening/<level>/` | LISTEN, self-rated |
| Speaking | `prompts/speaking.md` | `Speaking/<level>/` | SPEAK, self-rated |

Listening/Speaking journals are self-rated; there is no speech recognition. Record nouns with their article, such as `der Tisch`, and `grammar_info` such as `der Tisch, pl. die Tische`. Missing grammar information warns but does not reject the record. Write separable verbs as `an/rufen`; **do not use a pipe inside a field**. Preserve ä ö ü ß. `uber` differs from `über`; `Straße` differs from `Strasse`.

Each Writing ISSUE has a stable code such as `W-017` in state, scoped to its language project. Close it with `ISSUE | W-017 | resolved`; record/reopen it with `ISSUE | W-017 | open`. Use an existing code rather than inventing one. New issues still use `ISSUE | dimension | text | open`; legacy syntax remains supported. Opening a schema 1 DB automatically migrates it to schema 2, assigning codes to old issues while preserving history and receipts. Refreshing state or importing backdated records does not change codes.

See all tags in `tests/fixtures/all_tags.txt` and section 6 of `CODEX_SPEC_germany_tracker.md`. The fixture includes intentionally invalid lines; **never copy the entire fixture into a real study inbox**. An identical line on the same date is stored only once. To record a separate attempt on that date, supply a genuinely different sentence/source/topic where appropriate; do not fabricate statistics.

## 5. Configuration, history, and important files

Vocabulary state displays at most 5 due and 5 most-forgotten words. Smaller configured limits are preserved; legacy values of 15 or other values above 5 are clamped to 5 with a warning. Only displayed word/meaning previews are shortened; no words, schedules, or due counts are removed. Full content remains in the DB; never use a truncated word as a VTEST key. Output size does not grow with the full history but can vary with content and the number of digits in statistics.

Open `config.yaml` in Notepad. Common settings are each skill's `levels` and `weekly_plan.minutes_per_day`. During study, use promote/demote for level changes so history is recorded. Use spaces rather than tabs in YAML. Missing keys produce warnings and use defaults. Do not point root at another language's directory.

Under the decision dated 2026-11-28, an error becomes FIXED after **4 weeks without recurrence** and at least **2 passes separated by 7 days** after the latest failure. An exercise score of 90% counts as a pass. A failure after FIXED becomes REOPENED. PRACTICING marks an item selected in the weekly plan; the script recalculates it from history for each new week. Vocabulary has independent recognition/use boxes; success advances a box, failure resets it to 1. Misusing a known word in Writing makes its use review due immediately on the failure date.

- `data/tracker.db`: authoritative data; do not delete it or edit it through Excel.
- `data/inbox_archive/`: copies with original dates, retained for reference.
- `data/inbox_errors.txt`: invalid-line reasons; correct **inbox.txt** and retry.
- `data/backups/tracker-YYYY-MM-DD.db`: the first backup of each day; retain 14 copies.
- `progress/`: Vietnamese weekly plans, an English `plan-YYYY-Www-ai.md` copy for AI, and Vietnamese monthly reports and level history.
- `reference/error_codes.md`: German-specific error codes; you can extend them.
- `reference/rubrics/`: the six-dimension rubric and German notes.
- `Skill/<level>/state.md`: regenerated by state for the current level.
- `Skill/<level>/tracking.xlsx`: exports for that level; old-level history is preserved.

Add your own reading texts, cards, and notes to study directories; the tracker does not edit those files. Optional grammar cards go in `Grammar/<level>/cards/G-CASE-DAT.md`.

## 6. Troubleshooting

- **Python not found:** use `.\run.cmd doctor`; if Python is not installed, follow section 1. Store aliases can be disabled in Settings → App execution aliases.
- **Missing yaml/openpyxl:** run `python -m pip install -r requirements.txt`, or run `install.cmd` and then use `run.cmd` to ensure the same environment.
- **Excel is open:** close the workbook and run `python tracker.py export`. Do not reimport results already stored in the DB.
- **Unknown error code:** check `reference/error_codes.md` and ask the AI to use a valid code. For example, `G-CASE-DAT` is valid; `G-TENSE-PRESENT` is not a code in this project.
- **Invalid inbox date/number/field:** see the line number and reason in `data/inbox_errors.txt`, then correct the inbox. An invalid date blocks following lines until a valid date directive.
- **Malformed configuration:** back up config and compare section 4 of the specification or `lang_tracker/resources/defaults.yaml`; do not delete the DB to reinstall.
- **Another command is running:** wait for it to finish, or stop watch with Ctrl+C and retry.
- **Full disk/write permissions:** free space/check permissions and rerun ingest. If the DB committed but archival did not finish, the inbox remains intact and duplicates are skipped on retry.
- **Damaged DB:** stop watch and other commands. Back up the entire `data` directory. Rename the damaged DB to preserve it; do not delete it. Copy the latest backup from `data/backups` to `data/tracker.db` and run doctor. The backup covers only its creation time; compare later archive entries and put missing results into the inbox for ingestion.

## 7. Software checks (optional for studying)

```powershell
python -m pytest
```

Tests use separate DBs in `data/test_tmp`, never the real study DB. Time-based thresholds are tested with simulated dates. `docs/progress.md` records implementation results. Do not share DB/backup files unless you want to share personal study records.
