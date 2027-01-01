"""Every attribute an ``AUDIT#`` row of ``voc-aggregates`` may store (8.00.00, G140; TENETS.md D1, D4, D5, D7).

The deployment's audit trail: voc-retention's run rows (``AUDIT#retention``, ``AUDIT#retention_started``), the
platform-admin changes, the model checks, a scope's default PII policy, an erasure's resolutions and lifts, the REST
writes of the settings and forms APIs (``AUDIT#write#{day}``), the deletes recorded before they run
(``AUDIT#delete``) and the tombstones (``AUDIT#tombstone#…``, their own attributes in
shared/catalogue_audit_tombstones.py). No writer sets a ``ttl``: an audit row is kept for good, and the audit-row
guard (lib/utils/audit-row-guard.ts) lets no role change or remove one. A workspace's own audit is
``AUDIT#WS#{ws}`` in voc-workspaces (``ELSEWHERE``). shared/test/test_data_catalogues.py fails when a writer stores an
attribute that has no entry here. Allowed values are read from the code that enforces them.
"""
from __future__ import annotations

from typing import Final

from shared import delete_audit, erased_addresses, erasure_resolution, start_outcome, write_audit
from shared.agent_memory_lifts import AUDIT_KIND as AGENT_MEMORY_LIFT_KIND
from shared.app_feedback_tag import FEEDBACK_FORM_SOURCE
from shared.catalogue_audit_tombstones import TOMBSTONE_FIELDS, TOMBSTONE_SORT_KEYS, TOMBSTONE_STEPS, TOMBSTONE_WRITERS
from shared.catalogue_jobs_erasure import DEPLOYMENT_FOUND_VALUES, GONE_COPIES_COUNTERS, OWED_MODES, WAITING_FOR_VALUES
from shared.catalogue_kit import Dataset, DatasetField, elsewhere, field
from shared.email_intake_settings import EMAIL_INTAKE_SOURCE
from shared.erased_items import KINDS as REMOVAL_KINDS
from shared.erasure_accounts import PLATFORM_ADMIN_AUDIT_PK
from shared.feature_requests_raw import FEATURE_REQUESTS_SOURCE
from shared.lineage_owed import OWED_CODES, REGISTRIES_COMPLETE, REGISTRIES_INCOMPLETE, REGISTRIES_NOT_BACKFILLED
from shared.participants_asks import SENDER_EMAIL_FIELD
from shared.pii_silver_rewrite import MODE as PII_SILVER_REWRITE
from shared.retention import (
    ERASURE_OPTIONAL_COUNTERS,
    GUARD_MALFORMED_COUNTER,
    INDEX_KEPT_COUNTER,
    NOT_ERASED_COUNTER,
    REQUEST_FIELDS,
    RETENTION_AUDIT_PK,
    STORE_CONVERSATIONS,
    STORE_MEMORY,
    UNKNOWN_SOURCE,
)
from shared.source_profiles import PII_POLICIES
from shared.ws_repo import TOMBSTONE_PARTITION_PREFIX

_T: Final = TOMBSTONE_PARTITION_PREFIX
#: The tombstone partitions named for a store or a job's records (beside the sources' ``{source}``): each writer's
#: ``SOURCE`` / ``STORE_*`` in jobs/retention/ (accounts.py, members.py, project_people.py, saved_links.py,
#: gone_copies.py, board_ballots.py, plan_approvers.py, participants.py), and shared/'s.
NAMED_TOMBSTONES: Final = ('accounts', STORE_MEMORY, STORE_CONVERSATIONS, 'workspace_members', 'workspace_projects',
                           'deployment_projects', 'migration_saved_links', 'migration_copy', 'prioritization',
                           'agent_plan_caps', 'asks', FEATURE_REQUESTS_SOURCE, FEEDBACK_FORM_SOURCE,
                           EMAIL_INTAKE_SOURCE, UNKNOWN_SOURCE)

