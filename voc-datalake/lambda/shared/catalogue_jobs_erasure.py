"""The erasure job row's own attributes in ``voc-aggregates`` (8.00.00, G140; TENETS.md D5, D7).

An erasure job (``er_`` in ``JOB#erasure`` or ``WS#{ws}#JOB#erasure``) and an operator's gone-copies job (``eg_`` in
default's ``WS#{ws}#JOB#erasure``): what they erase by and why, and what voc-retention's run wrote of its walk. The
attributes every job kind shares (``pk``, ``status``, ``started_by`` …) and the partition's other rows are in
shared/catalogue_jobs.py, which imports ``ERASURE_STEPS`` and ``ERASURE_FIELDS`` from here (one dataset, ``jobs``).
The optional counters are built from shared/retention.py ``ERASURE_OPTIONAL_COUNTERS``, so a new one has its entry.
shared/test/test_data_catalogues.py fails when a writer stores an attribute that has no entry.
"""
from __future__ import annotations

from typing import Final

from shared.catalogue_kit import field
from shared.gone_labels import GONE_COPIES_COUNTERS
from shared.lineage_owed import (
    OWED_CODES,
    OWED_MODES,
    REGISTRIES_COMPLETE,
    REGISTRIES_INCOMPLETE,
    REGISTRIES_NOT_BACKFILLED,
)
from shared.participant_supports import ORIGIN
from shared.retention import ERASURE_OPTIONAL_COUNTERS, REQUEST_FIELDS

#: voc-retention's writers and the erasure routes', in a job's life order (merged into the dataset's ``steps``).
ERASURE_STEPS: Final[dict[str, str]] = {
    'erasure_start': "POST /settings/erasure (api/settings_handler.py `_new_erasure_job`) and a participant's "
                     'erasure by id (shared/participant_supports.py), each put by shared/erasure_scope.py '
                     '`put_job_row`; a worker that cannot be started marks the job failed (`fail_unstarted_job`)',
    'gone_copies_start': "An operator's `erase_gone_copies` job in default's partition, or its refusal "
                         '(scripts/workspaces/erase_gone_copies.py)',
    'erasure_lock': "The erasure locks: a whole-source erasure's `SRCLOCK#{source}` (shared/source_erasure.py) and a "
                    "workspace's `LOCK` (shared/erasure_jobs.py), taken at the start, renewed by voc-retention at "
                    'each hand-over and released at its end',
    'erasure_claim': "voc-retention claims the job at each invocation and takes its erasure's re-key secret "
                     '(jobs/retention/runs.py `claim_erasure_job`, `take_rekey_key`)',
    'erasure_progress': "voc-retention's progress writes (jobs/retention/runs.py `record_progress`, `note_waiting`, "
                        "`note_moved`; a gone-copies job's, jobs/retention/gone_copies.py `_job_update`)",
    'erasure_walks': "Rows a run keeps in its job's partition while it walks: its exports list "
                     '(jobs/retention/run_lists.py) and the people saved for an address (jobs/retention/'
                     'participants.py, directory.py)',
    'erasure_finish': "voc-retention's outcome (jobs/retention/runs.py `finish_erasure_job`, gone_copies.py "
                      "`_finish`, `_fail_queued`), and a completed erasure's secret spent (`spend_rekey_key`)",
    'erasure_resolution': "An admin's resolution of an unfinished participants part (shared/erasure_resolution.py)",
    'lineage_owed': 'A run that owes its deployment lineage marks records them and a later run clears them '
                    "(jobs/retention/registries.py); a failed owe's retry settles the job row's reason "
                    '(jobs/retention/lineage_reowe.py)',
    'transcripts': "The engineering transcripts' expiry walk keeps where each scope's walk is "
                   '(jobs/retention/engineering_transcripts.py)',
}

#: ``deployment_rows_found``: how the deployment's walk found its rows (jobs/retention/runs.py ``new_run`` carries
#: these two; project_people.py writes ``registry`` since 7.93.00).
DEPLOYMENT_FOUND_VALUES: Final = ('registry', 'scan')
#: ``waiting_for``: what a running job waits for (jobs/retention/runs.py ``WAITING_FOR_MIGRATION``).
WAITING_FOR_VALUES: Final = ('migration_lock',)

_ES: Final = ('erasure_start',)
_GS: Final = ('gone_copies_start',)
_CL: Final = ('erasure_claim',)
_FIN: Final = ('erasure_finish',)
_PF: Final = ('erasure_progress', 'erasure_finish')
_OWE: Final = ('erasure_finish', 'lineage_owed')
_WALKED: Final = ' (on the job of a run that walked it only)'

