"""What the retention / erasure worker deletes, and how (``jobs/retention/handler.py``).

The ONLY code path in the platform that deletes customer feedback. It runs in
two opt-in modes and nothing else may call it:

- ``retention``: items of a source whose window sets ``retention_days`` (the platform's row since 7.133.00,
  shared/retention_defaults.py) and whose ``date`` is older than that many days.
- ``erase``: items whose ``author`` (or a form response's ``metadata.submitter_name``) / ``source_id`` /
  ``csv_row_id`` equals a value, or whose ``metadata.email`` / ``metadata.submitter_email`` does —
  optionally within one source. ``field = 'source'`` is the whole-source
  erasure: every item whose ``source_platform`` is the value, then every
  remaining object under ``raw/{source}/`` (``raw_source_prefix``,
  ``delete_raw_prefix_page``), so orphaned archives go too.

A whole-source erasure matches on ``source_platform``, never on the partition
key: an item's ``pk`` is ``SOURCE#{brand_name or source_platform}``
(``processor/handler.py``), so a deployment with a brand name keeps every
plugin's items in ONE brand partition, and a feedback form keeps its own
brand's. Querying ``pk = SOURCE#{source}`` would miss those items, and the
partition alone cannot tell sources apart, so the worker scans with the
``source_platform`` filter exactly like the retention mode does.

An item is removed with DeleteItem (the aggregator's stream REMOVE path moves
its counters) and its per-item raw archive is removed with it, in BOTH layouts
(``shared/raw_versions.py``): every version of the legacy object
``raw/{source}/{y}/{m}/{d}/{stem}.json`` and every object (all versions, all
delete markers) under the item's folder ``raw/{source}/{y}/{m}/{d}/{stem}/``,
whichever of the two its ``s3_raw_uri`` names. A raw object is deleted only
when it is that item's OWN archive: under ``raw/``, in the configured bucket,
outside the whole-upload archives (``csv_upload/``, ``json_upload/``, ``feedback_form/import/`` under its root),
and named after the item's ``source_id`` the way every per-item archive is
(``plugins/_shared/raw_archive``, ``shared/ingest_archive``). An item received again on
a later day (a new ingest-date folder) records that folder since 8.00.00 (``also_archived_on``,
shared/raw_archive_links.py), and each such folder goes with it (``other_archive_folders``); past the record's cap it
is marked ``archived_more`` and its source's folder is listed for review (``unrecorded_archives_folder``); a copy
archived under another stem and skipped because its item is stored under one of its ``alias_ids`` (a Web Reviews
review) records ``{source}/{y}/{m}/{d}/{stem}`` (``also_archived_as``) and goes the same way; an item
stored before 8.00.00 leaves its later folders to the whole-source erasure; a correction (CSV dataset update)
writes into the stored item's own folder, so it goes with the item. A whole-file archive shared by many items
(a CSV / JSON upload, ``csv_upload/`` / ``json_upload/``, a form import's original,
``feedback_form/import/{form_id}/{run}.{ext}``, or a paste's ``manual_import/{y}/{m}/{d}/{job_id}.json``, in either
scope: ``whole_upload_key``) is never an item's own archive. Every row of one deployment CSV / JSON upload is filed
under the one source its upload named, so a whole-source erasure deletes the file (every version,
``delete_whole_upload``), and a deployment paste file or form import original goes with that erasure's sweep of
``raw/manual_import/`` or ``raw/feedback_form/``; any other erasure or retention run leaves a whole file and lists it on its
job / audit row as a file needing review (keys only), because rewriting it without the erased rows would mean
re-parsing a CSV whose column mapping is not stored. Any other key an item points at that is not its own archive (in
its source's folder, named after another item, or outside its scope's root) is listed the same way, never deleted.

Every kept Silver version of a deleted item (``silver/{source}/{feedback_id}/``, the
item's earlier states, ``shared/silver_provenance.py``) goes with it, every object
version (``delete_silver_versions``); a whole-source erasure also sweeps what is left
under ``silver/{source}/`` (``silver_source_prefix``).

A workspace's items (``WS#{ws}#SOURCE#…``, docs/multi-workspace.md) are reached by an erasure by email
(``reaches_workspaces``: the deployment's erasure, made by a deployment admin, erases a person's data wherever it
is; an author, a display name, is not one person everywhere) and by a retention window (the windows are the platform's, since 7.133.00: a workspace's profile sets none, and at
ingestion it carries the platform's window for its source, shared/source_profiles.py ``cached_source_profile_strict``). Such an item's own copies are its workspace's: raw objects under
``ws/{ws}/raw/`` (``raw_root`` of its scope: a key under any other root is never deleted as its own) and Silver
versions under ``ws/{ws}/silver/``. A whole-source erasure, a request about the deployment's own source, leaves them,
and so does an erasure by ``author``, ``source_id`` or ``csv_row_id`` (a display name, or an id unique only within
one source account or upload).

While the migration copies into ``default`` (docs/multi-workspace.md, M2; shared/platform_workspaces.py
``migrating_default``), its object copy holds the deployment's ``raw/`` and ``silver/`` objects at the same keys below
``ws/{d}/`` (``migration_copy_key``), before any item there points at them. So every run that deletes a deployment
item's objects, by any field or by its window, also deletes those copies of them, first (``delete_copied_objects``,
before ``delete_item`` or ``delete_radar_item``); a whole-source erasure also sweeps ``ws/{d}/raw/{source}/`` and
``ws/{d}/silver/{source}/`` and deletes the copy of each CSV / JSON upload it deletes (``delete_whole_upload_copy``);
and a whole file or an originals folder a run lists for review is listed with its copy, when the copy holds a file
(``holds_key``, ``holds_files``). The copy of anything under ``raw/s3_import/`` is only listed, never deleted
(``copy_kept_by_iam``: the worker may not delete a workspace's S3 import originals). A workspace's item never reaches
them: they are the deployment's copies. Its feedback copy (M2h2) puts the deployment's items in default's
``WS#{d}#SOURCE#…`` partitions, so an erasure that stays the deployment's (by author, ``source_id``, ``csv_row_id``,
or of a whole source) reaches those too while default migrates (``erase_filter``'s and ``erase_matches``' ``copy``).

An erasure job that NAMES a workspace (its row's ``workspace_id``, written only by the server from the request's
resolved membership, shared/erasure_scope.py) reaches that workspace's items only (``WS#{ws}#…``, with their copies
under ``ws/{ws}/``), by any field of ``WORKSPACE_ERASE_FIELDS``: inside one workspace an author, a source id and a CSV
row are that team's own values. Never the deployment's items nor another workspace's, an email included: the
workspace's admin answers for their workspace's data only (the deployment's erasure by email still reaches every
workspace). A whole-source erasure of the deployment names no workspace (its source list, lock and prefix sweep are
the deployment's); a workspace's own job may run one too, on that workspace's own sources and folders alone
(``NAMED_ERASE_FIELDS``: any workspace but default its own sources, and default the migration's own once it is its
own; jobs/retention/handler.py ``_named_workspace`` and ``whole_source_targets``).

An S3 import's original file (``{raw root}s3_import/…``, ``plugins/_shared/raw_original.py``, in either scope): since
8.00.00 (G93) each item names it (``import_file_uri``, with its import-history run, ``import_run_id``), so a run that
deletes an S3 import's item (``source_platform`` ``S3 - …``) lists that one file for review
(``import_original_key``); an item stored before names none, and its run lists that scope's originals folder when it
holds any object (``import_originals_prefix``), as it lists a whole-file upload it keeps.

The same filters and deletes reach Radar (``voc-radar``: other brands' reviews,
``STORE_RADAR``): a review, its dedupe marker and its own raw archive.

The erased value is never stored or logged: jobs and audit rows carry its
SHA-256 (``value_hash``, ``shared.digests.sha256_hex``).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Final
from urllib.parse import urlparse

from boto3.dynamodb.conditions import Attr, ConditionBase
from botocore.exceptions import ClientError

from shared.archive_keys import archive_key_stem, is_archive_stem
from shared.dynamo_values import text_in
from shared.dynamodb_errors import is_conditional_check_failure
from shared.logging import logger
from shared.radar_store import content_key, marker_key
from shared.raw_versions import RAW_PREFIX, ItemArchive, parse_item_key, raw_root
from shared.silver_provenance import SILVER_PREFIX, silver_item_prefix
from shared.ws_repo import WORKSPACE_KEY_PREFIX, WorkspaceScope, partition_scope, s3_prefix, ws_table

__all__ = [
    'ERASURE_JOB_COUNTERS',
    'FEEDBACK_SK_PREFIX',
    'STORE_FEEDBACK',
    'STORE_RADAR',
    'UNKNOWN_SOURCE',
    'copy_kept_by_iam',
    'delete_copied_objects',
    'delete_item',
    'delete_key_versions',
    'delete_prefix_versions',
    'delete_prefix_versions_until',
    'delete_radar_item',
    'delete_raw_prefix_page',
    'delete_whole_upload',
    'delete_whole_upload_copy',
    'erase_filter',
    'erase_matches',
    'holds_files',
    'holds_key',
    'import_original_key',
    'import_originals_prefix',
    'is_archive_place',
    'is_deletable_upload',
    'is_upload_file',
    'item_feedback_id',
    'item_scope',
    'item_source',
    'migration_copy_key',
    'object_head',
    'raw_source_prefix',
    'retention_cutoffs',
    'retention_filter',
    'silver_source_prefix',
    'unrecorded_archives_folder',
    'upload_folders',
    'uri_key',
    'whole_upload_key',
]

# The whole-source erasure's field: the value IS a source id (``source_platform``).
SOURCE_FIELD: Final = 'source'
ERASE_FIELDS: Final = ('author', 'source_id', 'csv_row_id', 'email', SOURCE_FIELD)
#: (8.00.00, G85) A room vote's ballot id (the voter's device keeps it; the vote page shows it): the prioritization
#: boards' anonymous ballots of that id, and nothing else (jobs/retention/room_ballots.py). Not an item field: an
#: erasure by it reads no item (``erase_filter`` never sees it), so it is kept apart from ``ERASE_FIELDS``; the
#: settings API takes it beside them (``REQUEST_FIELDS``), in a workspace too.
BALLOT_FIELD: Final = 'ballot_id'
REQUEST_FIELDS: Final = (*ERASE_FIELDS[:-1], BALLOT_FIELD, SOURCE_FIELD)
# The erasure fields that name one person the same wherever their data is: the ones that reach every workspace.
# An email only: an author is a display name, not unique even within one source.
PERSON_FIELDS: Final = ('email',)
# The fields an erasure job that names one workspace may erase by (shared/erasure_scope.py): every field but the
# whole source, which NAMED_ERASE_FIELDS adds. Inside one workspace an author, a source id and a CSV row are that
# workspace's own values.
WORKSPACE_ERASE_FIELDS: Final = ('author', 'source_id', 'csv_row_id', 'email')
# The fields a job that names one workspace erases by: those, and the whole source: for any workspace but default its
# own sources, for ``default`` the migration's own alone, once it is its own (the settings API and the worker each
# check it: shared/erasure_scope.py, jobs/retention/handler.py ``_named_workspace``). Inside a workspace a source's
# items are its own.
NAMED_ERASE_FIELDS: Final = (*WORKSPACE_ERASE_FIELDS, SOURCE_FIELD)
# The partition of erasure job rows in voc-aggregates (Settings starts them, voc-retention runs them).
ERASURE_JOB_PK: Final = 'JOB#erasure'
#: voc-retention's run rows' partition (jobs/retention/runs.py's audit rows; shared/gone_labels.py reads them back),
#: and a job of the migration's default run as the deployment's scope past M3's mark (jobs/retention/handler.py
#: ``_as_the_deployment``): the workspace whose partition holds its job row, kept apart from ``workspace_id``, which
#: the run then drops (7.603.00: one home for both).
RETENTION_AUDIT_PK: Final = 'AUDIT#retention'
JOB_WORKSPACE_FIELD: Final = 'job_workspace_id'
# Every job row's ``sk`` (and ``job_id``) starts with this; the partition's lock rows do not.
ERASURE_JOB_PREFIX: Final = 'er_'
# (7.538.00) A job id's shape, which every erasure id has (a fresh erasure's is its own job id).
ERASURE_ID_RE: Final = re.compile(rf'\A{ERASURE_JOB_PREFIX}[0-9a-f]{{12}}\Z')
# An erasure's own secret (32 random bytes as hex): since 7.538.00 in a row of its own beside its jobs
# (jobs/retention/runs.py ``take_rekey_key``), the key of every re-keyed +1's new id
# (shared/feature_requests_store.py ``erased_support_id``). Never in a job's view, its audit row, a tombstone, a log or
# an export.
REKEY_KEY_FIELD: Final = 'rekey_key'
_EMAIL_PATHS: Final = ('metadata.email', 'metadata.submitter_email')
#: (8.00.00, G65) Where a form response keeps its submitter's name: an erasure by ``author`` matches it too.
_SUBMITTER_NAME_PATH: Final = 'metadata.submitter_name'
FEEDBACK_SK_PREFIX: Final = 'FEEDBACK#'
# The counters an erasure job's row records (voc-retention writes them, Settings lists them; 0 when absent).
ERASURE_JOB_COUNTERS: Final = ('deleted_items', 'deleted_objects', 'deleted_radar_items', 'artifacts_marked')
# Rows an erasure by email de-identified rather than deleted: board requests and +1s (jobs/retention/boards.py),
# workspace memberships (jobs/retention/members.py). On the job and audit rows only once above 0.
BOARD_COUNTER: Final = 'board_items_deidentified'
MEMBER_COUNTER: Final = 'member_rows_deidentified'
# (8.00.00, G22/G23) Moved originals the feedback re-key left (shared/feedback_rekey.py), deleted with their copies and
# counted apart: their review is counted once, in ``deleted_items``, by its copy.
REKEYED_ORIGINALS_COUNTER: Final = 'deleted_rekeyed_originals'
# Of ``deleted_items``, how many were a workspace's (``WS#{ws}#SOURCE#…``): an erasure of a person reaches them.
WORKSPACE_ITEM_COUNTER: Final = 'deleted_workspace_items'
# (7.337.00) Of ``deleted_radar_items``, how many were a workspace's Radar reviews (``WS#{ws}#RADAR#…``): cited by
# their own workspace only, so they never owe the deployment's lineage nor move the deployment's Radar version.
WORKSPACE_RADAR_COUNTER: Final = 'deleted_workspace_radar_items'
# Rows a retention run skipped because their partition starts `WS#` but names no workspace (an erasure fails on one).
UNSCOPED_ROW_COUNTER: Final = 'unscoped_rows_skipped'
# The export objects (zips and work objects, every version) an erasure deleted under the workspaces it reached:
# an export is a derived copy (jobs/retention/exports.py).
EXPORT_OBJECT_COUNTER: Final = 'deleted_export_objects'
# The rows of a workspace's projects an erasure by email de-identified (7.43.00: a reviewer's comment threads, a
# review link's audience, a project META's owner and member addresses; jobs/retention/project_people.py).
PROJECT_COUNTER: Final = 'project_rows_deidentified'
# The registry, link and series ids the workspace walks skipped because they are not shaped like one (counted, never
# a partition: jobs/retention/lineage.py, project_people.py), as the hard delete counts its own.
MALFORMED_ID_COUNTER: Final = 'project_ids_malformed'
# The product documents an erasure by email could not judge (an image, a kind it does not read, text it could not
# read or not extracted yet), each listed under ``files_not_checked`` (jobs/retention/project_people.py).
DOCS_NOT_CHECKED_COUNTER: Final = 'product_docs_not_checked'
# A feedback form's test responses a run deleted (the deployment's and the workspaces' forms partitions, never feedback
# items: jobs/retention/form_tests.py, since 7.55.00's AI review).
FORM_TEST_COUNTER: Final = 'form_test_responses_deleted'
# The participants an erasure by email erased in voc-participants (7.72.00, projects 3g2: each person the address's
# guard named, in the deployment and in each walked workspace; jobs/retention/participants.py).
PARTICIPANT_COUNTER: Final = 'participants_erased'
# The participants the participant erasure refused (kept saved for a later erasure), the guard or people-index rows
# naming no person id, and the workspace guards' index rows left holding the address (kept after every try conflicted,
# no guard back: the entry stays saved and the next erasure unlists them).
NOT_ERASED_COUNTER: Final = 'participants_not_erased'
GUARD_MALFORMED_COUNTER: Final = 'participant_guards_malformed'
INDEX_KEPT_COUNTER: Final = 'participant_index_rows_kept'
# With the engineering agents (7.84.00, projects 3g3-b): the engineering runs' META rows and the issues' run claims
# whose erased review ids a run removed (jobs/retention/engineering_lineage.py); the people an erasure by email erased
# from the agents' memory (rows of theirs deleted), those it only refused (a tombstone, the memory holding none of
# their rows), and the accounts holding the address it did not take for that person (an unverified address:
# jobs/retention/agent_memory.py).
ENGINEERING_MARK_COUNTER: Final = 'engineering_rows_marked'
AGENT_MEMORY_COUNTER: Final = 'agent_memory_people_erased'
AGENT_MEMORY_REFUSED_COUNTER: Final = 'agent_memory_people_refused'
AGENT_MEMORY_NOT_ERASED_COUNTER: Final = 'agent_memory_accounts_not_erased'
# (7.96.00) A workspace's erasure that fell back to a Scan of voc-feedback because its workspace's META names no
# created_at, so its day walk has no first day (jobs/retention/item_walk.py): 1 on such a job's rows.
WORKSPACE_SCAN_COUNTER: Final = 'workspace_item_scans'
# (7.98.00, projects 3g-pin) The prototype pins whose replies an erasure by email de-identified: a reply's name that was
# the address, written before 7.48.00, now "Team member" (jobs/retention/pins.py).
PIN_COUNTER: Final = 'pin_replies_deidentified'
# (7.170.00) The prioritization ballots an erasure by email deleted (jobs/retention/board_ballots.py), and the
# accounts holding the address it did not take for that
# person (an unverified address; the deployment's job only), as the agents' memory counts its own.
BOARD_BALLOTS_COUNTER: Final = 'board_ballots_erased'
BOARD_BALLOTS_NOT_ERASED_COUNTER: Final = 'board_ballots_accounts_not_erased'
# The asks whose sender's address an erasure by email removed (``created_by_email``, the emails' Reply-To; the
# deployment's job only: jobs/retention/participants.py).
ASK_SENDER_COUNTER: Final = 'ask_senders_cleared'
# (VBF-2) The Radar rows' fields an erasure by email took the person off: a settings row's ``updated_by``, the latest
# scan's ``requested_by`` (jobs/retention/person_fields.py, in the prioritization ballots' walk).
RADAR_PEOPLE_FIELDS_COUNTER: Final = 'radar_people_fields_cleared'
# (VBF-2 part b) The agents' and workflows' fields an erasure by email took the person off: who created, saved,
# paused, archived or started them (jobs/retention/person_fields.py, in the same walk).
AGENT_PEOPLE_FIELDS_COUNTER: Final = 'agent_people_fields_cleared'
# (VBF-2 part b2) The agents an erasure by email turned off because they ran as the person: off and ownerless until
# an administrator turns one on again and becomes its owner (jobs/retention/person_fields.py ``_turned_off``).
AGENTS_TURNED_OFF_COUNTER: Final = 'agents_turned_off'
# The email inbox's per-sender counter rows an erasure by email deleted (voc-watermarks, the address's rows of the
# last days in the deployment's scope and the workspaces': jobs/retention/email_senders.py); only rows that existed.
EMAIL_SENDER_ROW_COUNTER: Final = 'email_sender_rows_deleted'
# (8.00.00, G66, G67) The email inbox's copies outside an item a run deleted: the objects of its originals (inbound
# bucket) and raw copies no item names (also in ``deleted_objects``), and the content rows that existed
# (jobs/retention/email_copies.py).
EMAIL_COPIES_COUNTER: Final = 'email_copies_deleted'
EMAIL_CONTENT_ROW_COUNTER: Final = 'email_content_rows_deleted'
# (8.00.00, G91) The whole-file originals an erasure rewrote without the erased records
# (jobs/retention/file_rewrite.py).
FILES_REWRITTEN_COUNTER: Final = 'files_rewritten'
# (7.498.00, VBF-2) The personas an erasure by email took the person off as the one who copied them: a copy's
# ``copied_from.copied_by`` (jobs/retention/person_walks.py, in the same walk).
PERSONA_COPIERS_COUNTER: Final = 'persona_copiers_cleared'
# (7.499.00, TENETS.md D5) The engineering runs' records an erasure by email set to the erased marker where they named
# the person (a run's starter, a status change's or a signal's actor, a board actor: jobs/retention/engineering_actors.py),
# and the runs naming the person it left as they were because they were still under way (since 7.500.00 only those;
# the erasure is run again once they end).
ENGINEERING_ACTORS_COUNTER: Final = 'engineering_actors_cleared'
ENGINEERING_RUNS_UNDER_WAY_COUNTER: Final = 'engineering_runs_under_way'
# (7.582.00, TENETS.md D5) The objects in voc-eng-workspace an erasure by email deleted, every version of each, of the
# ended engineering runs it reached (jobs/retention/engineering_objects.py).
ENGINEERING_OBJECTS_COUNTER: Final = 'engineering_objects_erased'
# (the owner's "Fix it first", 12-13, TENETS.md D5) The voice sessions whose scratch (their evidence and transcript
# parts, every version) an erasure deleted because their evidence cited what it erased (jobs/retention/voice_scratch.py).
VOICE_SCRATCH_COUNTER: Final = 'voice_sessions_erased'
# (7.582.00's landing review) The ended engineering runs an erasure by email reached but left naming the person because
# a child run they restarted is still under way and reads their seeds: counted apart from the runs under way, the
# holding children named on the job's row (jobs/retention/runs.py ``HOLDING_RUNS``), so an admin knows which to wait for.
ENGINEERING_RUNS_HELD_COUNTER: Final = 'engineering_runs_held_by_child'
# (8.00.00) The morning-brief rows an erasure redacted (jobs/retention/briefs.py, docs/briefing.md#erasure).
BRIEFS_COUNTER: Final = 'briefs_redacted'
# (8.00.00, W7b) The erased person's own assistant conversations' and personal memories' rows an erasure by email
# deleted (jobs/retention/person_own_data.py).
PERSON_CONVERSATIONS_COUNTER: Final = 'person_conversations_erased'
PERSON_MEMORIES_COUNTER: Final = 'person_memories_erased'
# (8.00.00, W7b) Other people's conversations and memories an erasure took an erased review out of, each kept and marked
# ``erased_evidence`` (jobs/retention/review_reach.py, shared/review_copies.py).
CONVERSATIONS_REDACTED_COUNTER: Final = 'conversations_redacted'
MEMORIES_REDACTED_COUNTER: Final = 'memories_redacted'
# (8.00.00, G90) The rows whose free text an erasure by email took the address out of (shared/erasure_redact.py): a
# comment thread or a pin's replies, a run's journal event, a board request or +1 (each walk counts the rows it
# rewrote, a row once).
FREE_TEXT_COUNTER: Final = 'free_text_redacted'
# (8.00.00, G95) The kept Silver versions an erasure deleted because they held the erased value its item no longer
# holds (jobs/retention/silver_history.py).
SILVER_VERSIONS_COUNTER: Final = 'silver_versions_erased'
# (8.00.00, G120, G79) The erased person's accounts the users API deleted (the app pool's and the board pool's), and
# the app accounts its rules kept (the last administrator, platform admin or workspace admin; jobs/retention/accounts.py).
ACCOUNTS_DELETED_COUNTER: Final = 'accounts_deleted'
ACCOUNTS_REFUSED_COUNTER: Final = 'accounts_refused'
# (8.00.00, G104) The +1 delete records whose email-derived id an erasure by email replaced (a workspace's copy of one
# counted with it; jobs/retention/support_audit_ids.py).
AUDIT_IDS_REPLACED_COUNTER: Final = 'audit_ids_replaced'
# (8.00.00, G75) The persona jobs' results in voc-jobs an erasure took an erased id out of (jobs/retention/
# lineage_jobs.py).
JOB_RESULTS_COUNTER: Final = 'job_results_filtered'
# (8.00.00, G69) The plan approvers' cap rows an erasure by email deleted (jobs/retention/plan_approvers.py).
PLAN_CAPS_COUNTER: Final = 'plan_caps_deleted'
# (8.00.00, retention-04 #2) The plan steps an erasure by email declined because their waiting write named the erased
# address (jobs/retention/plan_steps.py).
PLAN_STEPS_DECLINED_COUNTER: Final = 'plan_steps_declined'
# (8.00.00, G69) The flag rows whose ``updated_by`` an erasure by email took off (jobs/retention/flag_editors.py).
FLAG_EDITORS_COUNTER: Final = 'flag_editors_cleared'
# (8.00.00, G99) The product rows (a document's record, a proposal, the product context) an erasure by email took the
# address out of (jobs/retention/product_text.py), a row once.
PRODUCT_TEXT_COUNTER: Final = 'product_texts_redacted'
# The counters on the job and audit rows only once above 0 (a run that touched none reads as before).
ERASURE_OPTIONAL_COUNTERS: Final = (BOARD_COUNTER, MEMBER_COUNTER, WORKSPACE_ITEM_COUNTER, UNSCOPED_ROW_COUNTER,
                                    EXPORT_OBJECT_COUNTER, PROJECT_COUNTER, PIN_COUNTER, MALFORMED_ID_COUNTER,
                                    DOCS_NOT_CHECKED_COUNTER, FORM_TEST_COUNTER, PARTICIPANT_COUNTER,
                                    NOT_ERASED_COUNTER, GUARD_MALFORMED_COUNTER, INDEX_KEPT_COUNTER,
                                    ENGINEERING_MARK_COUNTER, AGENT_MEMORY_COUNTER, AGENT_MEMORY_REFUSED_COUNTER,
                                    AGENT_MEMORY_NOT_ERASED_COUNTER, WORKSPACE_SCAN_COUNTER, BOARD_BALLOTS_COUNTER,
                                    BOARD_BALLOTS_NOT_ERASED_COUNTER, ASK_SENDER_COUNTER, WORKSPACE_RADAR_COUNTER,
                                    RADAR_PEOPLE_FIELDS_COUNTER, AGENT_PEOPLE_FIELDS_COUNTER,
                                    AGENTS_TURNED_OFF_COUNTER, EMAIL_SENDER_ROW_COUNTER, PERSONA_COPIERS_COUNTER,
                                    ENGINEERING_ACTORS_COUNTER, ENGINEERING_RUNS_UNDER_WAY_COUNTER,
                                    ENGINEERING_OBJECTS_COUNTER, VOICE_SCRATCH_COUNTER,
                                    ENGINEERING_RUNS_HELD_COUNTER, BRIEFS_COUNTER, PERSON_CONVERSATIONS_COUNTER,
                                    PERSON_MEMORIES_COUNTER, CONVERSATIONS_REDACTED_COUNTER,
                                    MEMORIES_REDACTED_COUNTER, FREE_TEXT_COUNTER, SILVER_VERSIONS_COUNTER,
                                    ACCOUNTS_DELETED_COUNTER, ACCOUNTS_REFUSED_COUNTER, AUDIT_IDS_REPLACED_COUNTER,
                                    EMAIL_COPIES_COUNTER, EMAIL_CONTENT_ROW_COUNTER, FILES_REWRITTEN_COUNTER,
                                    JOB_RESULTS_COUNTER, PLAN_CAPS_COUNTER, FLAG_EDITORS_COUNTER, PRODUCT_TEXT_COUNTER,
                                    REKEYED_ORIGINALS_COUNTER, PLAN_STEPS_DECLINED_COUNTER)
# Where a matched item lives: voc-feedback, or voc-radar (another brand's review, docs/radar.md).
STORE_FEEDBACK: Final = 'feedback'
STORE_RADAR: Final = 'radar'
#: (8.00.00, W7b) voc-conversations and voc-memory, as the run's tables and the tombstone sources name them
#: (jobs/retention/person_own_data.py, review_backfill.py, review_reach.py; a workspace's hard delete's too).
STORE_CONVERSATIONS: Final = 'conversations'
STORE_MEMORY: Final = 'memory'
#: The source an item without one is tombstoned under (``AUDIT#tombstone#unknown``): voc-retention's and a
#: workspace's hard delete's (jobs/retention/copies.py, jobs/workspace_delete/sweeps.py).
UNKNOWN_SOURCE: Final = 'unknown'


def item_source(item: Mapping[str, Any]) -> str:
    """The source an item was ingested from (its ``source_platform``), ``UNKNOWN_SOURCE`` for none: the partition of
    its tombstone (voc-retention's and the hard delete's)."""
    source = item.get('source_platform')
    return source if isinstance(source, str) and source else UNKNOWN_SOURCE


def item_feedback_id(item: Mapping[str, Any]) -> str:
    """An item's id: its ``feedback_id``, else its sort key without ``FEEDBACK#`` (its tombstone's id)."""
    feedback_id = item.get('feedback_id')
    if isinstance(feedback_id, str) and feedback_id:
        return feedback_id
    return str(item['sk']).removeprefix(FEEDBACK_SK_PREFIX)
_RADAR_PK_PREFIX: Final = 'RADAR#'
_RADAR_ITEMS_MARK: Final = '#ITEMS#'
_WHOLE_UPLOAD_PREFIXES: Final = ('raw/csv_upload/', 'raw/json_upload/')
# The whole-file folders below either scope's raw root (``raw/``, ``ws/{ws}/raw/``), each holding only whole files:
# the CSV / JSON uploads' (``api/manual_import_handler.py``) and the form imports' originals
# (``shared/forms_v2_import.py`` ``file_key_of``: ``feedback_form/import/{form_id}/{run}.{ext}``, beside the dated
# per-item folders of source ``feedback_form``, whose first segment is a year). The source profiles reserve the
# first two as source ids (shared/source_profiles.py ``RESERVED_SOURCE_IDS``).
_WHOLE_UPLOAD_FOLDERS: Final = ('csv_upload/', 'json_upload/', 'feedback_form/import/')
# The s3_import plugin's label for an imported file's items (plugins/s3_import/ingestor/handler.py
# `_get_source_from_key`) and the folder it keeps the files' originals in under a bronze root
# (shared/plugin_identity.py `S3_IMPORT_SOURCE`, which plugins/_shared/raw_original.py files them under).
S3_IMPORT_LABEL_PREFIX: Final = 'S3 - '
_IMPORT_ORIGINALS_FOLDER: Final = 's3_import/'
_MAX_VERSIONS_PER_DELETE: Final = 1000
#: What S3 answers a HeadObject of a key that holds no object.
_NOT_FOUND_CODES: Final = ('404', 'NoSuchKey', 'NotFound')
#: (8.00.00, G94) The other date folders an item's raw copy was archived in (shared/raw_archive_links.py writes them):
#: each ``{source}/{y}/{m}/{d}`` below the raw root of the item's scope; ``archived_more`` once past the cap.
ALSO_ARCHIVED_ON: Final = 'also_archived_on'
ARCHIVED_MORE: Final = 'archived_more'
#: (8.00.00, ingestion-plugins-05) The folders of the item's copies archived under ANOTHER stem (a Web Reviews copy
#: skipped because its item is stored under one of its ``alias_ids``): each ``{source}/{y}/{m}/{d}/{stem}``.
ALSO_ARCHIVED_AS: Final = 'also_archived_as'
_ARCHIVE_PLACE_SEGMENTS: Final = 4


def retention_cutoffs(profiles: list[dict[str, Any]], today: date) -> dict[str, str]:
    """``{source_id: first kept 'YYYY-MM-DD'}`` for every profile with a retention period."""
    cutoffs: dict[str, str] = {}
    for profile in profiles:
        days = profile.get('retention_days')
        if isinstance(days, int) and not isinstance(days, bool) and days > 0:
            cutoffs[str(profile['id'])] = (today - timedelta(days=days)).isoformat()
    return cutoffs


def _store_items(store: str, *, workspaces: bool) -> ConditionBase:
    """The rows of ``store`` that are reviews: ``FEEDBACK#`` items, or Radar's month-partitioned reviews.

    A Radar review row (``shared/radar_store.py``) is ``RADAR#{brand}#ITEMS#{month}`` and carries
    ``feedback_id`` and ``radar_brand``; its counters and dedupe markers carry neither, so a
    category named ``ITEMS`` in a counter's key can never match.

    ``workspaces``: whether a workspace's item (``WS#{ws}#SOURCE#…``, docs/multi-workspace.md) is in reach (with its
    raw objects and Silver versions under ``ws/{ws}/``, ``delete_item``): an erasure of a person and a retention
    window reach one; a whole-source erasure, a request about the deployment's own source, leaves it. A workspace's
    Radar review (``WS#{ws}#RADAR#{brand}#ITEMS#{month}``, since 7.336.00's R1) is in reach the same way.
    """
    if store == STORE_RADAR:
        review = Attr('pk').contains(_RADAR_ITEMS_MARK) & _radar_review()
        deployment = Attr('pk').begins_with(_RADAR_PK_PREFIX)
        if not workspaces:
            return deployment & review
        in_a_workspace = Attr('pk').begins_with(WORKSPACE_KEY_PREFIX) & Attr('pk').contains(f'#{_RADAR_PK_PREFIX}')
        return (deployment | in_a_workspace) & review
    if store != STORE_FEEDBACK:
        raise ValueError(f'Unknown item store "{store}"')
    feedback = Attr('sk').begins_with(FEEDBACK_SK_PREFIX)
    return feedback if workspaces else feedback & ~Attr('pk').begins_with(WORKSPACE_KEY_PREFIX)


def retention_filter(cutoffs: Mapping[str, str], store: str = STORE_FEEDBACK) -> ConditionBase:
    """Scan filter: items of ``store`` of a retained source dated before its cutoff.

    A workspace's item too: the windows are the platform's (since 7.133.00). A workspace's profile sets none (the
    settings API refuses one), and at ingestion a workspace's source carries the platform's window
    (shared/source_profiles.py ``cached_source_profile_strict``), so ``plugins/_shared/raw_original.py`` keeps no
    whole file for a source with a window there either, because the window deletes item by item.
    """
    clauses = [Attr('source_platform').eq(source) & Attr('date').lt(cutoff) for source, cutoff in cutoffs.items()]
    if not clauses:
        raise ValueError('retention_filter needs at least one source')
    combined = clauses[0]
    for clause in clauses[1:]:
        combined = combined | clause
    return _store_items(store, workspaces=True) & combined


def reaches_workspaces(field: str) -> bool:
    """Whether an erasure by ``field`` reaches the workspaces' items: an erasure by ``email`` does, wherever a copy
    is (one address is one person). An erasure by ``author`` does not: a display name is not unique even within one
    source, so the deployment's Jane Doe is not every workspace's Jane Doe. Nor by ``source_id`` or ``csv_row_id``:
    such an id is unique only within one source account or upload, and each workspace has its own. Those stay the
    deployment's on a job that names no workspace (a job that names one reaches that workspace only, by any
    ``NAMED_ERASE_FIELDS`` field: ``erase_filter``'s ``scope``). Nor does a whole-source erasure (``SOURCE_FIELD``):
    the deployment's job is about the deployment's own source, a workspace's own job (default's included) about that
    workspace's."""
    return field in PERSON_FIELDS