#: Every ``AUDIT#`` partition of voc-aggregates (``AUDIT#source_default`` has a workspace form, ``WS#{ws}#`` before it).
PARTITIONS: Final[tuple[str, ...]] = (
    RETENTION_AUDIT_PK, 'AUDIT#retention_started', PLATFORM_ADMIN_AUDIT_PK, 'AUDIT#model_check', 'AUDIT#source_default',
    erasure_resolution.AUDIT_PK, f'{write_audit.DEPLOYMENT_AUDIT_PREFIX}{{day}}', delete_audit.AUDIT_PK,
    f'{_T}{{source}}', *(f'{_T}{name}' for name in NAMED_TOMBSTONES),
    f'{erased_addresses.PK_PREFIX}{{address_hash}}',
)
#: ``AUDIT#`` partitions the code writes to another table only (``AUDIT#delete`` and ``AUDIT#write#{day}`` are in
#: voc-projects, voc-participants, voc-feature-requests, voc-conversations and voc-engineering too: listed above).
ELSEWHERE: Final[dict[str, str]] = {
    'AUDIT#WS#{ws}': 'voc-workspaces',
    'AUDIT#workspace-deletes': 'voc-workspaces',
    'AUDIT#product_context': 'voc-projects',
    'AUDIT#engineering': 'voc-agents',
    # (8.00.00, stream A2) the repository connections' audit (engineering/connectors/connections.py audit_partition)
    'AUDIT#engineering#connections': 'voc-agents',
    # (8.00.00, stream A3) the engineering settings' history since (shared/engineering_settings_rows.py history_put)
    'AUDIT#engineering#settings#engineering': 'voc-agents',
    'AUDIT#engineering#settings#engineering_setup': 'voc-agents',
    # (8.00.00, stream A4) an agent's pause and resume history since (shared/agents_store.py agent_history_partition)
    'AUDIT#agent#{agent}': 'voc-agents',
    'AUDIT#tombstone#participant': 'voc-participants',
    'AUDIT#migration_unsubscribe': 'voc-participants',
    'AUDIT#tombstone#agent_memory_person': 'voc-engineering',
    'AUDIT#tombstone_lift#agent_memory_person': 'voc-engineering',
    # (8.00.00) under an engineering scope's WS#<scope># (the deployment's engineering scope, default, or a workspace's):
    # the broker's host writes' audit (decision #9, engineering/connectors/records.py hostwrite_pk: the claims'
    # partition's family and id after it) and (stream A3) the skills' and Registry cards' history
    # (engineering/skills/store.py, engineering/registry/cards.py _log_pk)
    'AUDIT#hostwrite#{family}#{id}': 'voc-engineering',
    'AUDIT#engineering#skill#{connection}#{role}': 'voc-engineering',
    'AUDIT#engineering#card#{card}': 'voc-engineering',
    # (stream A4) a connection's knowledge decisions' log (engineering/knowledge/store.py knowledge_log_pk)
    'AUDIT#engineering#knowledge#{connection}': 'voc-engineering',
    # (stream A4) the agents' memory's people's decisions (engineering/agent_memory/store.py _log_pk)
    'AUDIT#engineering#memory#REPO#{connection}': 'voc-engineering',
    'AUDIT#engineering#memory#ROLE#{connection}#{role}': 'voc-engineering',
    # (stream A5) a run's history rows since (engineering/run_history.py history_pk: its status changes, a person's
    # signals and caps raises, its board's task moves; who made each and a person's typed note are rows of the run's
    # own partition, its actor and note rows, since stream R3A)
    'AUDIT#engineering#run#{run}': 'voc-engineering',
}