ERASURE_FIELDS: Final = (
    # what the job erases, and why
    field('field', 'string', _ES, 'Erasure jobs: what the erasure matches by (`source`: every item of one source)',
          values=REQUEST_FIELDS),
    field('value_hash', 'string', _ES, 'Erasure jobs: the sha256 of the value as typed (the value itself is never '
          'stored)'),
    field('restart_hash', 'string', _ES, "Erasure jobs: the value's sha256 as a restart's lookup compares it (an "
          'email lower-cased); never in the view or an export'),
    field('erasure_id', 'string', _ES, 'Erasure jobs: the erasure the job runs (an `er_` id): a restart of a failed '
          "job keeps that job's, else its own"),
    field('origin', 'string', _ES, "Erasure jobs: what asked the settings route for it, when not Administration (a "
          "participant's erasure by id, limited to the feedback boards)", values=(ORIGIN,)),
    field('legal_basis', 'string', _ES + _GS, 'Why the data may be erased, as the admin or operator typed it (at most '
          '300 characters)', pii='derived_text'),
    field('delta', 'string', _GS, 'Gone-copies jobs: the migration delta pass whose gone records the job reads'),
    # the run
    field('claimed_at', 'string', _CL, 'Erasure and gone-copies jobs: when the latest invocation claimed the job, '
          'before it deleted anything (ISO 8601)'),
    field('erasure_secret_taken', 'boolean', _CL, "Erasure and gone-copies jobs: the job took its erasure's re-key "
          'secret (its `REKEY#` row)'),
    field('waiting_for', 'string', _PF, 'Erasure jobs: what a running job waits for; removed once it holds it and '
          'at its end', values=WAITING_FOR_VALUES),
    field('lock_waits', 'number', ('erasure_progress',), 'Gone-copies jobs: the hand-overs spent waiting for the '
          'migration lock'),
    # its counts
    field('deleted_items', 'number', _ES + _PF, 'Erasure jobs: the feedback items deleted (0 at the start)'),
    field('deleted_objects', 'number', _ES + _PF, 'Erasure jobs: the S3 objects deleted (0 at the start)'),
    field('deleted_radar_items', 'number', _PF, 'Erasure jobs: the Radar reviews deleted'),
    field('artifacts_marked', 'number', _PF, 'Erasure jobs: the project artifacts whose citations lost an erased id'),
    *(field(name, 'number', _PF, f'Erasure jobs: how many {name.replace("_", " ")} (shared/retention.py names '
            'each); written once the run moved it') for name in ERASURE_OPTIONAL_COUNTERS),
    *(field(name, 'number', _PF, f'Gone-copies jobs: how many {name.replace("_", " ")}')
      for name in GONE_COPIES_COUNTERS),
    # what an erasure by email walked
    field('deployment_projects_walked', 'boolean', _FIN, "Erasure jobs: the deployment's erasure by email walked "
          'its own projects'),
    field('pins_walked', 'boolean', _FIN, 'Erasure jobs: that walk also reached every prototype pin'),
    field('deployment_rows_found', 'string', _FIN, 'Erasure jobs: how that walk found the rows',
          values=DEPLOYMENT_FOUND_VALUES),
    field('participants_walked', 'boolean', _FIN, "Erasure jobs: an erasure by email's participants phase ended"),
    field('participants_complete', 'boolean', _FIN, 'Erasure jobs: the participants were walked with nobody '
          'refused, no index row kept and nothing malformed'),
    field('agent_memory_walked', 'boolean', _FIN, "Erasure jobs: the agents' memory phase ended" + _WALKED),
    field('agent_memory_complete', 'boolean', _FIN, 'Erasure jobs: it left no unverified account holding the '
          'address' + _WALKED),
    field('board_ballots_walked', 'boolean', _FIN, "Erasure jobs: the prioritization ballots' phase ended" + _WALKED),
    field('board_ballots_complete', 'boolean', _FIN, 'Erasure jobs: it left no unverified account holding the '
          'address' + _WALKED),
    field('engineering_runs_complete', 'boolean', _FIN, 'Erasure jobs: that walk left no engineering run naming '
          'the person under way or held by a child run'),
    field('engineering_runs_walked', 'boolean', _FIN, "Erasure jobs: the engineering actors' walk took a step "
          '(only ever `true`)'),
    field('participants_resolution', 'map', ('erasure_resolution',), "Erasure jobs: `{by, at, reason}`: an admin's "
          'resolution of an unfinished participants part (`by` their Cognito sub, `reason` as they typed it)',
          pii='personal'),
    # the lineage marks
    field('review_registries', 'string', _FIN, "Erasure jobs: the `registries` phase's result",
          values=(REGISTRIES_COMPLETE, REGISTRIES_NOT_BACKFILLED, REGISTRIES_INCOMPLETE)),
    field('lineage_owed', 'boolean', _FIN, "Erasure jobs: the run owes its deployment lineage marks (`JOB#retention` "
          '/ `LINEAGE_OWED`)'),
    field('incomplete_reason', 'string', _OWE, 'Erasure jobs: why the marks are owed, in English'),
    field('lineage_owed_reason', 'string', _OWE, 'Erasure jobs: why the marks are owed, as a code',
          values=OWED_CODES),
    field('lineage_owed_mode', 'string', _FIN, "Erasure jobs: the owing run's mode (which later run makes the "
          'marks)', values=OWED_MODES),
    field('lineage_owed_replayed', 'boolean', _FIN, 'Erasure jobs: the run replayed what an earlier run owed'),
    field('lineage_owe_retry_queued', 'boolean', _FIN, 'Erasure jobs: its owe failed and a retry was queued'),
    # what is left to an admin
    field('files_needing_review', 'map', _FIN, 'Erasure jobs: `{count, keys, more}`: the kept whole-file uploads and '
          'import folders holding erased rows (S3 keys built from ids and dates)'),
    field('files_not_checked', 'map', _FIN, 'Erasure jobs: `{count, keys, more}`: the product documents the erasure '
          'could not judge'),
    field('engineering_runs_holding', 'map', _FIN, 'Erasure jobs: `{count, keys, more}`: the live child runs (their '
          'ids) that held an ended engineering run the erasure reached'),
)