def _radar_review() -> ConditionBase:
    """What a voc-radar row of a review partition carries and its counters and markers never do."""
    return Attr('feedback_id').exists() & Attr('radar_brand').exists()


def workspace_radar_prefix(scope: WorkspaceScope) -> str:
    """``WS#{ws}#RADAR#``: every one of ``scope``'s own Radar brand partitions (reviews, counters) starts with it."""
    return f'{scope.prefix}{_RADAR_PK_PREFIX}'


def is_workspace_review_partition(scope: WorkspaceScope, partition: str) -> bool:
    """Whether ``partition`` is one of ``scope``'s own Radar review partitions (``WS#{ws}#RADAR#{brand}#ITEMS#…``)."""
    return partition.startswith(workspace_radar_prefix(scope)) and _RADAR_ITEMS_MARK in partition


def _workspace_items(scope: WorkspaceScope, field: str, store: str) -> ConditionBase:
    """The rows a job that names ``scope`` may erase: that workspace's ``FEEDBACK#`` items (``WS#{ws}#…``), or its own
    Radar reviews (since 7.336.00's R1), never the deployment's or another workspace's. A Radar review's filter names
    no key: it is a Query's, of the partitions the workspace's owner list names, each held to
    ``is_workspace_review_partition`` (jobs/retention/radar_walk.py), never a Scan's."""
    if store not in (STORE_FEEDBACK, STORE_RADAR):
        raise ValueError(f'Unknown item store "{store}"')
    if field not in NAMED_ERASE_FIELDS:
        raise ValueError(f'An erasure in a workspace cannot erase by "{field}"')
    if store == STORE_RADAR:
        return _radar_review()
    return Attr('sk').begins_with(FEEDBACK_SK_PREFIX) & Attr('pk').begins_with(scope.prefix)