#: The writers (the served catalogue's ``steps``): voc-retention's runs, the API routes', then the tombstones'.
STEPS: Final[dict[str, str]] = {
    'retention_started': "An erasure's started row, once, before its first phase (jobs/retention/erasure_audit.py "
                         '`write_started`)',
    'erased_address': "An erasure by email's start and end under the address's hash, which the conductor reads "
                      'before an approved plan write runs (shared/erased_addresses.py `record`)',
    'retention_run': "voc-retention's run row at a run's end or failure (jobs/retention/runs.py `write_audit`; a "
                     "workspace job's review lists counted only, jobs/retention/review_lists.py)",
    'gone_copies_run': "An operator's `erase_gone_copies` job's run row (jobs/retention/gone_copies.py `_finish`)",
    'platform_admin': 'A grant or revoke of `platform-admins`, before it (api/users_handler.py '
                      "`_audit_platform_admin`; an erasure's account delete, shared/erasure_accounts.py)",
    'model_check': "POST /settings/model/check: an admin's Check again (api/settings_handler.py `start_model_check`)",
    'source_default': "PUT /settings/sources: a change of the scope's default PII policy, in one transaction with "
                      'the profiles (api/settings_handler.py `_audit_row`)',
    'erasure_resolution': "An admin's resolution of an erasure's unfinished participants part "
                          '(shared/erasure_resolution.py)',
    'memory_lift': "An admin's lift of an agents' memory refusal (shared/erasure_lift.py, shared/agent_memory_lifts.py)",
    'write_audit': "An accepted REST write of the settings and forms APIs (shared/write_audit.py's middleware), and "
                   "a room vote's open or close (api/ballots_handler.py, `record_scoped_write`)",
    'delete_record': "A deployment delete recorded before it runs: a feedback form, its test responses, a source's "
                     "validation trail, a design reference's copies (shared/delete_audit.py, from the forms, logs and "
                     'settings APIs)',
    'delete_script': "An operator script's delete record: a CSV links redrive batch, an orphan or moved ballot "
                     '(scripts/retention/redrive_csv_links.py, scripts/projects/remove_orphan_ballots.py, '
                     'move_ballots.py)',
    **TOMBSTONE_STEPS,
}

#: ``kind``: each row kind's (shared/'s constants and the routes' own), a removal tombstone's (shared/erased_items.py
#: ``KINDS``) and a step record's (project_people.py, pins.py, product_text.py, saved_links.py, accounts.py,
#: board_ballots.py, room_ballots.py, support_audit_ids.py).
AUDIT_KINDS: Final = (
    'platform_admin_grant', 'platform_admin_revoke', 'model_check.start', 'source_default_pii',
    erasure_resolution.AUDIT_KIND, AGENT_MEMORY_LIFT_KIND, write_audit.WRITE_KIND, 'feedback_form',
    'feedback_form_test_responses', 'validation_logs', 'design_reference_copies', 'csv_links_redrive',
    'prioritization_ballot', *sorted(REMOVAL_KINDS), 'thread', 'link', 'project', 'persona', 'pin',
    'product_product_doc', 'product_proposal', 'product_context', 'saved_link', 'accounts', 'board_ballots',
    'room_ballots', 'delete_record_id',
)
#: ``mode``: a run's (jobs/retention/runs.py, gone_copies.py ``MODE``) and the hard delete's (sweeps.py ``MODE``).
AUDIT_MODES: Final = ('retention', 'erase', 'erase_gone_copies', 'workspace_delete', PII_SILVER_REWRITE)
#: ``field``: an erasure's (shared/retention.py ``REQUEST_FIELDS``), then the attribute a tombstone says was removed.
AUDIT_FIELD_NAMES: Final = (*REQUEST_FIELDS, SENDER_EMAIL_FIELD, 'contact_email', 'reporter_email', 'reporter_name',
                            'free_text', 'audience.emails')
#: ``via``: how a platform-admin change was made (api/users_handler.py's calls, shared/erasure_accounts.py).
PLATFORM_ADMIN_VIAS: Final = ('demotion', 'delete', 'platform_admin_route', 'erasure')
#: ``outcome``: a Check again's (shared/start_outcome.py).
CHECK_OUTCOMES: Final = (start_outcome.STARTED, start_outcome.UNDER_WAY, start_outcome.NOT_STARTED)
#: ``review_lists_in``: where a workspace job's review lists went (jobs/retention/review_lists.py).
REVIEW_LISTS_PLACES: Final = ('workspace_audit', 'workspace_job_row')
#: The optional counters an erasure resolution's row also keeps (shared/erasure_resolution.py ``_COUNTS``).
_RESOLUTION_COUNTS: Final = frozenset({NOT_ERASED_COUNTER, INDEX_KEPT_COUNTER, GUARD_MALFORMED_COUNTER})

