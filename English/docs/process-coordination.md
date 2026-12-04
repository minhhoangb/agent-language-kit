# Project process coordination

SQLite transactions protect database changes, not inbox snapshots, archive
read/modify/write steps, configuration, backups, or receipt cleanup. Commands
therefore share one nonblocking OS lock at `data/.tracker.lock` under the resolved
dataset root. Windows uses `msvcrt.locking`; POSIX uses `fcntl.flock`. No additional
dependency is required. Different roots have independent locks.

## Shared writes and lock boundaries

| Command | Shared writes within the lock |
|---|---|
| `init` | Missing config, inbox, resources, directories, DB/schema |
| `ingest`, each `watch` import | Recovery, daily backup, SQL journal/skill refresh, pending inbox receipt, daily archive, inbox cleanup, error file, receipt deletion, Excel exports |
| `backup` | SQLite backup snapshot, atomic replacement, backup metadata, retention pruning |
| `promote`, `demote` | Recovery, backup, committed history/pending-level intent, config, target-level state, history file, receipt deletion |
| `state`, `context` | Derived SQL state and generated state/context files |
| `plan` | Derived SQL state, practice selections, human/AI plan files |
| `report` | Monthly report file |
| `status`, `check-level` | Derived SQL refresh |
| `doctor` | Temporary write probes; opening the DB may create/migrate its schema |

Normal CLI dispatch also recovers pending level changes before the selected
operation, so apparently read-oriented commands can write config, state, history,
and receipts. `init` and `doctor` do not perform that recovery. All DB opening and
migrations in CLI operations happen under the lock. Configuration is first read
to select a root, then reloaded under its lock; a changed root requires a retry.

`watch` holds no lock during debounce/poll waits. Each import locks the entire
backup/recovery/import/export lifecycle, reloads configuration, and retries a busy
project on a later poll without marking unseen input as processed. It opens a
fresh DB connection for each import when started through the CLI.

Level changes lock preparation/recovery, release the lock for the y/n question,
then reacquire it and reload/recover before committing. If the selected skill's
level changed during confirmation, the command asks the user to run it again
instead of reusing stale confirmation. Existing test-passed and y/n guards remain.

Nested calls in the same thread reuse ownership, avoiding deadlocks between
command orchestration, backup, ingest, and recovery. Direct `ingest`, `backup`,
`recover_pending`, and `write_history` calls also acquire the lock; low-level
`ingest` still expects the caller to supply current configuration and perform
level recovery. Use `cli.run_ingest` for the complete ingestion lifecycle.

Conflicting one-shot commands return exit code 1 with a Vietnamese busy message.
Exceptions close/unlock the handle; the OS releases it when a process terminates.
The empty lock file intentionally persists and is never deleted/replaced: its
existence is not evidence that the project is busy. Do not delete it to clear a
lock. Restart existing watcher processes after upgrading so they use this protocol.
External editors do not participate; inbox snapshot-change handling still applies.

## Deterministic reproduction and regression coverage

`tests/test_process_coordination.py` uses spawned processes and pipes, without
timing sleeps. Timeouts only bound a failed test's lifetime. All datasets are
temporary.

The archive regression pauses process A after SQL commit and archive read, before
archive replacement. An editor appends record B; process B imports the new snapshot
before A resumes. Without coordination, SQL contains both records but A's later
archive replacement leaves only record A and the pending receipt is gone. With
the lock, process B reports contention; after A finishes, retry preserves both
archive segments and safely clears the receipt.

Coverage also checks every one-shot CLI command under contention, direct backup
and recovery calls, exception/termination recovery, independent roots, confirmation
without a held lock, stale-level rejection, watch retry/config reload/idle waits,
and lock ownership through post-commit Excel export.