def erase_filter(field: str, value: str, source: str | None, store: str = STORE_FEEDBACK,
                 scope: WorkspaceScope | None = None, copy: WorkspaceScope | None = None) -> ConditionBase:
    """Scan filter: items of ``store`` whose ``field`` equals ``value`` (optionally in one source).

    ``scope`` None (a job that names no workspace): in every workspace too only for an erasure by email
    (``reaches_workspaces``), else the deployment's items only, and the migrating default's (``copy``:
    shared/platform_workspaces.py ``migrating_default``) feedback items and Radar reviews, which are the deployment's,
    copied (M2's feedback and radar-reviews copies). A ``scope`` (a job that names one workspace): that workspace's feedback items or its own Radar
    reviews (a Query's filter: ``_workspace_items``), by any ``NAMED_ERASE_FIELDS`` field (ValueError for another
    field or an unknown store); ``copy`` is never read then.
    """
    if field not in ERASE_FIELDS:
        raise ValueError(f'Unknown erasure field "{field}"')
    if field == 'email':
        # Case-insensitive: ingestion stores these lower-cased; the value as typed
        # also matches an item stored before that normalisation.
        spellings = list(dict.fromkeys([value.strip().lower(), value]))
        match = Attr(_EMAIL_PATHS[0]).is_in(spellings) | Attr(_EMAIL_PATHS[1]).is_in(spellings)
    elif field == SOURCE_FIELD:
        match = Attr('source_platform').eq(value)
    elif field == 'author':
        # (8.00.00, G65) A form response keeps its submitter's name as ``metadata.submitter_name`` and carries no
        # ``author`` (api/feedback_form_handler.py ``_ingest``): an erasure by name matches either, exactly.
        match = Attr('author').eq(value) | Attr(_SUBMITTER_NAME_PATH).eq(value)
    else:
        match = Attr(field).eq(value)
    if scope is not None:
        items = _workspace_items(scope, field, store)
    else:
        reached = reaches_workspaces(field)
        items = _store_items(store, workspaces=reached)
        if copy is not None and not reached and store == STORE_FEEDBACK:
            items = items | (Attr('sk').begins_with(FEEDBACK_SK_PREFIX) & Attr('pk').begins_with(copy.prefix))
        elif copy is not None and not reached and store == STORE_RADAR:
            # M2's radar-reviews copy (scripts/workspaces/migration_radar_reviews.py): the migrating default's Radar
            # reviews are the deployment's, copied, so they go with the deployment's (its marker with each,
            # ``delete_radar_item``; its raw copy, the review's rewritten links).
            items = items | (Attr('pk').begins_with(f'{copy.prefix}{_RADAR_PK_PREFIX}')
                             & Attr('pk').contains(_RADAR_ITEMS_MARK) & _radar_review())
    condition = items & match
    return condition & Attr('source_platform').eq(source) if source and field != SOURCE_FIELD else condition