_RUN: Final = ('retention_run',)
_RUNS: Final = ('retention_started', 'retention_run')
_ALL_RUNS: Final = (*_RUNS, 'gone_copies_run')
_DEL: Final = ('delete_record', 'delete_script')
_SCRIPT: Final = ('delete_script',)
_RES: Final = ('erasure_resolution',)
_LIFT: Final = ('memory_lift',)
_W: Final = ('write_audit',)
_SD: Final = ('source_default',)
_TOMBSTONE_REMOVALS: Final = ('item_tombstone', 'silver_tombstone', 'person_own_data', 'plan_caps', 'form_tests',
                              'email_copies', 'workspace_delete')
_TOMBSTONE_RECORDS: Final = ('project_people', 'saved_links', 'accounts', 'ballots', 'boards')
#: The tombstones that carry the run's id, job and legal basis (copies.py ``tombstone_record`` and the hard delete's
#: ``_record``; a Silver PII rewrite try is the deployment's own rule, no run's).
_RUN_TOMBSTONES: Final = tuple(name for name in TOMBSTONE_WRITERS if name != 'silver_rewrite')
#: The tombstones whose time is ``deleted_at``: a removal's, a stage's (``erasing``, ``erased``) and a rewrite's.
_DELETED_AT: Final = (*_TOMBSTONE_REMOVALS, 'file_rewrite', 'accounts', 'ballots', 'gone_copies_tombstone')
_EVERY: Final = tuple(STEPS)
_ROW_KINDS: Final = ('platform_admin', 'model_check', 'source_default', 'erasure_resolution', 'memory_lift',
                     'write_audit', *_DEL, *_TOMBSTONE_REMOVALS, *_TOMBSTONE_RECORDS)
_AT: Final = ('platform_admin', 'model_check', 'source_default', 'erasure_resolution', 'write_audit', 'erased_address')
_ERASED: Final = ('erased_address',)
_WALKED: Final = ' (an erasure by email that walked it only)'


def _optional_counter(name: str) -> DatasetField:
    """A run row's optional counter, and on an erasure resolution's row the three it keeps whatever their value."""
    if name in _RESOLUTION_COUNTS:
        return field(name, 'number', (*_RUN, *_RES), f'Run rows: how many {name.replace("_", " ")}, once above 0; '
                     'erasure resolutions: as the job row had it (0 included)')
    return field(name, 'number', _RUN, f'Run rows: how many {name.replace("_", " ")} (shared/retention.py names each); '
                 'written once above 0')


