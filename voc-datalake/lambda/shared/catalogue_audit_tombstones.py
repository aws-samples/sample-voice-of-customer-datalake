"""The tombstones' own attributes in ``voc-aggregates`` (8.00.00, G140; TENETS.md D1, D5, D7).

A tombstone is the record, put before the change, of something an erasure, a retention window or a workspace's hard
delete removed or de-identified: ``AUDIT#tombstone#{source}`` (a deleted feedback item or Radar review, its kept
Silver versions, a rewritten whole file, a Silver PII rewrite try) and the named partitions of the other stores
(``accounts``, ``memory``, ``workspace_projects`` …). Never content: ids, the run, the legal basis and the time. The
attributes every audit row may share (``pk``, ``kind``, ``mode``, ``source``, ``legal_basis`` …) are in
shared/catalogue_audit.py, which imports ``TOMBSTONE_STEPS`` and ``TOMBSTONE_FIELDS`` from here (one dataset,
``audit``). shared/test/test_data_catalogues.py fails when a writer stores an attribute that has no entry.
"""
from __future__ import annotations

from typing import Final

from shared.catalogue_kit import field
from shared.feature_requests_raw import FEATURE_REQUESTS_SOURCE
from shared.pii_silver_rewrite import MODE as PII_SILVER_REWRITE
from shared.retention import STORE_CONVERSATIONS, STORE_FEEDBACK, STORE_MEMORY, STORE_RADAR

#: The tombstones' writers, in an erasure's phase order, then the hard delete's (merged into the dataset's ``steps``).
TOMBSTONE_STEPS: Final[dict[str, str]] = {
    'item_tombstone': "voc-retention: one tombstone per deleted feedback item or Radar review, before its delete "
                      '(jobs/retention/copies.py `write_tombstones`)',
    'silver_tombstone': "voc-retention: a kept Silver version of an erased item, before its delete "
                        '(jobs/retention/silver_history.py)',
    'file_rewrite': 'voc-retention: a whole-file upload rewritten without the erased records, its state before and '
                    'after (jobs/retention/file_rewrite.py)',
    'silver_rewrite': "voc-retention's Silver PII rewrite: each try's record, put once (jobs/retention/"
                      'silver_redaction.py)',
    'person_own_data': "An erasure by email: the person's own conversations and personal memories, each before its "
                       'delete (jobs/retention/person_own_data.py)',
    'members': "An erasure by email: a workspace membership's email and name removed (jobs/retention/members.py)",
    'project_people': "An erasure by email: a project row's attempt and outcome, a pin's and a product row's too "
                      '(jobs/retention/project_people.py, pins.py, product_text.py)',
    'saved_links': "An erasure by email: a migration's saved review link de-identified (jobs/retention/"
                   'saved_links.py)',
    'accounts': "An erasure by email: the intent to delete the person's accounts, once (jobs/retention/accounts.py)",
    'ballots': "An erasure: the prioritization boards' and room votes' ballots, the walk's start and outcome "
               '(jobs/retention/board_ballots.py, room_ballots.py)',
    'plan_caps': "An erasure by email: a plan approver's cap row, before its delete (jobs/retention/"
                 'plan_approvers.py)',
    'form_tests': "A feedback form's test response, before its delete (jobs/retention/form_tests.py)",
    'asks': "An erasure by email: an ask's sender address removed (jobs/retention/participants.py)",
    'boards': "An erasure: a board request, a +1, a removed field, an audience address and a +1 delete record's id "
              '(jobs/retention/boards.py, board_audiences.py, support_audit_ids.py)',
    'email_copies': "The email inbox's original and raw copy of an item, before their delete "
                    '(jobs/retention/email_copies.py)',
    'gone_copies_tombstone': "An operator's `erase_gone_copies` job: a migration copy of a gone source, before its "
                             'delete (jobs/retention/gone_copies.py)',
    'workspace_delete': "A workspace's hard delete: each feedback item and memory, put only if new "
                        '(jobs/workspace_delete/sweeps.py, shared/ws_repo.py `WorkspaceTombstones`)',
}

#: Every tombstone writer (the attributes each one stores: copies.py ``tombstone_record`` and its callers).
TOMBSTONE_WRITERS: Final = tuple(TOMBSTONE_STEPS)
#: The writers whose records name a de-identification or a deletion's stage (``action``).
_ACTION_WRITERS: Final = ('file_rewrite', 'silver_rewrite', 'members', 'project_people', 'saved_links', 'accounts',
                          'ballots', 'asks', 'boards')

#: ``action``: copies.py ``DEIDENTIFY_TIME_FIELDS`` (an attempt, its outcome), the accounts' and ballots' stages
#: (accounts.py, board_ballots.py ``record_stage``), file_rewrite.py's ``rewrite``, shared/pii_silver_rewrite.py's mode.
TOMBSTONE_ACTIONS: Final = ('deidentifying', 'deidentified', 'erasing', 'erased', 'rewrite', PII_SILVER_REWRITE)
#: ``store``: where the deleted or changed thing lived (shared/retention.py's four, then each writer's own).
TOMBSTONE_STORES: Final = (STORE_FEEDBACK, STORE_RADAR, STORE_MEMORY, STORE_CONVERSATIONS, 'silver', 'raw_file',
                           'email_copies', 'form_test', 's3', 'agents', 'participants', FEATURE_REQUESTS_SOURCE,
                           'accounts', 'prioritization', 'workspace_members', 'workspace_projects',
                           'deployment_projects', 'migration_saved_links')