def erase_matches(item: Mapping[str, Any], field: str, value: str, source: str | None,
                  scope: WorkspaceScope | None = None, copy: WorkspaceScope | None = None) -> bool:
    """Whether one stored voc-feedback row matches ``erase_filter(field, value, source, STORE_FEEDBACK, scope,
    copy)`` (``copy`` read on no production path yet, the index walk being a named job's; kept so the twin states the
    whole Scan rule, held equal to it on moto by test_migration_item_copies.py too): the
    same rule, evaluated in Python as DynamoDB evaluates the filter (an attribute matches only as a string; a nested
    email only inside a ``metadata`` map; ``begins_with`` only on a string key). A workspace's erasure reads its
    candidates from an index and acts only on a row this accepts once read again from the table
    (jobs/retention/item_walk.py); lambda/shared/test/test_erase_matches.py holds it equal to the Scan's filter on
    moto. ValueError where ``erase_filter`` raises one."""
    if field not in ERASE_FIELDS:
        raise ValueError(f'Unknown erasure field "{field}"')
    if scope is not None and field not in NAMED_ERASE_FIELDS:
        raise ValueError(f'An erasure in a workspace cannot erase by "{field}"')
    if not _starts(item.get('sk'), FEEDBACK_SK_PREFIX):
        return False
    pk = item.get('pk')
    if scope is not None:
        if not _starts(pk, scope.prefix):
            return False
    elif not reaches_workspaces(field) and _starts(pk, WORKSPACE_KEY_PREFIX) and not (
            copy is not None and _starts(pk, copy.prefix)):
        return False
    if field == 'email':
        spellings = {value.strip().lower(), value}
        metadata = item.get('metadata')
        names = [path.split('.', 1)[1] for path in _EMAIL_PATHS]
        found = isinstance(metadata, Mapping) and any(text_in(metadata.get(name), spellings) for name in names)
    elif field == 'author':
        metadata = item.get('metadata')
        found = text_in(item.get('author'), {value}) or (
            isinstance(metadata, Mapping) and text_in(metadata.get(_SUBMITTER_NAME_PATH.split('.', 1)[1]), {value}))
    else:
        found = text_in(item.get('source_platform' if field == SOURCE_FIELD else field), {value})
    if not found:
        return False
    return text_in(item.get('source_platform'), {source}) if source and field != SOURCE_FIELD else True


