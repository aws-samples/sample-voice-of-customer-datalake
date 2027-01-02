"""Every attribute a ``JOB#`` row of ``voc-aggregates`` may store (8.00.00, G140; TENETS.md D5, D7).

The long-running jobs' rows and what they keep beside them: an erasure's job (``JOB#erasure``; a workspace's
``WS#{ws}#JOB#erasure``), its locks, its re-key secret, its run lists and saved people; voc-retention's own state
(``JOB#retention``); a category reprocess's or an aggregates rebuild's job, its lock and its changes
(``JOB#category_reprocess``); a workspace's export and its lock (``WS#{ws}#JOB#export``); the CSV links redrive's lock
(``JOB#redrive``). The erasure job's own attributes are in shared/catalogue_jobs_erasure.py. voc-jobs' project and
assist jobs (sort key ``JOB#{job_id}``) and a manual import's paste rows are not ``JOB#`` partitions and are not
described here. shared/test/test_data_catalogues.py fails when a writer stores an attribute that has no entry here.
Allowed values are read from the code that enforces them.
"""
from __future__ import annotations

from typing import Final

from shared import aggregates_rebuild_jobs, reprocess_jobs
from shared.catalogue_jobs_erasure import ERASURE_FIELDS, ERASURE_STEPS
from shared.catalogue_kit import Dataset, elsewhere, field
from shared.erasure_listing import OWED_ROW_KEY
from shared.export_jobs import EXPORT_ERASED
from shared.reprocess_slices import DATE_BASES
from shared.retention import ERASURE_JOB_PK

#: Every ``JOB#`` partition of voc-aggregates (a workspace's form, ``WS#{ws}#`` before it, is not listed apart;
#: ``JOB#export`` has a workspace form only).
PARTITIONS: Final[tuple[str, ...]] = (ERASURE_JOB_PK, OWED_ROW_KEY['pk'], reprocess_jobs.JOB_PK, 'JOB#export',
                                      'JOB#redrive')
#: ``JOB#`` partitions the code writes to another table: none (voc-jobs' ``JOB#{job_id}`` is a sort key).
ELSEWHERE: Final[dict[str, str]] = {}

#: The writers, in a job's life order (the served catalogue's ``steps``): the erasure's, then the replays', the
#: exports' and the locks'.
STEPS: Final[dict[str, str]] = {
    **ERASURE_STEPS,
    'reprocess_start': 'POST /settings/categories/reprocess: a new job, or the resume of a partial one with its '
                       'marks (shared/reprocess_jobs.py `start_job`)',
    'rebuild_start': "An aggregates rebuild's start (shared/aggregates_rebuild_routes.py, shared/aggregates_rebuild_"
                     "jobs.py `start_job`; after a workspace delete's cancel, jobs/aggregates_check/after_cancel.py)",
    'replay_lock': "The scope's one replay lock a reprocess or a rebuild holds (shared/reprocess_jobs.py "
                   '`claim_lock_for`, `release_lock`)',
    'replay_worker': "The workers' claim, checkpoints and configuration (jobs/category_reprocess/handler.py, "
                     'jobs/aggregates_check/rebuild.py, through shared/reprocess_jobs.py)',
    'reprocess_changes': 'What a reprocess rewrote, written whole at each checkpoint and its end '
                         '(shared/reprocess_changes.py)',
    'replay_finish': 'A replay ended: by its worker, the cancel route, a failed invoke or a dead holder reclaimed '
                     '(shared/reprocess_jobs.py `finish_job`)',
    'export_start': 'POST /me/workspaces/current/export: the lock and the queued row; a failed invoke fails it '
                    '(shared/export_jobs.py `start_export`)',
    'export_worker': 'voc-workspace-export: its claim, progress and outcome, the lock renewed and released '
                     '(jobs/workspace_export/handler.py)',
    'export_erased': "An erasure that reaches the workspace holds its export lock and marks its exports erased "
                     "(jobs/retention/exports.py, shared/export_jobs.py; a hard delete's sweep too)",
    'workspace_delete': "A workspace's hard delete holds its erasure and export locks (`delete-{ws}`) to its last "
                        'step (shared/workspace_deletes.py)',
    'redrive_lock': "The CSV links redrive's one-run lock (scripts/retention/redrive_csv_links.py)",
}

#: ``status``: every job kind's states (reprocess and rebuild: shared/reprocess_jobs.py; an erasure's and a
#: gone-copies job's are the first four; an export's adds ``erased``, shared/export_jobs.py).
JOB_STATUSES: Final = (reprocess_jobs.STATUS_QUEUED, reprocess_jobs.STATUS_RUNNING, reprocess_jobs.STATUS_COMPLETED,
                       reprocess_jobs.STATUS_FAILED, reprocess_jobs.STATUS_CANCELLED, reprocess_jobs.STATUS_PARTIAL,
                       EXPORT_ERASED)