#: ``state``: a whole file's rewrite (file_rewrite.py ``REWRITING``, ``REWRITTEN``).
REWRITE_STATES: Final = ('rewriting', 'rewritten')
#: ``family``: the object family of a migration copy (gone_copies.py ``DELETABLE``).
COPY_FAMILIES: Final = ('raw', 'silver')

#: The sort keys of the tombstone partitions (shared/catalogue_audit.py's ``sk`` meaning).
TOMBSTONE_SORT_KEYS: Final[str] = (
    '`AUDIT#tombstone#{source}`: `{feedback_id}` (a workspace item: `{ws}#{feedback_id}`), '
    '`[{ws}#]{feedback_id}#silver#{file}`, `[{ws}#]{feedback_id}#pii_silver#{stamp_at}#{try}`, '
    '`[{ws}#]rewrite#{run_id}#{key digest}`; `memory` and `conversations`: `[{ws}#]{sub sha256}#{row sk}` (a hard '
    'delete: `{ws}#{memory_id}`); `workspace_members`: `{ws}#{sub}#{job}`; `workspace_projects` and '
    '`deployment_projects`: `[{ws}#]{kind}#{ref}#{job}` and `…#done`; `migration_saved_links`: '
    '`link#{id digest}#{job}` and `…#done`; `migration_copy`: `{ws}#{family}#{HMAC of the copy key}`; `accounts`: '
    '`{job}`; `prioritization`: `[{ws}#]ballots#{job}` or `room#{job}`, and `…#done`; `agent_plan_caps`: '
    '`{sub sha256}#META`; `feedback_form`: `[{ws}#]test#{response_id}`; `asks`: `[{ws}#]{ask_id}`; '
    '`feature_requests`: `{request_id}`, `[{ws}#]{new support id}`, `{request_id}#{contact|reporter|free}#{token}`, '
    '`[{ws}#]{board_id}#audience#{job}` (before 8.00.00\'s fix wave `{board_id}#audience#{random token}`, kept as '
    'written), `[{ws}#]audit#{new reference}`; `email_intake`: `[{ws}#]original#{item_id}` and '
    '`rawcopy#{item_id}`'
)

_FEEDBACK_IDS: Final = ('item_tombstone', 'silver_tombstone', 'silver_rewrite', 'workspace_delete')
_REWRITE: Final = ('file_rewrite',)
_PII: Final = ('silver_rewrite',)
_BOARDS: Final = ('boards',)

TOMBSTONE_FIELDS: Final = (
    # every tombstone
    field('store', 'string', TOMBSTONE_WRITERS, 'Tombstones: the store the deleted or changed thing lived in',
          values=TOMBSTONE_STORES),
    field('action', 'string', _ACTION_WRITERS, "Tombstones that record a step rather than a removal: a "
          "de-identification's attempt and outcome, the accounts' and ballots' stages, a file's or Silver's rewrite "
          '(a removal names its `kind` instead)', values=TOMBSTONE_ACTIONS),
    field('deidentified_at', 'string', ('members', 'project_people', 'saved_links', 'asks', 'boards'),
          'Tombstones of a de-identification (`action` `deidentified`): when it was done; the row was kept'),
    # the deleted or changed thing
    field('feedback_id', 'string', _FEEDBACK_IDS, "Item, Silver and Silver PII tombstones and the hard delete's "
          "item tombstones: the feedback item's id"),
    field('memory_id', 'string', ('workspace_delete',), "The hard delete's memory tombstones: the deleted memory's "
          'id'),
    field('key', 'string', _REWRITE, "A rewritten whole file: its S3 key (built from ids and dates; an import's "
          "may carry the uploaded file's name)", pii='derived_text'),
    field('rows_removed', 'number', _REWRITE, 'A rewritten whole file: how many records it left out'),
    field('state', 'string', _REWRITE, "A rewritten whole file: the rewrite's progress (the same key put twice)",
          values=REWRITE_STATES),
    field('family', 'string', ('gone_copies_tombstone',), "A migration copy's object family", values=COPY_FAMILIES),
    field('covered_by', 'map', ('gone_copies_tombstone',), "A migration copy: `{pk, sk, mode?, field?}`, the source's "
          'tombstone or whole-source run that justifies its delete'),
    field('response_id', 'string', ('form_tests',), 'A deleted test response: its id'),
    field('form_id', 'string', ('form_tests',), 'A deleted test response: the form it belonged to'),
    field('ask_id', 'string', ('asks',), "An ask whose sender's address was cleared: its id"),
    field('feature_request_id', 'string', _BOARDS, '`feature_requests` records: the board request it is about'),
    field('support_id', 'string', _BOARDS, "A re-keyed +1's record: its new id (never the email-derived old one)"),
    field('board_id', 'string', _BOARDS, "An audience address's record: the board that lost it"),
    # a Silver PII rewrite try
    field('fields', 'list', _PII, 'A Silver PII rewrite try: the attributes its passes changed'),
    field('recheck_fields', 'list', _PII, 'A Silver PII rewrite try: the attributes it was asked to check'),
    field('window_from', 'string', _PII, "A Silver PII rewrite try: the kept versions' window start (empty: from the "
          'first)'),
    field('window_to', 'string', _PII, "A Silver PII rewrite try: the window's end"),
    field('stamp_at', 'string', _PII, 'A Silver PII rewrite try: the stamp of the request it answers'),
    field('try', 'number', _PII, "A Silver PII rewrite try: the request's try number"),
    field('versions', 'number', _PII, 'A Silver PII rewrite try: how many kept versions it rewrote'),
    field('versions_left', 'number', _PII, 'A Silver PII rewrite try: how many it could not read and left'),
    field('rewritten_at', 'string', _PII, 'A Silver PII rewrite try: when its record was written'),
)