def _starts(value: object, prefix: str) -> bool:
    return isinstance(value, str) and value.startswith(prefix)


@dataclass(frozen=True)
class ItemRawObjects:
    """One item's own raw objects: an exact key (its legacy archive) and, in the versioned layout, its folder."""

    key: str
    folder: str | None


def item_scope(item: Mapping[str, Any]) -> WorkspaceScope | None:
    """The workspace ``item`` is stored in (its ``pk``), None for a deployment item; ValueError for a ``WS#`` key
    that names no workspace (never deleted as if it were the deployment's: the run fails and says so)."""
    return partition_scope(item.get('pk'))


def _own_raw_key(item: Mapping[str, Any], bucket: str) -> tuple[str, str] | None:
    """``(key, source_id)`` of ``item``'s ``s3_raw_uri`` when it may be its own archive (see module doc).

    The key must be under the bronze root of the item's own scope (``raw_root``): ``raw/`` for a deployment item,
    ``ws/{ws}/raw/`` for a workspace's, so no item ever reaches another scope's objects.
    """
    uri = item.get('s3_raw_uri')
    source_id = item.get('source_id')
    if not isinstance(uri, str) or not bucket or not isinstance(source_id, str) or not source_id:
        return None
    parsed = urlparse(uri)
    key = parsed.path.lstrip('/')
    scope = item_scope(item)
    root = raw_root(scope)
    if parsed.scheme != 's3' or parsed.netloc != bucket or not key.startswith(root):
        return None
    if '..' in key.split('/'):
        return None
    if _in_whole_folder(key, root) and (scope is None or _versioned_archive(key) is None):
        # A CSV / JSON upload or a form import's original holds every row of its upload: never one item's own. In a
        # workspace only, a versioned per-item copy ({stem}/{sha16}.{ext}, a shape no whole file has, and the only
        # layout a workspace ever wrote) of a source stored under a reserved id may be one there
        # (shared/source_profiles.py ``RESERVED_SOURCE_IDS``); the deployment's rule is unchanged: kept and listed.
        return None
    return key, source_id


def _in_whole_folder(key: str, root: str) -> bool:
    """Whether ``key`` is in one of the whole-file folders below ``root`` (``_WHOLE_UPLOAD_FOLDERS``)."""
    return key.startswith(root) and key.removeprefix(root).startswith(_WHOLE_UPLOAD_FOLDERS)


def _versioned_archive(key: str) -> ItemArchive | None:
    """The per-item archive ``key`` is a VERSION of (``{folder}{sha16}.{ext}``), or None: its legacy key too."""
    archive = parse_item_key(key)
    return archive if archive is not None and key != archive.legacy_key else None


def item_raw_objects(item: Mapping[str, Any], bucket: str) -> ItemRawObjects | None:
    """``item``'s own raw objects in ``bucket`` in BOTH layouts, or None (see module doc).

    A per-item archive key (``shared.raw_versions.parse_item_key``), legacy
    ``.../{stem}.json`` or versioned ``.../{stem}/{sha16}.json``, names the legacy key
    AND the folder holding every version, whichever of the two the item references.
    Any other key under ``raw/`` whose file stem is the item's is that exact key only,
    as before. The stem must be the writers' collision-free one (``shared/archive_keys.py``). In a whole-file folder
    (a versioned copy only, ``_own_raw_key``) the legacy key is never named: ``{stem}.json`` there is a whole file's
    shape, so only the item's folder and its own key go.
    """
    own = _own_raw_key(item, bucket)
    if own is None:
        return None
    key, source_id = own
    stem = archive_key_stem(source_id)
    archive = parse_item_key(key)
    if archive is not None and archive.stem != stem:
        return None
    if archive is not None:
        whole_folder = _in_whole_folder(key, raw_root(item_scope(item)))
        return ItemRawObjects(key=key if whole_folder else archive.legacy_key, folder=archive.folder)
    return ItemRawObjects(key=key, folder=None) if key.rpartition('/')[2].removesuffix('.json') == stem else None