#: ``kind``: the jobs that share another kind's partition (the gone-copies mode: jobs/retention/gone_copies.py
#: ``MODE``).
JOB_KINDS: Final = (aggregates_rebuild_jobs.JOB_TYPE, 'erase_gone_copies')

_ROWS: Final = ('erasure_start', 'gone_copies_start', 'erasure_lock', 'erasure_claim', 'erasure_walks',
                'lineage_owed', 'transcripts', 'reprocess_start', 'rebuild_start', 'replay_lock', 'reprocess_changes',
                'export_start', 'export_erased', 'workspace_delete', 'redrive_lock')
_STARTS: Final = ('erasure_start', 'gone_copies_start', 'reprocess_start', 'rebuild_start', 'export_start')
_LOCKS: Final = ('erasure_lock', 'export_start', 'export_worker', 'export_erased', 'workspace_delete',
                 'redrive_lock')
_RP: Final = ('reprocess_start',)
_RPW: Final = ('replay_worker',)
_RPF: Final = ('reprocess_start', 'replay_worker', 'replay_finish')
_EXW: Final = ('export_worker',)

#: The rebuild's counters (shared/aggregates_rebuild_jobs.py ``PROGRESS``), each with what it counts.
_REBUILD_MEANINGS: Final = {
    'days_done': 'the days recounted', 'items': 'the items read', 'rows_written': 'the counter rows written',
    'rows_unchanged': 'the counter rows already right', 'rows_zeroed': 'the counter rows set to 0',
    'rows_conflicted': 'the counter rows that moved under it', 'days_unsettled': 'the days it could not settle',
    'days_too_large': 'the days too large to recount', 'days_empty': 'the days with no items',
}