FIELDS: Final = (
    # keys
    field('pk', 'string', _EVERY, 'The audit partition: one of those listed (`AUDIT#source_default` of a workspace: '
          '`WS#{ws}#` before it; voc-engineering\'s `AUDIT#hostwrite#…` and `AUDIT#engineering#…`: their engineering '
          'scope\'s `WS#{scope}#` before them; voc-agents\' `AUDIT#engineering`, `AUDIT#engineering#connections`, '
          '`AUDIT#engineering#settings#…` and `AUDIT#agent#{agent}`: the deployment\'s as named, a workspace\'s with '
          '`WS#{ws}#` before them)' + elsewhere(ELSEWHERE), always=True, key=True, values=PARTITIONS),
    field('sk', 'string', _EVERY, '`AUDIT#retention`: `{finished_at}#{run_id}`; `AUDIT#retention_started`: '
          '`{started_at}#{run_id}`; `AUDIT#platform-admins`, `AUDIT#model_check`, `AUDIT#source_default` and '
          '`AUDIT#write#{day}`: `{at}#{random hex}`; `AUDIT#erasure_resolutions`: the job id `er_{12 hex}`, or '
          '`agent_memory_lift#{lifted_at}#{lift_id}`; `AUDIT#erased_address#{address_hash}`: `{at}#{run_id}#{event}`; '
          '`AUDIT#delete`: `{kind}#[{ws}#]{record id}` (written once) or '
          f'`{{iso}}#{{uuid hex}}` (one per delete); {TOMBSTONE_SORT_KEYS}. Personal where it holds a raw sub: a '
          "membership tombstone's and a script's ballot record's", pii='personal', always=True, key=True),
    # what every kind of row may say
    field('kind', 'string', _ROW_KINDS, "The row's kind: a platform-admin change, a check, a write, a delete's kind, "
          "a removal tombstone's (`request`, `source`, `retention`) or a step record's (run rows and step tombstones "
          'that name an `action` alone have none)', values=AUDIT_KINDS),
    field('mode', 'string', (*_ALL_RUNS, *TOMBSTONE_WRITERS), "Run rows and tombstones: the run's mode",
          values=AUDIT_MODES),
    field('status', 'string', (*_ALL_RUNS, 'write_audit'), 'Run rows: `started`, `completed` or `failed`; '
          '`AUDIT#write#` rows: the HTTP status, a number'),
    field('run_id', 'string', (*_ALL_RUNS, *_RUN_TOMBSTONES, *_ERASED), 'Run rows, tombstones and the erased '
          'addresses: the run (12 hex; the hard '
          'delete: `delete-{ws}`); a Silver PII rewrite try has none'),
    field('job_id', 'string', (*_ALL_RUNS, 'erasure_resolution', *_RUN_TOMBSTONES), 'The erasure job (`er_…`, a '
          'gone-copies job `eg_…`) a run, resolution or tombstone belongs to, when it has one'),
    field('workspace_id', 'string', (*_ALL_RUNS, *TOMBSTONE_WRITERS, *_ERASED), "Run rows and the erased addresses: "
          "the one workspace a job named; tombstones: a workspace's row (its id is also in most sort keys)"),
    field('event', 'string', _ERASED, "The erased addresses: the run's `started` or `finished`, or `alive` (a later "
          'invocation of the run claimed its job)',
          values=(erased_addresses.STARTED, erased_addresses.ALIVE, erased_addresses.FINISHED)),
    field('source', 'string', (*_RUNS, *TOMBSTONE_WRITERS), "Run rows: a job's single source; tombstones: the "
          "partition's source (an item's `source_platform`, or the named store)"),
    field('field', 'string', (*_RUNS, 'erasure_resolution', 'asks', 'boards'), 'Run rows and resolutions: what the '
          'erasure matches by; `asks` and `feature_requests` tombstones: the attribute removed',
          values=AUDIT_FIELD_NAMES),
    field('legal_basis', 'string', (*_RUNS, 'erasure_resolution', *_RUN_TOMBSTONES), 'Why the data may be erased, '
          "as the admin typed it (a tombstone: its run's or source's; a Silver PII rewrite try has none)",
          pii='derived_text'),
    field('reason', 'string', (*_RES, *_LIFT, 'delete_script', 'silver_rewrite'), "Resolutions and lifts: the admin's "
          "reason as typed; a script's delete: its fixed reason; a Silver PII rewrite try: `pii_check`",
          pii='derived_text'),
    field('actor', 'map', ('platform_admin', 'model_check', 'write_audit', *_DEL, 'silver_rewrite'), 'Who acted: '
          '`{sub, kind[, plan_id]}` (a room vote: `{kind}` alone; a script: its operator id); `AUDIT#platform-admins`: '
          "a string, the caller's Cognito sub or `erasure:{job}`", pii='personal'),
    field('target', 'map', ('platform_admin', 'write_audit', *_DEL), "What was acted on: `AUDIT#write#` and "
          "`AUDIT#delete` rows: `{name: id}` (a route's ids, a started `job_id`, a script's `workspace`, a ballot's "
          "`reviewer`); `AUDIT#platform-admins`: a string, the target's Cognito sub", pii='personal'),
    field('by', 'map', (*_SD, *_RES), "Who: `AUDIT#source_default` `{sub, kind[, plan_id]}`; an erasure resolution: "
          "a string, the admin's Cognito sub", pii='personal'),
    field('at', 'string', _AT, 'When the row was written (ISO 8601)'),
    field('started_at', 'string', (*_ALL_RUNS, 'project_people', 'saved_links'), "Run rows: the run's start; a "
          "de-identification's attempt (`deidentifying`): when it began"),
    field('finished_at', 'string', ('retention_run', 'gone_copies_run'), "Run rows: the run's end"),
    field('deleted_at', 'string', (*_DEL, *_DELETED_AT), 'Delete records and tombstones of a removal or a '
          "stage: when it was recorded, before the delete"),
    # voc-retention's runs
    field('value_hash', 'string', _RUNS, 'Run rows: the sha256 of the erased value (never the value)'),
    field('address_hash', 'string', _RUNS, 'Run rows of an erasure by email: the sha256 of the address, trimmed '
          'and lower-cased'),
    field('job_workspace_id', 'string', _RUNS, "Run rows: the workspace whose job row a deployment-scope run is"),
    field('as_deployment_of', 'string', _RUNS, "Run rows: the marked default workspace a deployment-scope run stood "
          'in for'),
    field('scanned', 'number', _RUN, 'Run rows: the items read'),
    field('deleted_items', 'number', _RUN, 'Run rows: the feedback items deleted'),
    field('deleted_objects', 'number', _RUN, 'Run rows: the S3 objects deleted'),
    field('deleted_radar_items', 'number', _RUN, 'Run rows: the Radar reviews deleted'),
    field('artifacts_marked', 'number', _RUN, 'Run rows: the project artifacts whose citations lost an erased id'),
    *(_optional_counter(name) for name in ERASURE_OPTIONAL_COUNTERS),
    *(field(name, 'number', ('gone_copies_run',), f'Gone-copies run rows: how many {name.replace("_", " ")}')
      for name in GONE_COPIES_COUNTERS),
    field('cutoffs', 'map', _RUN, 'Retention window runs: `{source: YYYY-MM-DD}`, the first day each source keeps'),
    field('legal_bases', 'map', _RUN, "Retention window runs: `{source: basis}`, each source profile's legal basis",
          pii='derived_text'),
    field('erased_sources', 'list', _RUN, 'Run rows: the sources the run deleted from (lineage reads their '
          'tombstones)'),
    field('skipped', 'string', _RUN, 'Run rows: why a run did nothing', values=WAITING_FOR_VALUES),
    field('error', 'string', ('retention_run', 'gone_copies_run'), "A failed run's message (the code's own words)"),
    field('deployment_projects_walked', 'boolean', _RUN, "Run rows: the deployment's erasure by email walked its own "
          'projects'),
    field('pins_walked', 'boolean', _RUN, 'Run rows: that walk also reached every prototype pin'),
    field('deployment_rows_found', 'string', _RUN, 'Run rows: how that walk found the rows',
          values=DEPLOYMENT_FOUND_VALUES),
    field('participants_walked', 'boolean', _RUN, "Run rows: an erasure by email's participants phase ended"),
    field('participants_complete', 'boolean', _RUN, 'Run rows: nobody refused, no index row kept, nothing malformed'),
    field('agent_memory_walked', 'boolean', _RUN, "Run rows: the agents' memory phase ended" + _WALKED),
    field('agent_memory_complete', 'boolean', _RUN, 'Run rows: it left no unverified account holding the address'
          + _WALKED),
    field('board_ballots_walked', 'boolean', _RUN, "Run rows: the prioritization ballots' phase ended" + _WALKED),
    field('board_ballots_complete', 'boolean', _RUN, 'Run rows: it left no unverified account holding the address'
          + _WALKED),
    field('engineering_runs_complete', 'boolean', _RUN, 'Run rows: that walk left no engineering run naming the person '
          'under way or held by a child run'),
    field('engineering_runs_walked', 'boolean', _RUN, "Run rows: the engineering actors' walk took a step (only "
          '`true`)'),
    field('review_registries', 'string', _RUN, "Run rows: the `registries` phase's result",
          values=(REGISTRIES_COMPLETE, REGISTRIES_NOT_BACKFILLED, REGISTRIES_INCOMPLETE)),
    field('lineage_owed', 'boolean', _RUN, 'Run rows: the run owes its deployment lineage marks'),
    field('incomplete_reason', 'string', _RUN, 'Run rows: why the marks are owed, in English'),
    field('lineage_owed_reason', 'string', _RUN, 'Run rows: why the marks are owed, as a code', values=OWED_CODES),
    field('lineage_owed_mode', 'string', _RUN, "Run rows: the owing run's mode", values=OWED_MODES),
    field('lineage_owed_replayed', 'boolean', _RUN, 'Run rows: the run replayed what an earlier run owed'),
    field('lineage_owe_retry_queued', 'boolean', _RUN, 'Run rows: its owe failed and a retry was queued'),
    field('files_needing_review', 'map', _RUN, 'Run rows: `{count, keys, more}`, the kept whole-file uploads holding '
          "erased rows (S3 keys; a workspace job's row: `{count, more}`)", pii='derived_text'),
    field('files_not_checked', 'map', _RUN, 'Run rows: `{count, keys, more}`, the product documents the erasure '
          "could not judge (a workspace job's row: `{count, more}`)", pii='derived_text'),
    field('engineering_runs_holding', 'map', _RUN, 'Run rows: `{count, keys, more}`, the live child runs that held a '
          "reached engineering run (a workspace job's row: `{count, more}`)"),
    field('review_lists_in', 'string', _RUN, "A workspace job's run row: where its review lists' keys went",
          values=REVIEW_LISTS_PLACES),
    # a platform-admin change, a check, a default PII policy
    field('via', 'string', ('platform_admin',), 'How a platform-admin change was made', values=PLATFORM_ADMIN_VIAS),
    field('outcome', 'string', ('model_check',), "A Check again's result", values=CHECK_OUTCOMES),
    field('release', 'string', ('model_check',), 'The app release that took the Check again'),
    field('from', 'string', _SD, 'The default PII policy before the change (null when none was set)',
          values=PII_POLICIES),
    field('to', 'string', _SD, 'The default PII policy after it', values=PII_POLICIES),
    field('effective_from', 'string', _SD, "When the new default applies (the change's time)"),
    field('workspace', 'string', _SD, "A workspace's change: its id"),
    # an agents' memory refusal lifted
    field('lift_id', 'string', _LIFT, "The lift's id (16 hex)"),
    field('lifted_by', 'string', _LIFT, "The admin's Cognito sub", pii='personal'),
    field('lifted_at', 'string', _LIFT, 'When it was lifted'),
    field('person_hash', 'string', _LIFT, "The sha256 of the person's Cognito sub"),
    field('tombstone_sk', 'string', _LIFT, "The lifted refusal's tombstone key in voc-engineering"),
    field('tombstone_at', 'string', _LIFT, 'When that refusal was recorded'),
    # a REST write
    field('operation', 'string', _W, 'The route template the write went through (`PUT /settings/brand`)'),
    field('version', 'string', _W, 'The app release that made the write'),
    field('scope', 'string', (*_W, 'workspace_delete'), '`AUDIT#write#` rows: `deployment` or `unattributed`; the '
          "hard delete's memory tombstones: the memory's own scope"),
    # a delete
    field('count', 'number', ('delete_record',), "A form's test responses' or a validation trail's delete: how many "
          'rows it removes'),
    field('test_responses_deleted', 'number', ('delete_record',), "A form's delete: its test responses deleted "
          'with it'),
    *(field(name, 'number', _SCRIPT, f'A CSV links redrive batch: how many {name.replace("_", " ")}')
      for name in ('linked', 'already', 'gone', 'past_the_cap', 'ids')),
    *TOMBSTONE_FIELDS,
)

DATASET: Final = Dataset('audit', 'voc-aggregates', STEPS, FIELDS)