def _delete_versions(s3: Any, bucket: str, prefix: str, matches: Callable[[str], bool],
                     until: datetime | None = None) -> int:
    """Delete every version and delete marker under ``prefix`` whose key ``matches`` (and, with ``until``, last
    modified up to it); the files deleted.

    The count is of distinct keys that still had a version holding data (a delete
    marker alone is no file).
    """
    files: set[str] = set()
    paginator = s3.get_paginator('list_object_versions')
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        data = [entry for entry in page.get('Versions', []) if _selected(entry, matches, until)]
        markers = [entry for entry in page.get('DeleteMarkers', []) if _selected(entry, matches, until)]
        versions = [{'Key': entry['Key'], 'VersionId': entry['VersionId']} for entry in [*data, *markers]]
        for start in range(0, len(versions), _MAX_VERSIONS_PER_DELETE):
            response = s3.delete_objects(
                Bucket=bucket, Delete={'Objects': versions[start:start + _MAX_VERSIONS_PER_DELETE], 'Quiet': True})
            if response.get('Errors'):
                raise RuntimeError(f'{len(response["Errors"])} raw object versions could not be deleted')
        files.update(str(entry['Key']) for entry in data)
    return len(files)


def delete_prefix_versions(s3: Any, bucket: str, prefix: str) -> int:
    """Every version and delete marker of every key under ``prefix`` (a folder: it ends with ``/``); the files
    deleted. ValueError for a prefix that is not a folder, so no caller can reach a sibling's keys."""
    _require_folder(prefix)
    return _delete_versions(s3, bucket, prefix, lambda listed: listed.startswith(prefix))


def delete_prefix_versions_until(s3: Any, bucket: str, prefix: str, until: datetime) -> int:
    """``delete_prefix_versions`` of only the versions and delete markers last modified up to ``until`` (8.00.00,
    G82: a board sweep row's folder, jobs/retention/board_raw_gone.py); the files that lost a version holding
    data."""
    _require_folder(prefix)
    return _delete_versions(s3, bucket, prefix, lambda listed: listed.startswith(prefix), until)


def _require_folder(prefix: str) -> None:
    if not prefix.endswith('/') or '..' in prefix.split('/'):
        raise ValueError('Not a folder prefix')


def delete_key_versions(s3: Any, bucket: str, key: str) -> int:
    """Every version and delete marker of the exact ``key`` (no other key under it); the files deleted (0 or 1)."""
    return _delete_versions(s3, bucket, key, lambda listed: listed == key)


def _selected(entry: Mapping[str, Any], matches: Callable[[str], bool], until: datetime | None = None) -> bool:
    if not (matches(str(entry.get('Key', ''))) and entry.get('VersionId')):
        return False
    if until is None:
        return True
    modified = entry.get('LastModified')
    return isinstance(modified, datetime) and modified <= until


def _delete_own_raw_objects(s3: Any, bucket: str, item: Mapping[str, Any]) -> int:
    """Every version of ``item``'s own raw archive, in both layouts, and (8.00.00, G94) of each other date folder it
    records (``other_archive_folders``); the files deleted."""
    targets = item_raw_objects(item, bucket)
    objects = 0
    if targets is not None:
        legacy = targets.key
        objects += _delete_versions(s3, bucket, legacy, lambda key: key == legacy)
        if targets.folder is not None:
            objects += _delete_prefix(s3, bucket, targets.folder)
    for other in other_archive_folders(item):
        objects += _delete_prefix(s3, bucket, other.folder or '')
        if other.key:
            objects += delete_key_versions(s3, bucket, other.key)
    return objects


def _delete_prefix(s3: Any, bucket: str, prefix: str) -> int:
    return _delete_versions(s3, bucket, prefix, lambda key: key.startswith(prefix)) if prefix else 0


def unrecorded_archives_folder(item: Mapping[str, Any], bucket: str) -> str | None:
    """(8.00.00, G94) For an item marked ``archived_more`` (more date folders than it records), its source's raw folder
    below its own scope's root (``{root}{source}/``: the source of its recorded folders, else of its own archive in
    ``bucket``), to list for review; None for an unmarked item or one whose source folder cannot be told."""
    if item.get(ARCHIVED_MORE) is not True:
        return None
    root = raw_root(item_scope(item))
    places = sorted(str(entry) for entry in item.get(ALSO_ARCHIVED_ON) or () if is_archive_place(entry))
    if places:
        return f'{root}{places[0].split("/", 1)[0]}/'
    archive = parse_item_key(uri_key(item.get('s3_raw_uri'), bucket) or '')
    if archive is None or not archive.folder.startswith(root):
        return None
    return f'{root}{archive.folder.removeprefix(root).split("/", 1)[0]}/'


def is_archive_place(place: object) -> bool:
    """Whether ``place`` is one ``{source}/{y}/{m}/{d}`` (four segments, none empty, ``.`` or ``..``)."""
    if not isinstance(place, str):
        return False
    parts = place.split('/')
    return len(parts) == _ARCHIVE_PLACE_SEGMENTS and all(part not in ('', '.', '..') for part in parts)


def other_archive_folders(item: Mapping[str, Any]) -> list[ItemRawObjects]:
    """(8.00.00, G94) Every other date folder the item records (``also_archived_on``), below the raw root of its own
    scope and outside the whole-file folders, each with the item's stem (from its ``source_id``): the folder and, for a
    deployment item, the legacy ``{stem}.json`` beside it (``key``; '' in a workspace, which never wrote that layout).
    A malformed entry, or an item with no ``source_id``, gives none. Then (ingestion-plugins-05) each folder of a copy
    archived under another stem (``also_archived_as``, ``{place}/{stem}``: a well-formed place and an
    ``archive_key_stem``), the same way, with that entry's own stem."""
    source_id = item.get('source_id')
    found: list[ItemRawObjects] = []
    if isinstance(source_id, str) and source_id:
        stem = archive_key_stem(source_id)
        found += _archive_objects(item, [(place, stem) for place in _string_set(item, ALSO_ARCHIVED_ON)
                                         if is_archive_place(place)])
    return found + _archive_objects(item, [entry for entry in map(_alias_entry, _string_set(item, ALSO_ARCHIVED_AS))
                                           if entry is not None])


def _string_set(item: Mapping[str, Any], attribute: str) -> list[str]:
    values = item.get(attribute) or ()
    return [] if isinstance(values, str) else sorted(str(entry) for entry in values)


def _alias_entry(entry: str) -> tuple[str, str] | None:
    """``(place, stem)`` of one ``also_archived_as`` entry, or None for a malformed one."""
    place, _, stem = entry.rpartition('/')
    return (place, stem) if is_archive_place(place) and is_archive_stem(stem) else None


def _archive_objects(item: Mapping[str, Any], folders: list[tuple[str, str]]) -> list[ItemRawObjects]:
    """Each ``(place, stem)``'s folder below the raw root of ``item``'s own scope, outside the whole-file folders, and
    a deployment item's legacy key beside it."""
    if not folders:
        return []
    scope = item_scope(item)
    root = raw_root(scope)
    found: list[ItemRawObjects] = []
    for place, stem in folders:
        base = f'{root}{place}/'
        if not _in_whole_folder(base, root):
            found.append(ItemRawObjects(key='' if scope is not None else f'{base}{stem}.json', folder=f'{base}{stem}/'))
    return found


def migration_copy_key(key: str, copy: WorkspaceScope) -> str | None:
    """The key of the migration's copy, in the migrating default ``copy``, of the deployment's object (or folder) at
    ``key``: M2's object copy keeps every key under ``raw/`` and ``silver/`` as it is, below default's own prefix
    (``ws/{d}/raw/…``, ``ws/{d}/silver/…``: docs/multi-workspace.md, "What moves: the S3 prefixes"). None for a key
    under neither, or with a ``..`` segment."""
    if not key.startswith((RAW_PREFIX, SILVER_PREFIX)) or '..' in key.split('/'):
        return None
    return s3_prefix(copy) + key


def _copy_of(key: str, copy: WorkspaceScope) -> str:
    """``migration_copy_key`` of a key this module built under the deployment's own roots; ValueError otherwise."""
    copied = migration_copy_key(key, copy)
    if copied is None:
        raise ValueError("a deployment item's own object is outside the deployment's raw and Silver roots")
    return copied


def copy_kept_by_iam(copied: str, copy: WorkspaceScope) -> bool:
    """Whether the migration's copy at ``copied`` is under default's S3 import originals folder
    (``ws/{d}/raw/s3_import/``), which the worker may never delete (lib/stacks/retention-worker.ts
    ``DenyWorkspaceImportOriginalDeletes``, a workspace's originals' rule: one file holds many people's rows). Such a
    copy is listed for review, never deleted (``delete_copied_objects``'s kept keys, handler.py's sweep). Only the
    originals are there: an S3 import's items are archived under their own source (``raw/S3 - {folder}/``), so an
    item's own archive copy found here is a fail-safe's case, listed all the same."""
    return copied.startswith(raw_root(copy) + _IMPORT_ORIGINALS_FOLDER)