FIELDS: Final = (
    # keys
    field('pk', 'string', _ROWS, "The job family's partition (a workspace's: `WS#{ws}#` before `JOB#erasure`, "
          '`JOB#category_reprocess` and `JOB#export`, which has no other form)' + elsewhere(ELSEWHERE), always=True, key=True,
          values=PARTITIONS),
    field('sk', 'string', _ROWS, '`JOB#erasure`: an erasure job `er_{12 hex}` (a gone-copies job `eg_{12 hex}`), '
          "`SRCLOCK#{source}`, `LOCK` (a workspace's), `REKEY#{erasure id}`, `RUNLIST#{run}#exports#{ws}`, "
          "`PARTICIPANTS#`, `AGENT_MEMORY#` or `BOARD_BALLOTS#` and an address's sha256; `JOB#retention`: "
          '`LINEAGE_OWED`, `TRANSCRIPTS#{scope}`, `RUNLIST#…`; `JOB#category_reprocess`: a reprocess `rp_{12 hex}`, '
          'a rebuild `ab_{12 hex}`, `LOCK`, `CHANGES#{rp id}`; `JOB#export`: an export `ex_{ULID}`, `LOCK`; '
          '`JOB#redrive`: `CSVLINKS`', always=True, key=True),
    # every job
    field('job_id', 'string', ('erasure_start', 'gone_copies_start', 'erasure_lock', 'reprocess_changes',
                               'export_start', 'export_erased', 'workspace_delete', 'redrive_lock'),
          "Erasure and gone-copies jobs: the job's id; a lock: its holder (an `er_` or `ex_` id, `erasure-{run}`, "
          '`delete-{ws}`, a redrive run); `CHANGES#`: the reprocess job'),
    field('status', 'string', ('erasure_start', 'gone_copies_start', 'erasure_claim', 'erasure_finish',
                               'reprocess_start', 'rebuild_start', 'replay_worker', 'replay_finish', 'export_start',
                               'export_worker', 'export_erased'),
          "A job's state (a reader shows a stalled one `failed`, a completed export past its window `expired`)",
          values=JOB_STATUSES),
    field('kind', 'string', ('gone_copies_start', 'rebuild_start'), "A job that shares another kind's partition: a "
          'rebuild in `JOB#category_reprocess`, a gone-copies job in `JOB#erasure`', values=JOB_KINDS),
    field('phase', 'string', ('erasure_progress', 'export_worker'), "Erasure, gone-copies and export jobs: the "
          "worker's current phase (an erasure's phase, a gone-copies family or its wait, an export's entity)"),
    field('started_by', 'string', ('erasure_start', 'gone_copies_start', 'reprocess_start', 'rebuild_start'),
          "Who started it: an erasure, reprocess or rebuild its admin's username (else email, else sub); a "
          "gone-copies job the operator's IAM role; `workspace delete cancel` (a rebuild after a delete's cancel)",
          pii='personal'),
    field('started_by_sub', 'string', ('erasure_start', 'reprocess_start', 'rebuild_start', 'export_start'),
          "The starter's Cognito sub (the job-end notice); a rebuild after a cancel stores `''`", pii='personal'),
    field('created_at', 'string', _STARTS, 'When the job was made (ISO 8601)'),
    field('started_at', 'string', ('erasure_claim', 'export_worker'), 'Erasure, gone-copies and export jobs: when '
          'the first invocation claimed it'),
    field('progress_at', 'string', ('erasure_progress', 'export_worker'), 'Erasure, gone-copies and export jobs: '
          'when the job last moved (a stalled job is told by it)'),
    field('finished_at', 'string', ('erasure_start', 'gone_copies_start', 'erasure_finish', 'replay_finish'),
          'Erasure, gone-copies, reprocess and rebuild jobs: when the job ended'),
    field('updated_at', 'string', ('erasure_walks', 'lineage_owed', 'transcripts', 'reprocess_start', 'rebuild_start',
                                   'replay_lock', 'replay_worker', 'reprocess_changes', 'replay_finish'),
          'When the row last changed: reprocess and rebuild jobs, the replay `LOCK` (kept after a release), '
          '`CHANGES#`, `LINEAGE_OWED`, `TRANSCRIPTS#` and the saved people'),
    field('error', 'string', ('erasure_start', 'gone_copies_start', 'erasure_finish', 'replay_finish',
                              'export_start', 'export_worker', 'export_erased'),
          "Why the job failed or was cancelled (the code's own words, at most 500 characters on a reprocess)"),
    field('workspace_id', 'string', ('erasure_start', 'gone_copies_start', 'reprocess_start', 'rebuild_start',
                                     'reprocess_changes', 'export_start'),
          "The workspace a job acts in: on a workspace form's job and `CHANGES#` rows, a gone-copies job and every "
          'export'),
    field('source', 'string', ('erasure_start', 'erasure_lock'), 'An erasure job: the source it is limited to '
          '(or erases whole); `SRCLOCK#`: the source locked'),
    # locks
    field('locked_at', 'string', _LOCKS, 'The erasure, export and redrive locks: when the holder took or renewed it '
          '(free an hour later)'),
    field('released_at', 'string', _LOCKS, 'Those locks: when the holder released it'),
    field('active_job_id', 'string', ('replay_lock',), 'The replay `LOCK`: the `rp_` or `ab_` job holding it; '
          'absent when free'),
    field('ttl', 'number', ('erasure_claim', 'erasure_walks', 'erasure_finish', 'redrive_lock'), 'The expiry '
          '(epoch seconds) of a `REKEY#` row (30 days, pushed on at each claim; now once spent), a `RUNLIST#` row, a '
          'saved people row (30 days, 1 once emptied) and the redrive lock (2 hours)'),
    # voc-retention's rows
    field('rekey_key', 'string', ('erasure_claim', 'erasure_finish'), "`REKEY#`: the erasure's 64-hex re-key secret, "
          'removed once it completed (a 7.535.00 erasure job kept its own until it ended); never shown'),
    field('people', 'list', ('erasure_walks',), 'The saved people of an address, a string set: `PARTICIPANTS#` '
          '`{ws or deployment}#{person id}`, `AGENT_MEMORY#` and `BOARD_BALLOTS#` Cognito subs', pii='personal'),
    field('sources', 'list', ('reprocess_start', 'lineage_owed'), 'A reprocess job: the sources it replays; '
          '`LINEAGE_OWED`: the sources whose tombstones are owed their lineage marks'),
    field('runs', 'list', ('lineage_owed',), '`LINEAGE_OWED`: the job or run ids that owe them (the latest 50)'),
    field('runs_more', 'boolean', ('lineage_owed',), '`LINEAGE_OWED`: more runs owe than are listed'),
    field('version', 'number', ('lineage_owed',), '`LINEAGE_OWED`: its version (each put is conditional on it)'),
    field('pending', 'list', ('transcripts',), '`TRANSCRIPTS#`: the engineering runs to visit again (their runs list '
          'sort keys)'),
    field('through', 'string', ('transcripts',), '`TRANSCRIPTS#`: the runs list sort key the walk has passed'),
    # a category reprocess
    field('mode', 'string', _RP, 'Reprocess jobs: what is replayed', values=reprocess_jobs.MODES),
    field('days', 'number', _RP, 'Reprocess jobs: the window in days (0: all time)'),
    field('include_manual', 'boolean', _RP, 'Reprocess jobs: reviews whose category was set by hand are replayed '
          'too'),
    field('scanned', 'number', _RPF, 'Reprocess jobs: the reviews examined'),
    field('updated', 'number', _RPF, 'Reprocess jobs: the reviews changed'),
    field('unchanged', 'number', _RPF, 'Reprocess jobs: the reviews left as they were'),
    field('skipped_manual', 'number', _RPF, 'Reprocess jobs: the reviews skipped because a person set them'),
    field('failed', 'number', _RPF, 'Reprocess jobs: the reviews that could not be replayed (a count, not a status)'),
    field('raw_fallback', 'number', ('replay_worker', 'replay_finish'), 'Reprocess jobs: raw-mode reviews replayed '
          'from the stored text, their raw item unreadable'),
    field('raw_fallback_sources', 'list', ('replay_worker', 'replay_finish'), 'Reprocess jobs: the sources that had '
          'a raw fallback (at most 50)'),
    field('date_basis', 'string', _RP, "Reprocess jobs: the date the slice is read by", values=DATE_BASES),
    field('categories', 'list', _RP, 'Reprocess jobs: the categories replayed'),
    field('date_from', 'string', ('reprocess_start', 'rebuild_start'), 'Reprocess and rebuild jobs: the first day'),
    field('date_to', 'string', ('reprocess_start', 'rebuild_start'), 'Reprocess and rebuild jobs: the last day'),
    field('resumed_from', 'string', _RP, 'Reprocess jobs: the partial job this one resumes'),
    field('resumed_by', 'string', ('reprocess_start', 'replay_finish'), 'Reprocess jobs: the job resuming this '
          'partial one (removed when that one fails or is cancelled)'),
    field('cursor', 'map', ('reprocess_start', 'replay_worker'), 'Where the worker goes on: a reprocess its last '
          'key read or `{day, start}`; a rebuild stores the next day as a string, `YYYY-MM-DD`'),
    field('resume_from', 'map', ('replay_finish',), 'Reprocess jobs: the cursor a resume of this partial job starts '
          'from'),
    field('stopped_at_ceiling', 'boolean', ('replay_finish',), 'Reprocess jobs: stopped at its item ceiling'),
    field('worker_token', 'string', _RPW, 'Reprocess and rebuild jobs: the claim token of the invocation that owns '
          'the job'),
    field('config', 'map', _RPW, 'Reprocess jobs: `{config_version, categories_sha16, model_id, prompt_version}` '
          'its first invocation derived with'),
    field('config_changed', 'boolean', _RPW, 'Reprocess jobs: a later invocation derived with another one'),
    field('last_config', 'map', _RPW, 'Reprocess jobs: that other configuration, shaped as `config`'),
    # an aggregates rebuild
    field('days_total', 'number', ('rebuild_start',), 'Rebuild jobs: the days in its range'),
    *(field(name, 'number', ('rebuild_start', 'replay_worker'),
            f"Rebuild jobs: {_REBUILD_MEANINGS.get(name, 'how many ' + name.replace('_', ' '))}")
      for name in aggregates_rebuild_jobs.PROGRESS),
    field('current_day', 'string', _RPW, 'Rebuild jobs: the last day recounted'),
    # what a reprocess changed
    field('entries', 'list', ('reprocess_changes',), '`CHANGES#`: the first 200 reviews rewritten, each '
          '`{feedback_id, source_platform, fields: [{field, values_kept, before?, after?}]}` (labels only; a field '
          'that holds words is listed with no values)'),
    field('total', 'number', ('reprocess_changes',), '`CHANGES#`: how many reviews the job changed in all'),
    field('kept_limit', 'number', ('reprocess_changes',), '`CHANGES#`: the most reviews it lists'),
    # a workspace's export
    field('export_id', 'string', ('export_start',), "Export jobs: the export's id"),
    field('generation', 'number', _EXW, 'Export jobs: the invocation that holds the job'),
    field('counts', 'map', _EXW, 'Export jobs: `{entity: rows written}`'),
    field('completed_at', 'string', _EXW, 'Export jobs: when the zip was finished'),
    field('expires_at', 'string', _EXW, 'Export jobs: the end of its 7-day download window'),
    field('size_bytes', 'number', _EXW, "Export jobs: the zip's size in bytes"),
    field('erased_at', 'string', ('export_erased',), 'Export jobs: when an erasure marked it erased'),
    *ERASURE_FIELDS,
)

DATASET: Final = Dataset('jobs', 'voc-aggregates', STEPS, FIELDS)