def _delete_copied_raw_objects(s3: Any, bucket: str, item: Mapping[str, Any], copy: WorkspaceScope | None,
                               kept: list[str]) -> int:
    """Every version of the migration's copy, in ``copy``, of a deployment item's own raw archive (both layouts:
    ``item_raw_objects``, each key and folder below default's prefix); the files deleted. 0 with no copy or for a
    workspace's item (its own objects are its own scope's, never the migration's copy). A copy under default's S3
    import originals folder is not deleted (``copy_kept_by_iam``): its key or folder goes into ``kept``."""
    if copy is None or item_scope(item) is not None:
        return 0
    own = item_raw_objects(item, bucket)
    # (8.00.00, G94) the copies of the other date folders the item records go the same way
    every = ([] if own is None else [own]) + other_archive_folders(item)
    objects = 0
    for targets in every:
        if targets.key:
            legacy = _copy_of(targets.key, copy)
            if copy_kept_by_iam(legacy, copy):
                kept.append(legacy)
            else:
                objects += delete_key_versions(s3, bucket, legacy)
        if targets.folder is not None:
            folder = _copy_of(targets.folder, copy)
            if copy_kept_by_iam(folder, copy):
                kept.append(folder)
            else:
                objects += _delete_prefix(s3, bucket, folder)
    return objects


def _delete_copied_silver_versions(s3: Any, bucket: str, item: Mapping[str, Any], copy: WorkspaceScope | None) -> int:
    """Every version of the migration's copy, in ``copy``, of a deployment item's kept Silver versions
    (``ws/{d}/silver/{source}/{feedback_id}/``); the files deleted, 0 as ``_delete_copied_raw_objects`` says."""
    if copy is None or item_scope(item) is not None:
        return 0
    prefix = silver_item_prefix(item)
    if prefix is None:
        return 0
    folder = _copy_of(prefix, copy)
    return _delete_versions(s3, bucket, folder, lambda key: key.startswith(folder))


def delete_copied_objects(s3: Any, bucket: str, item: Mapping[str, Any], copy: WorkspaceScope | None, *,
                          silver: bool) -> tuple[int, list[str]]:
    """The migration's copies of a deployment item's own objects in the migrating default ``copy``
    (shared/platform_workspaces.py ``migrating_default``), whose object copy holds them at the same keys below
    ``ws/{d}/`` (``migration_copy_key``): every version of its raw archive's copy (both layouts) and, with ``silver``
    (a feedback item; a Radar review keeps none), of its kept Silver versions' copies. ``(files deleted, the copies
    kept)``: a copy under default's S3 import originals folder is never deleted (``copy_kept_by_iam``), and the caller
    lists it for review. Nothing with no copy or for a workspace's item. Called before the item's own delete
    (``delete_item``, ``delete_radar_item``), so a failure leaves the item, and its own objects, for the retry."""
    kept: list[str] = []
    objects = _delete_copied_silver_versions(s3, bucket, item, copy) if silver else 0
    return objects + _delete_copied_raw_objects(s3, bucket, item, copy, kept), kept


def delete_item(feedback_table: Any, s3: Any, bucket: str, item: Mapping[str, Any]) -> tuple[int, int]:
    """Delete one feedback item and its own raw objects; ``(items deleted, raw files deleted)``.

    Every version of the legacy key and every object (all versions) under the item's
    folder go, and every kept Silver version of the item (``delete_silver_versions``).
    The S3 copies go first: if that fails the item stays, so a retry finds
    it again (deleting the item first would orphan the objects for good).

    A workspace's item (``WS#{ws}#SOURCE#…``) takes its own copies under ``ws/{ws}/``: its raw objects under
    ``ws/{ws}/raw/`` and its Silver versions under ``ws/{ws}/silver/``, and the item is deleted through the
    workspace layer (``ws_table``, which refuses a key outside the workspace).
    """
    scope = item_scope(item)
    objects = delete_silver_versions(s3, bucket, item) + _delete_own_raw_objects(s3, bucket, item)
    key = {'pk': item['pk'], 'sk': item['sk']}
    if scope is None:
        feedback_table.delete_item(Key=key)
    else:
        ws_table(scope, feedback_table).delete_item(key)
    logger.debug('Deleted one feedback item under its retention / erasure rule')
    return 1, objects


def delete_silver_versions(s3: Any, bucket: str, item: Mapping[str, Any]) -> int:
    """Every kept Silver version of ``item`` (``silver/{source}/{feedback_id}/``, all object versions; a workspace
    item's ``ws/{ws}/silver/{source}/{feedback_id}/``).

    The item's earlier states (``shared/silver_provenance.py``) are copies of it, so an erasure
    reaches them too (TENETS.md D5). Returns the files deleted; 0 for an item without an id.
    """
    prefix = silver_item_prefix(item, item_scope(item))
    if prefix is None:
        return 0
    return _delete_versions(s3, bucket, prefix, lambda key: key.startswith(prefix))


def delete_radar_item(radar_table: Any, s3: Any, bucket: str, item: Mapping[str, Any]) -> tuple[int, int]:
    """Delete one Radar review, its dedupe marker, its content marker (G227: a hash of its text, so an erasure reaches
    it; a second copy of the same text, if kept, is then counted again by its next import; only the review's own:
    a not-counted copy's delete leaves the counted original's, ``_delete_own_content_marker``) and its own raw
    objects; ``(reviews, raw files)``.

    Same order as ``delete_item``: raw first, then the marker, then the review row, so
    a crash leaves the review findable by the next scan (a marker left without its row
    would only keep that review from being stored again). The brand's daily counters
    are left as they are: they hold counts, no content, and are rebuilt from the
    reviews (docs/radar.md).
    """
    objects = _delete_own_raw_objects(s3, bucket, item)
    marker = marker_key(str(item['radar_brand']), str(item['feedback_id']))
    scope = item_scope(item)
    content = content_key(str(item['radar_brand']), item, workspace=scope)
    if scope is None:
        radar_table.delete_item(Key=marker)
        if content is not None:
            _delete_own_content_marker(lambda **kwargs: radar_table.delete_item(Key=content, **kwargs), item)
        radar_table.delete_item(Key={'pk': item['pk'], 'sk': item['sk']})
    else:
        # A workspace's review (7.336.00's R1): its own markers (never the deployment's of the same review), and the
        # row, through the workspace's view; its raw copy was under ``ws/{ws}/raw/`` (``_delete_own_raw_objects``).
        view = ws_table(scope, radar_table)
        view.delete_item({**marker, 'pk': scope.key(marker['pk'])})
        if content is not None:
            _delete_own_content_marker(lambda **kwargs: view.delete_item(content, **kwargs), item)
        view.delete_item({'pk': item['pk'], 'sk': item['sk']})
    logger.debug('Deleted one Radar review under its retention / erasure rule')
    return 1, objects


def _delete_own_content_marker(delete: Callable[..., Any], item: Mapping[str, Any]) -> None:
    """The content marker at the review's text hash, deleted only while it is the review's own (``feedback_id``, or
    none stored): a not-counted copy of the same text (radar_store.py ``NOT_COUNTED_FIELD``) never takes the counted
    original's marker with it, so the original's text stays guarded and the counters match their rebuild. A marker
    of another review there is left as it is."""
    try:
        delete(ConditionExpression='attribute_not_exists(feedback_id) OR feedback_id = :id',
               ExpressionAttributeValues={':id': item['feedback_id']})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


def whole_upload_key(item: Mapping[str, Any], bucket: str) -> str | None:
    """The key of the whole file ``item`` came from (its ``s3_raw_uri``), or None: a file to list for review.

    A whole file holds every row of one upload, below the raw root of the item's own scope (``raw_root``: ``raw/`` or
    ``ws/{ws}/raw/``): a CSV / JSON upload (``csv_upload/``, ``json_upload/``, ``api/manual_import_handler.py``), a
    form import's original (``feedback_form/import/{form_id}/{run}.{ext}``, ``api/feedback_form_handler.py``) and the
    paste confirm's ``manual_import/{y}/{m}/{d}/{job_id}.json``. A paste file has the shape of a legacy per-item key,
    so a key under ``manual_import/`` is told apart by the item: its own per-item archive (``item_raw_objects``: named
    after its ``source_id``) is not a whole file. Any other key there is: its paste's file (a pasted review's
    ``source_id`` is ``manual-{job_id}-{n}``, never the file's ``{job_id}``, on every paste item since the first
    release; the file's body holds ``job_id`` and ``final_reviews``, which an operator can check, and which this
    run does not read, since the key is listed either way), or a key the run cannot place, listed all the same. In a
    workspace's CSV / JSON or form import folder only a versioned per-item copy (``{stem}/{sha16}.{ext}``, a shape no whole file
    has) named after the item is its own: a source stored under a reserved id before 7.109.00 wrote those. Elsewhere
    under the root (a source's own folder, ``raw/{source}/``), a key that is not the item's own archive (named after
    another item, a versioned copy of another stem, the copy of an item with no ``source_id``) is returned as well
    (7.178.00; before it, such a key was neither deleted nor listed: a copy kept and never said, TENETS.md D5).

    A key outside the item's own root (another workspace's, the deployment's for a workspace item, or under no
    workspace at all) is never a whole file of this scope, and no per-item delete follows it: it is returned too, an
    unknown copy (fail closed). Every key returned is only listed, never deleted, unless it is the deployment's CSV /
    JSON upload and the run is its source's whole-source erasure (``delete_whole_upload``, ``is_deletable_upload``).
    The item's ``s3_raw_uri`` is the link (``stamp_file_archive`` writes the file's URI on every item of the upload),
    so items stored before 7.109.00 are covered too. None for no URI, another bucket, a folder or a ``..`` key.
    """
    key = _raw_uri_key(item, bucket)
    if key is None:
        return None
    root = raw_root(item_scope(item))
    if not key.startswith(root):
        return key
    # The item's own per-item copy (in a whole-file folder a versioned one only: ``_own_raw_key``) goes with it. Any
    # other key under the root, in any folder, is one the per-item delete does not take: listed, never left unsaid.
    return None if item_raw_objects(item, bucket) is not None else key


def is_upload_file(item: Mapping[str, Any], key: str) -> bool:
    """Whether ``key`` is a CSV / JSON upload or a form import's original below the raw root of ``item``'s own
    scope (``_WHOLE_UPLOAD_FOLDERS``): a whole file an item can be found in again (follow-up d's links)."""
    return _in_whole_folder(key, raw_root(item_scope(item)))


def upload_folders(item: Mapping[str, Any]) -> list[str]:
    """The whole-file folders below the raw root of ``item``'s own scope (``_WHOLE_UPLOAD_FOLDERS``), for a review
    list that cannot name the file (follow-up d: an item in more upload files than it records)."""
    root = raw_root(item_scope(item))
    return [root + folder for folder in _WHOLE_UPLOAD_FOLDERS]


def _whole_upload_prefixes(scope: WorkspaceScope | None) -> tuple[str, ...]:
    """The CSV / JSON upload folders of ``scope``'s raw root (the deployment's ``raw/…`` when None)."""
    if scope is None:
        return _WHOLE_UPLOAD_PREFIXES
    return tuple(raw_root(scope) + prefix.removeprefix(RAW_PREFIX) for prefix in _WHOLE_UPLOAD_PREFIXES)


def is_deletable_upload(key: str, scope: WorkspaceScope | None = None) -> bool:
    """Whether ``key`` is a whole file a whole-source erasure deletes itself: the CSV / JSON upload of ``scope`` (the
    deployment's when None; default's own, 7.475.00, for its own whole-source job)."""
    return key.startswith(_whole_upload_prefixes(scope))


def _raw_uri_key(item: Mapping[str, Any], bucket: str) -> str | None:
    """The object key of ``item``'s ``s3_raw_uri`` in ``bucket`` (an object, never a folder), or None."""
    return uri_key(item.get('s3_raw_uri'), bucket)


def uri_key(uri: object, bucket: str) -> str | None:
    """The object key an ``s3://{bucket}/{key}`` URI names (an object, never a folder, no ``..``), or None."""
    if not isinstance(uri, str) or not bucket:
        return None
    parsed = urlparse(uri)
    key = parsed.path.lstrip('/')
    if parsed.scheme != 's3' or parsed.netloc != bucket or '..' in key.split('/') or key.endswith('/'):
        return None
    return key


def import_originals_prefix(item: Mapping[str, Any]) -> str | None:
    """The folder of the S3 import originals of ``item``'s scope (``raw/s3_import/`` or ``ws/{ws}/raw/s3_import/``)
    when ``item`` is an S3 import's (``source_platform`` ``S3 - …``), else None (see the module docstring)."""
    source = item.get('source_platform')
    if not isinstance(source, str) or not source.startswith(S3_IMPORT_LABEL_PREFIX):
        return None
    return raw_root(item_scope(item)) + _IMPORT_ORIGINALS_FOLDER


def import_original_key(item: Mapping[str, Any], bucket: str) -> str | None:
    """(8.00.00, G93) The S3 import original ``item`` came from (its ``import_file_uri``, plugins/s3_import's
    ``import_link``), when it names an object in ``bucket`` under the originals folder of the item's own scope
    (``import_originals_prefix``); None otherwise (an item stored before 8.00.00, or a key outside that folder:
    the folder is listed instead)."""
    prefix = import_originals_prefix(item)
    key = uri_key(item.get('import_file_uri'), bucket)
    return key if prefix is not None and key is not None and key.startswith(prefix) else None


def holds_files(s3: Any, bucket: str, prefix: str) -> bool:
    """Whether any object version holding data is under ``prefix`` (a delete marker is no file). Pages until a
    version appears or the listing ends, so a folder whose first entries are delete markers still counts."""
    paginator = s3.get_paginator('list_object_versions')
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        if any(_under(entry, prefix) for entry in page.get('Versions', [])):
            return True
    return False


def delete_whole_upload(s3: Any, bucket: str, key: str, scope: WorkspaceScope | None = None) -> int:
    """Every version of the whole-file upload at exactly ``key`` (``scope``'s, as ``is_deletable_upload``); the files
    deleted (0 or 1)."""
    if not is_deletable_upload(key, scope):
        raise ValueError('Not a whole-file upload archive')
    return _delete_versions(s3, bucket, key, lambda listed: listed == key)


def delete_whole_upload_copy(s3: Any, bucket: str, key: str, copy: WorkspaceScope) -> int:
    """Every version of the migration's copy, in the migrating default ``copy``, of the deployment's whole-file upload
    at ``key`` (``migration_copy_key``); the files deleted (0 or 1). ValueError for a key that is not one."""
    if not key.startswith(_WHOLE_UPLOAD_PREFIXES):
        raise ValueError('Not a whole-file upload archive')
    copied = _copy_of(key, copy)
    return _delete_versions(s3, bucket, copied, lambda listed: listed == copied)


def object_head(s3: Any, bucket: str, key: str) -> dict[str, Any] | None:
    """(8.00.00) The current object's head at ``key`` (``HeadObject``: its type, metadata and size), None when no
    object is there; any other failure raises."""
    try:
        return s3.head_object(Bucket=bucket, Key=key)
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') in _NOT_FOUND_CODES:
            return None
        raise


def holds_key(s3: Any, bucket: str, key: str) -> bool:
    """Whether an object version holding data is at exactly ``key`` (a delete marker is no file). The listing is in
    key order, ``key`` itself first among the keys it prefixes, so it stops at the first page naming another key."""
    paginator = s3.get_paginator('list_object_versions')
    for page in paginator.paginate(Bucket=bucket, Prefix=key):
        if any(entry.get('Key') == key and entry.get('VersionId') for entry in page.get('Versions', [])):
            return True
        listed = [*page.get('Versions', []), *page.get('DeleteMarkers', [])]
        if any(entry.get('Key') != key for entry in listed):
            return False
    return False


def silver_source_prefix(source: str) -> str | None:
    """``silver/{source}/``: every kept Silver version of ``source``'s items (same rules as ``raw_source_prefix``)."""
    if not source or '/' in source or source in ('.', '..'):
        return None
    return f'{SILVER_PREFIX}{archive_key_stem(source)}/'


def raw_source_prefix(source: str) -> str | None:
    """``raw/{source}/``: every per-item archive of ``source``; None for a whole-upload archive folder.

    The trailing ``/`` keeps source ``web`` from matching the folder of ``web_shop``. A
    source id never contains ``/`` (``SOURCE_ID_RE``), so no other folder can
    be reached from it.
    """
    if not source or '/' in source or source in ('.', '..'):
        return None
    prefix = f'{RAW_PREFIX}{source}/'
    return None if prefix.startswith(_WHOLE_UPLOAD_PREFIXES) else prefix


def delete_raw_prefix_page(s3: Any, bucket: str, prefix: str) -> tuple[int, bool]:
    """Delete the first listing page (≤ 1,000 versions) under ``prefix``: ``(objects deleted, more left)``.

    Every version and delete marker goes, as for one item's archive. The count
    is of files: the distinct keys in the page that still had a version holding
    data (a delete marker alone is no file, so it never counts). No
    listing cursor is kept: what was listed is deleted, so the next call lists
    from the start of the prefix again and sees only what is left (a marker
    naming a version just deleted is not a reliable place to resume from).
    """
    page = s3.list_object_versions(Bucket=bucket, Prefix=prefix, MaxKeys=_MAX_VERSIONS_PER_DELETE)
    versions = [entry for entry in page.get('Versions', []) if _under(entry, prefix)]
    entries = [*versions, *(entry for entry in page.get('DeleteMarkers', []) if _under(entry, prefix))]
    if entries:
        response = s3.delete_objects(Bucket=bucket, Delete={
            'Objects': [{'Key': entry['Key'], 'VersionId': entry['VersionId']} for entry in entries], 'Quiet': True})
        if response.get('Errors'):
            raise RuntimeError(f'{len(response["Errors"])} raw object versions could not be deleted')
    objects = len({entry['Key'] for entry in versions})
    return objects, bool(entries) and bool(page.get('IsTruncated'))


def _under(entry: Mapping[str, Any], prefix: str) -> bool:
    """A listed version / marker under ``prefix`` that names a version id (what DeleteObjects needs)."""
    return str(entry.get('Key', '')).startswith(prefix) and bool(entry.get('VersionId'))
