"""The raw-access guard (docs/multi-workspace.md, "Request flow", step 4): data-path access goes through
shared/ws_repo.py.

Every production module under ``lambda/`` and ``plugins/`` (tests, conftests and the bundled layers left out) is
parsed, and each raw access is counted by its kind:

* a call that reaches a table or the bucket without the workspace layer: ``.Table(…)``, ``.put_object(…)``,
  ``.copy_object(…)``, ``.copy_from(…)``, ``.upload_file(…)``, ``.upload_fileobj(…)``,
  ``.generate_presigned_url(…)``, ``.generate_presigned_post(…)``, ``.delete_object(…)``, ``.delete_objects(…)``,
  ``.put_object_tagging(…)``, ``.create_multipart_upload(…)``, a managed copy (``.copy(…, CopySource=…)``), a
  resource collection's batch delete (``bucket.objects.filter(…).delete()``, ``object_versions``,
  ``multipart_uploads``), ``put`` / ``delete`` on an ``….Object(…)`` or ``….Bucket(…)`` made in the same
  expression, or the ingestors' deployment-wide table (``DeploymentTable(…)``, and ``ingest_table(None, …)`` or
  ``table_view(None, …)`` with the literal None, and the project, job and participants accessors
  (``PROJECT_ACCESSORS``, ``QUALIFIED_ACCESSORS``, ``PARTICIPANT_ACCESSORS``, ``COMMENT_AND_OBJECT_ACCESSORS``,
  ``AGENT_ACCESSORS``) with a
  literal ``workspace=None`` or, for ``get_scoped_item``, a literal None scope; a call passing a scope variable that may be
  None at run time, or leaving the default, is not counted);
* a reference to a data-path table getter of shared/tables.py (``get_feedback_table``, ``get_aggregates_table``,
  ``cached_table``): called, bound to a name or passed on, by its name, an ``import … as`` alias or as an
  attribute (``tables.get_aggregates_table``);
* the low-level client behind a resource or a table (any ``.meta.client``: transactions, batch reads), and the
  layer's private handle (``_unscoped_table``, as an attribute or a string) outside the layer;
* DynamoDB's multi-item calls, in two kinds (``MULTI_ITEM_KINDS``): ``transact`` (``transact_write_items``,
  ``transact_get_items``) and ``batch`` (``batch_get_item``, ``batch_write_item``, ``batch_writer``), counted at every
  attribute that names one: a call on a table, a resource or a client (``table.meta.client.transact_write_items(…)``
  included) and a bound method kept to call later. The same call on the layer's own view (``WorkspaceTable``, which
  checks every entry) is not counted: on ``ws_table(…)`` itself, or on a plain name (never an attribute such as
  ``self._repo``) every binding of which in the module is ``ws_table(…)`` / ``WorkspaceTable(…)`` or a parameter
  annotated exactly ``WorkspaceTable`` (``Optional[…]`` and ``… | None`` too) with no default, where those names are
  imported from shared/ws_repo.py under their own names and bound nowhere else in the module (``VIEW_BUILDERS``). A
  name an import, an ``except … as``, a def, a class, a loop or a ``with … as`` binds is raw. Not seen as bindings:
  ``match``/``case`` captures, ``from … import *`` and relative imports (``from .x import …``); none is in the
  scanned code today, and the exemption is only a counting rule: the layer's runtime checks are the boundary;
* a string that STARTS a data-path partition or object key without the workspace (``'SOURCE#…'``,
  ``f'METRIC#{name}'``, ``'raw/'`` …: ``UNSCOPED_KEY_PREFIXES``): such a key can only name the deployment-wide
  partition, never one workspace's. A project id's claim (``PROJECT_ID#{id}``) is one: only the layer spells it, and
  only the project create calls its writer (``CLAIM_WRITER``); a review link's routing row (``DOCSHARE#{id}``) is
  another, whose writer only the review link create calls (``ROUTE_WRITER``).

``ALLOWED`` names, per module, the phase that moves it (2: the data path, 3: everything else; docs/multi-workspace.md
"Phases"; 0: it stays raw by design, the control plane and the handle plumbing) and how many of EACH kind it still holds. A module's counts must match exactly, and they only shrink: a new raw access fails
(also one that replaces another kind in the same module), and is built on the layer instead (raising an entry is
refused in review), and one removed without lowering its count fails too: every change to the list shows in the diff. Only the layer itself (``LAYER``) is exempt.

Two more rules hold everywhere: a ``WorkspaceScope`` is built only inside the layer (``scope_of``,
``scope_from_message``, ``scope_from_key``; aliases included), and no request-facing module (``lambda/api/``, the
public webhooks, but for the asynchronous workers in ``ASYNC_API_WORKERS``) calls ``scope_from_message`` or
``scope_from_key``: a request's workspace comes from its resolved membership (``scope_of``), never from a field, a
path or a cursor it sent. (``dataclasses.replace`` of a scope is not detected: it still validates the id.) No
request-facing module writes ``workspace_id`` into a mapping either: an operator route's invoke payload names its
workspace only through ``workspace_payload`` (shared/workspace_routing.py), from a resolved membership
(a ``WorkspaceContext``, built only by shared/workspace.py and shared/workspace_members.py), never a body field; a
public route's message (a feedback form's submission, a webhook's delivery) only through
shared/workspace_routing.py ``workspace_payload`` (the one writer), from a ``RoutedWorkspace``: built only there, from the
item its own GetItem of a lookup row (``FORM#{id}``) or of the workspace's ``META`` returned, through the layer's
``scope_from_lookup``, which nothing else calls.

Known limits, each closed by the slice that moves the code: keys joined without a literal prefix
(``'#'.join(('SOURCE', s))``), low-level clients built directly and their single-item calls
(``boto3.client('dynamodb').put_item``, ``get_dynamodb_resource()``), a getter re-exported by another module,
an ``Object`` held in a name before its ``put()``, the objects a collection yields (``for o in
bucket.objects.all(): o.delete()``), S3 reads, and the TypeScript stream and plan-step Lambdas
(``lambda/stream/src``, phase 3) are not counted. A failure lists every module whose counts differ.
"""
from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path
from typing import Final, TypeGuard

import pytest

from shared.test.source_trees import SourceTrees

#: One worker runs this module's tests, so its scans share one parse or scan of each file (shared/test/source_trees.py).
pytestmark = pytest.mark.xdist_group(__name__)

ROOT: Final = Path(__file__).resolve().parents[3]
SCANNED: Final = ('lambda', 'plugins')
#: The one sanctioned home of raw data-path access.
LAYER: Final = frozenset({'lambda/shared/ws_repo.py'})
RAW_CALLS: Final = frozenset({'Table', 'put_object', 'copy_object', 'upload_file', 'upload_fileobj',
                              'generate_presigned_url', 'generate_presigned_post', 'delete_object',
                              'delete_objects', 'copy_from', 'put_object_tagging', 'create_multipart_upload'})
#: The low-level client behind a resource or a table (``table.meta.client.transact_write_items``): every call on
#: it skips the layer's checks.
META_CLIENT: Final = 'meta.client'
#: An S3 copy by the managed transfer (``s3.copy(CopySource=…, …)``; a ``dict.copy()`` takes no ``CopySource``).
S3_COPY: Final = 'copy(CopySource)'
#: A batch delete of a resource collection (``bucket.objects.filter(…).delete()``).
COLLECTION_DELETE: Final = 'collection.delete()'
S3_COLLECTIONS: Final = frozenset({'objects', 'object_versions', 'multipart_uploads'})
#: ``put`` / ``delete`` on an object or bucket resource made in the same expression (``s3.Object(b, k).delete()``).
RESOURCE_CHANGE: Final = 'Object(…).put/delete'
S3_RESOURCES: Final = frozenset({'Object', 'Bucket'})
#: The layer's private handle (shared/ws_repo.py ``WorkspaceTable``): any use of it elsewhere is raw access.
LAYER_PRIVATE: Final = '_unscoped_table'
#: The data path's table getters (shared/tables.py): a table they return is reached without the layer. The projects'
#: and jobs' too: a workspace's projects and jobs are reached through the layer (``ws_table``) since 8.00.00, so what
#: these count is the deployment's own scope and the rows the tables keep deployment-wide (MCP tokens, job rows).
RAW_GETTERS: Final = frozenset({'get_feedback_table', 'get_aggregates_table', 'cached_table', 'get_projects_table',
                                'get_jobs_table'})
#: The ingestors' deployment-wide table (shared/ingest_tables.py): built directly, or asked for with no scope.
DEPLOYMENT_TABLE: Final = 'DeploymentTable'
UNSCOPED_INGEST_TABLE: Final = 'ingest_table(None)'
#: The project stores' own accessors (shared/project_tables.py, shared/project_writes.py, shared/workspace_config.py)
#: asked, in so many words, for the deployment's rows: ``workspace=None`` as a literal, or a literal None as
#: ``get_scoped_item``'s scope (its third positional argument). A store passes its ``workspace`` on; the default is
#: not counted, a spelled-out None is (as ``ingest_table(None)`` is).
#: The job stores (shared/jobs.py, shared/job_notices.py; since 7.29.00) are counted the same way.
PROJECT_ACCESSORS: Final = frozenset({'iter_project_rows', 'transact_project_writes', 'transact_project_actions',
                                      'put_project_item', 'put_project_item_and_increment',
                                      'create_counted_project_child', 'get_scoped_item',
                                      'create_workspace_project', 'iter_registered_project_ids',
                                      'iter_version_rows', 'create_job', 'update_job_status',
                                      'claim_job_execution', 'recover_job_execution_claim', 'notify_project_job',
                                      'JobContext'})
#: The job stores whose names are too common to match alone, by the module they are called through (``module.name``):
#: shared/assist_jobs.py's request side and agents/plan_waits.py's poll (since 7.29.00).
QUALIFIED_ACCESSORS: Final = frozenset({('assist_jobs', 'start'), ('assist_jobs', 'start_owned'),
                                        ('assist_jobs', 'get'), ('assist_jobs', 'owner_pk'), ('plan_waits', 'poll')})
#: The participants stores and what they reach (since 7.31.00, slice 3d: shared/participants_store.py,
#: shared/participants_lists.py, shared/participants_intake.py, shared/participants_erasure.py, the asks' refusals in
#: shared/participants_asks.py, shared/participants_tables.py ``scoped_calls`` / ``scoped_rows`` / ``rows_by_id_in``
#: (their scope by position too), shared/persona_copy.py, the persona
#: promote, shared/engagement_identity.py's gate and shared/engagement_config.py ``brand_name``), counted the same way.
PARTICIPANT_ACCESSORS: Final = frozenset({
    'find_person_id', 'get_person', 'require_person', 'get_people', 'create_person', 'upsert_person', 'update_person',
    'list_people', 'mark_unsubscribed', 'remember_token', 'create_list', 'get_list', 'require_list',
    'get_lists', 'all_lists', 'update_list', 'member_ids', 'list_ids_of_person', 'add_member', 'remove_member',
    'delete_list', 'link', 'unlink', 'project_links', 'collect_people', 'erase_person', 'asks_of_person', 'create_ask',
    'scoped_calls', 'scoped_rows', 'rows_by_id_in', 'copy_personas', 'read_source_personas', 'promote',
    'require_project_access', 'can_view_project', 'brand_name'})
#: The comment threads, persona review and review links and a project's object keys (since 7.37.00, slice 3e:
#: shared/document_comments.py, shared/document_review.py, shared/document_share.py and the review routes' helpers,
#: shared/avatar.py, shared/prototypes.py, api/projects.py's object prefixes, api/product_context.py's upload key),
#: counted the same way. With them, what the 7.37.00 merge threaded of voc-wiki's paths: a thread's addressed marks,
#: the series head and the revised version (shared/document_versions.py, shared/document_history.py), a draft's base
#: (shared/prototype_drafts.py) and a draft's object key and URL (shared/prototypes.py).
COMMENT_AND_OBJECT_ACCESSORS: Final = frozenset({
    'put_thread', 'get_thread', 'list_threads', 'append_reply', 'set_status', 'delete_thread', 'thread_item',
    'comment_key', 'run_review', 'current_share', 'create_share', 'revoke_share', 'count_reviewer_write',
    'avatar_prefix', 'avatar_object_key', 'avatar_object_keys', 'persona_avatar_keys', 'avatar_key_from_uri',
    'delete_superseded_avatars', 'generate_persona_avatar', 'prototype_s3_key', 'prototype_project_prefix',
    'product_docs_project_prefix', 'product_doc_raw_key', 'scoped_object_key', 'get_avatar_cdn_url',
    'prototype_signed_url', 'record_addressed', 'record_threads_addressed', 'series_head_version',
    'require_series_head', 'revise_document', 'series_head', 'drafted_base', 'prototype_draft_s3_key',
    'prototype_draft_signed_url'})
#: The agents store's keys and calls (since 7.80.00, slice 3g3-a: shared/agents_store.py, shared/agent_seed.py's copy of
#: the template), counted the same way: each takes a keyword-only ``workspace``, and a caller passes it only inside one.
AGENT_ACCESSORS: Final = frozenset({
    'agent_key', 'run_key', 'workflow_current_key', 'workflow_revision_key', 'agent_log_key', 'get_agent',
    'list_agents', 'create_agent', 'update_agent', 'set_paused', 'get_workflow', 'list_workflows', 'list_revisions',
    'get_revision', 'create_workflow', 'save_revision', 'archive_workflow', 'get_run', 'list_runs', 'list_events',
    'default_workflow_copy'})
#: The accessors whose scope may also be passed by position, and where.
PROJECT_ACCESSOR_SCOPE_POSITION: Final = {'get_scoped_item': 2, 'scoped_calls': 1, 'scoped_rows': 1,
                                          'rows_by_id_in': 1, 'scoped_object_key': 0}
UNSCOPED_PROJECT_ACCESS: Final = 'project accessor(workspace=None)'
#: DynamoDB's multi-item calls and the kind each is counted in. ``WorkspaceTable`` has the same methods, so a call
#: on one of its views (``VIEW_BUILDERS``, ``VIEW_TYPE``) is scoped, not raw.
#: ``batch_delete`` is named ahead of the layer's own (``WorkspaceTable.batch_delete``, the hard delete's, 4d-2), so
#: from its first line it counts as the layer's on a view and as raw on anything else.
MULTI_ITEM_KINDS: Final = {'transact_write_items': 'transact', 'transact_get_items': 'transact',
                           'batch_get_item': 'batch', 'batch_write_item': 'batch', 'batch_writer': 'batch',
                           'batch_delete': 'batch'}
VIEW_BUILDERS: Final = frozenset({'ws_table', 'WorkspaceTable'})
VIEW_TYPE: Final = 'WorkspaceTable'
#: Where the builders must be imported from (under their own names) for a view to count as one.
LAYER_MODULE: Final = 'shared.ws_repo'
#: Partition and object prefixes of the data path that, at the start of a string, name no workspace. ``PROJECT_ID#``
#: is a project id's deployment-wide claim (since 7.26.00): only the layer spells it (``claim_project_id``,
#: ``project_claim``). ``DOCUMENT_VERSIONS#`` is a project's document-version partition (since 7.27.00): only
#: shared/project_keys.py spells it (``version_partition_key``). ``STATUS#`` is voc-jobs' status index partition
#: (since 7.29.00): only shared/project_keys.py spells it (``job_status_pk``). ``LIST#``, ``PERSON#``, ``EMAIL#``,
#: ``LISTS`` and ``PEOPLE`` are voc-participants' lists, people, address guards and their ``gsi1`` partitions (since
#: 7.31.00): only shared/participants_keys.py spells them. ``DCOMMENTS#`` and ``DCRATE#`` are a series' comment
#: partition and a reviewer's daily counter (since 7.37.00): only shared/project_keys.py spells them; ``DOCSHARE#`` is
#: a review link's row (a workspace's link's routing row): only shared/review_share_audience.py (the trigger bundle's
#: stdlib copy) spells it. ``LIBRARY`` (and ``LIBRARY_CHUNKS#``) and ``library/`` are the Documents Library's partitions
#: and objects (since 7.62.00): only shared/library_keys.py spells them. ``VOICE#`` (a voice session's own partition),
#: ``VOICEUSE#`` (the month's minutes and the live set), ``VOICEDAY#`` and ``VOICERATE#`` (a person's day and minute)
#: are the voice sessions' (since 7.69.00): only shared/voice_sessions.py spells them, and they move with projects.
#: ``AGENT_REGISTRY`` is a workspace's registry of its agents' partitions (since 7.80.00): only the layer spells it
#: (``agent_registry_pk``). ``PRODUCTURL#`` is a project's and a person's link reads a day, ``PRODUCTFILE#`` a
#: person's file reads a day (since 7.104.00): only shared/product_sources.py spells them, and they move with projects.
#: ``PRODUCTX#`` is a project's extracts a minute and a day and a person's a day (since 7.104.00): only
#: shared/product_proposals.py spells it (``extract_counter_keys``, a workspace's under ``WS#{ws}#`` since 7.106.00).
UNSCOPED_KEY_PREFIXES: Final = ('SOURCE#', 'METRIC#', 'DATE#', 'CATEGORY#', 'URGENCY#', 'CHANNEL#', 'SOURCE_RUN#',
                                'raw/', 'silver/', 'PROJECT#', 'TYPE#PROJECT', 'PROJECT_ID#', 'DOCUMENT_VERSIONS#',
                                'STATUS#', 'LIST#', 'PERSON#', 'EMAIL#', 'LISTS', 'PEOPLE', 'DCOMMENTS#', 'DCRATE#',
                                'DOCSHARE#', 'LIBRARY', 'library/', 'VOICE#', 'VOICEUSE#', 'VOICEDAY#', 'VOICERATE#',
                                'AGENT_REGISTRY', 'PRODUCTURL#', 'PRODUCTFILE#', 'PRODUCTX#', 'RDATE#',
                                # (8.00.00, G177) the registry of the reviews stored pending on a Bedrock outage
                                'ENRICH_PENDING')
#: The layer's claim writer (``claim_project_id``) and the one module that may call it: the project create.
CLAIM_WRITER: Final = ('claim_project_id', frozenset({'lambda/shared/project_writes.py'}))
#: The layer's review link route writer (``route_share_id``, since 7.37.00) and the one module that may call it: the
#: review link create.
ROUTE_WRITER: Final = ('route_share_id', frozenset({'lambda/shared/document_share.py'}))
#: Modules that answer requests a client sent (the API, the public webhooks): their workspace is never read from
#: what the client sent.
REQUEST_FACING: Final = ('lambda/api/', 'plugins/_shared/base_webhook.py')
REQUEST_FACING_DIR_PART: Final = '/webhook/'
#: Request-facing modules that are asynchronous workers, not request handlers: their workspace comes from
#: the payload their own handler wrote from a resolved scope.
ASYNC_API_WORKERS: Final = frozenset({'lambda/api/manual_import_processor.py'})

# module: (phase that moves it, {kind: count}). Must match exactly; raising an entry is refused in review (docstring).
# The `transact` and `batch` kinds (MULTI_ITEM_KINDS) were counted from the day the layer gained its own multi-item
# calls: every count of them below is the raw access each module held then, not a new one; each moves with its
# module's phase (2 the data path, 3 everything else; the control plane's own transactions on voc-workspaces, in
# shared/platform_workspaces.py and shared/workspace_members.py, are phase 3 like the workspaces API).
# The `project accessor(workspace=None)` kind was counted from 7.99.00 (3h-S1): the project stores' `workspace` became
# a required keyword, so each call that took the deployment's default before spells `workspace=None` out. Not new
# access: the same calls, now visible here; each leaves its count when its route or job resolves its scope (3h).
# 7.102.00 (3h-S1b) did the same for the job stores, the assists and the participants' gate on the accessor lists
# above: 40 calls that took the default, now counted, each module's beside its entry ("3h-S1b:").
# 7.219.00 (S1c-a) did the same for the participants' stores (PARTICIPANT_ACCESSORS): 51 calls that took the default,
# now counted, each module's beside its entry ("S1c-a:"); the keys' calls (no read) are the keyword guard's alone.
# 7.224.00 (S1c-b) did the same for the agents stores (AGENT_ACCESSORS): 37 calls that took the default, now counted,
# each module's beside its entry ("S1c-b:"); the memory store is on no accessor list, its calls the guard's alone.
ALLOWED: Final[dict[str, tuple[int, dict[str, int]]]] = {
    # (lambda/agents/context_blocks.py has no entry since the merge of main 7.09.04: its one `Table` call moved into
    # `shared.tables.optional_aggregates_table`.)
    # 7.47.00: an engineering agent's run status, one GetItem of voc-engineering's run META (the engineering agents'
    # own table, keyed in the current engineering scope: every workspace's own since 8.00.00, W4).
    # S1c-b: +1 accessor call, the engineering heartbeat's workflow read.
    'lambda/agents/heartbeat/engineering.py': (3, {'Table': 1}),  # (7.590.00: its workflow read is their scope's)
    # S1c-b: +3 accessor calls, the heartbeat's run, workflow and agents reads. 3h-M3s-5: one `_table` opens its
    # tables (Table 2 -> 1), the migration's freeze row's among them.
    'lambda/agents/heartbeat/handler.py': (3, {'DATE#': 1, 'Table': 1}),  # 3g3-r2b: each pass in its own scope
    'lambda/agents/nodes/aggregate_reviews.py': (3, {'get_aggregates_table': 1}),
    'lambda/agents/nodes/select_or_create_project.py': (3, {'get_aggregates_table': 2}),
    # Its SOURCE_RUN# moved to shared/run_rows.py in 7.29.00 (source_run_partition, the workspace's too).
    'lambda/agents/plan_waits.py': (3, {'get_aggregates_table': 1, 'get_jobs_table': 1}),
    # S1c-b: +8 accessor calls, the conductor store's run keys.
    'lambda/agents/store.py': (3, {'Table': 1}),  # 3g3-r2a: every key in the run's bound scope
    # Both paths since the aggregator's slice: a workspace's record writes through `ws_table` (its keys from
    # shared/metric_keys.py `metric_partition`); METRIC#urgent moved to metric_keys (URGENT_PK). Left: the
    # module-level voc-aggregates / voc-idempotency tables (the category+sentiment prefix moved with the counter
    # derivation to shared/counter_dimensions.py, 8.00.00).
    # transact: the arrival and reversal transactions (each Update checked by `WorkspaceTable.check_update` first).
    # Table: 3 since 4d-1, the third voc-workspaces, read only for a workspace's META status
    # (shared/ws_repo.py `workspace_is_active`, the control plane, not a data-path table).
    'lambda/aggregator/handler.py': (2, {'Table': 3, 'meta.client': 2, 'transact': 2}),
    # (8.00.00) The aggregator's counter derivation, moved from aggregator/handler.py with its one literal: the
    # category+sentiment pk `counter_dimensions` names (the aggregator and the counters' rebuild key it through
    # shared/metric_keys.py `metric_partition` when they write).
    'lambda/shared/counter_dimensions.py': (2, {'METRIC#': 1}),
    # Its three Table calls since 7.35.00: the engineering views' handles (voc-engineering, the engineering rows of
    # voc-agents), with the engineering agents (on by default, off with -c engineeringAgents=false); see the engineering modules' entries below. Two more since
    # 7.50.00: the readiness checks' voc-engineering and voc-watermarks (the Issues source's watermarks, read only).
    # (get_projects_table, 7.80.00: the table `_require_deployment_prd` hands to shared/project_writes.py
    # `project_live`, the one GetItem of the deployment's PROJECT#{id} META a PRD run checks, projected to
    # whether it is being deleted; deployment-only by design, which is what it checks)
    # S1c-b: +3 accessor calls, the helpers that take no request context (an agent, a run, the agents list).
    'lambda/api/agents_handler.py': (3, {'Table': 5, 'get_aggregates_table': 1, 'get_projects_table': 1}),  # (7.590.00)
    'lambda/api/ballots_handler.py': (2, {'get_aggregates_table': 1, 'get_projects_table': 2, 'meta.client': 1, 'transact': 1}),
    'lambda/api/chat_handler.py': (3, {'Table': 1}),
    # Both paths since the Data Explorer learned workspaces: its object calls name keys under the request's root
    # (`ws/{ws}/…` built from the resolved scope, ws_repo.s3_prefix; deployment-wide never in `ws/`); a feedback edit's
    # key from shared/feedback_partitions.py `item_key` (its SOURCE# moved there), read and written through
    # `ScopedUpdates`, its by-id query through shared/scoped_query.py. Table: the voc-feedback the view is taken of.
    'lambda/api/data_explorer_handler.py': (
        2, {'Table': 1, 'generate_presigned_url': 1, 'get_aggregates_table': 2, 'put_object': 1}),
    # Phase 0 since 7.76.02 (handle plumbing): every route is proved on both paths by the cross-workspace suite
    # (lambda/api/test/cross_workspace_worlds.py CASES), and every use of its two handles passes the request's
    # scope on (query_partition, table_view, ScopedUpdates, the scoped config readers, bump_data_version and
    # scope_for_caller); no raw call on it. scope_for_caller reads the caller's category-access row in the request's
    # scope (shared/category_gate.py: a workspace's own row inside it, since 7.456.00).
    'lambda/api/feedback_edit_handler.py': (0, {'get_aggregates_table': 1, 'get_feedback_table': 1}),
    # Both paths since the public routes' slice: a workspace's forms through `ws_table`, its stats' partition from
    # shared/feedback_partitions.py `source_partition` (its two SOURCE# literals moved there). Table: the
    # module-level voc-aggregates and voc-feedback the views are taken of.
    'lambda/api/feedback_form_handler.py': (2, {'Table': 2}),
    # Both paths since the operator routes' slice: run rows through shared/run_rows.py (its SOURCE_RUN# moved there),
    # the breaker through shared/plugin_circuit.py. Left: the voc-aggregates handle (`_aggregates`, 7.44.00: one
    # getter for Run now's row, the run status and the web_reviews learned methods, each seen through the request's
    # scope by `table_view`).
    # Phase 0 since 7.76.02 (handle plumbing): every route is proved on both paths by the cross-workspace suite
    # (lambda/api/test/cross_workspace_worlds.py CASES), and every use of `_aggregates()` passes the request's
    # scope on (table_view, run_status with the scope); no raw call on it.
    'lambda/api/integrations_handler.py': (0, {'get_aggregates_table': 1}),
    'lambda/api/logs_handler.py': (3, {'batch': 1, 'get_aggregates_table': 1}),
    # Its three raw/ keys moved to shared/raw_versions.py `raw_root` in 7.67.00 (the workspace's ws/{ws}/raw/ too).
    'lambda/api/manual_import_handler.py': (2, {'Table': 2}),
    'lambda/api/manual_import_processor.py': (2, {'Table': 1}),
    'lambda/api/mcp_tokens_handler.py': (3, {'get_jobs_table': 3, 'get_projects_table': 3, 'meta.client': 1, 'transact': 1}),
    # (8.00.00, W7b item 6) and a merge's citation index rows, in voc-aggregates (shared/review_citations.py: each
    # written in the merged memory's own scope, read from its key).
    # 8.00.00 (the owner's decision of 2026-12-26): +1, an engineering run's note reads its person's way of working
    # (USERFLAGS#{sub}, a person's, every workspace's: shared/ai_writing.py autonomous_write_is_live).
    'lambda/api/memory_handler.py': (3, {'Table': 1, 'get_aggregates_table': 13, 'put_object': 1}),
    # Both paths since the read APIs' slice: every query through shared/scoped_query.py (`ws_table` in a
    # workspace), its partitions from shared/feedback_partitions.py and shared/metric_keys.py. Table: the
    # module-level voc-feedback and voc-aggregates the views are taken of. batch: a page's full items, its keys
    # checked by `WorkspaceTable.check_keys` in a workspace (`WorkspaceTable.batch_get_item` can take it over).
    'lambda/api/metrics_handler.py': (2, {'Table': 2, 'batch': 1, 'meta.client': 1}),
    # 7.104.00: 2 accessor calls fewer: the product context's first write and an upload's record are put by their
    # stores now (shared/product_proposals.py ``write_context``, shared/product_sources.py ``put_source``).
    # 3h-S3b (7.106.00): 1 fewer: the delete's citing documents take the request's scope; the product report's counted
    # create stays the deployment's (its job is 3h-S8's).
    # 3h-S8 part 4: 1 fewer: the product report's counted create takes its job's scope.
    'lambda/api/product_context.py': (3, {'generate_presigned_url': 1, 'get_projects_table': 1}),
    # transact: 2, one of them the client's method kept as `transact` and called later.
    # voc-wiki's prototype builder (merged in 7.33.00): projects.py's prototype store reads the pin forms' table
    # (get_aggregates_table), projects_handler.py's prototype routes read the projects table five more times.
    # 3h-S3a: -4 accessor calls: the project core routes' store calls pass the request's scope
    # (shared/project_request_scope.py).
    # 3h-S8 part 5: +2 accessor calls: the avatar wrapper's workspace is required, so its two deployment callers (the
    # persona generation, its part later, and the avatars' assist, 3h-S6) name None where the wrapper did before.
    # 3h-S8, the second half of part 5: -2 accessor calls, the persona generation's (its names-to-avoid read and its
    # avatar) take its job's scope.
    # 3h-S7 part 2b (7.299.00): -1 accessor call, a prototype's delete takes its workspace.
    # 3h-S6 (the avatars): -5 accessor calls, the avatars' assist (its persona read, the avatar wrapper, the row's key,
    # the signed URL and the superseded-avatar sweep) takes its job's workspace.
    # 3h-S4, part 2: -2 accessor calls, the project delete's object prefixes (`prototype_project_prefix`,
    # `product_docs_project_prefix`) take the request's scope.
    # 3h-S7 part 2c (7.351.00): -2 accessor calls, a prototype's duplicate copies its HTML within its workspace.
    'lambda/api/projects.py': (3, {'batch': 3, 'get_aggregates_table': 1, 'get_feedback_table': 1, 'get_jobs_table': 1, 'get_projects_table': 1, 'meta.client': 2, 'transact': 2}),
    # 3h-S1b: +2 accessor calls, the job row (`create_job` in `_started_job`) and the project assist
    # (`assist_jobs.start`). 3h-S8, part 1: -1, the job row (`create_job`) takes the request's scope; part 2: -1,
    # the project assist's start (`assist_jobs.start`) takes it too; part 3: -2, a document's persona review and
    # "Revise from comments" read their document in the request's and the job's scope (`find_document`).
    # 3h-S7's drafts part 1 (7.357.00): -3 accessor calls, a draft's read, Apply and discard read their job row in the
    # request's scope.
    # Merge of main 7.09.04: -1 accessor call.
    # 8.00.00 (G232): +1 transaction, a composed row and its project's row count in one (the board's partition, the
    # request's scope: _board_pk).
    # 8.00.00 (G179): +1 get_aggregates_table, a job's config records its requester's way of working
    # (shared/artifact_ai_mode.py requester_mode: USERFLAGS#{sub}, a person's row, every workspace's, as the memory
    # API's +1 of the owner's decision of 2026-12-26). (G100) +1 get_projects_table, the handle a deleted project's
    # objects retry is given: shared/project_object_retry.py reads and writes it only through table_view(scope, …).
    'lambda/api/projects_handler.py': (3, {'batch': 1, 'get_aggregates_table': 12, 'get_jobs_table': 3, 'get_projects_table': 17, 'meta.client': 4, 'transact': 3}),
    'lambda/api/radar_handler.py': (3, {'cached_table': 1, 'get_aggregates_table': 1}),
    # Both paths since the S3 import learned workspaces: its object calls name `ws/{ws}/…` keys built from the
    # resolved scope (`_bucket_key`, ws_repo.s3_prefix); its run rows go through shared/s3_import_runs.py's views.
    'lambda/api/s3_import_handler.py': (
        2, {'delete_object': 1, 'generate_presigned_url': 1, 'get_aggregates_table': 2, 'put_object': 1}),
    # One voc-aggregates handle (`_aggregates`, 7.44.00): a scraper's labels, its run rows and the web_reviews learned
    # methods, each seen through the request's scope by `table_view` (the labels through shared/producer_labels.py).
    # Phase 0 since 7.76.02 (handle plumbing): every route is proved on both paths by the cross-workspace suite
    # (lambda/api/test/cross_workspace_worlds.py CASES), and every use of `_aggregates()` passes the request's
    # scope on (table_view, run_status and normalise_label_fields with the scope); no raw call on it.
    # (3h-S1b's 3 accessor calls, the URL analysis assist's start and poll: the request's scope since 8.00.00.)
    # (8.00.00, G157: the shared secret's lease table is the same handle, ``_aggregates``, handed to the request's
    # store clients.)
    'lambda/api/scrapers_handler.py': (0, {'get_aggregates_table': 1}),
    # (3h-S1b's 3 accessor calls, the categories assist's start and poll: the request's scope since 8.00.00.)
    'lambda/api/settings_handler.py': (3, {'Table': 1, 'generate_presigned_url': 3, 'put_object': 1}),
    'lambda/api/users_handler.py': (3, {'Table': 2}),
    'lambda/api/verification_fixture_provider.py': (3, {'get_aggregates_table': 1, 'get_projects_table': 1, 'meta.client': 2, 'transact': 1}),
    # The second: voc-aggregates for GET /platform/costs (shared/platform_costs.py), whose workspace rows are read
    # through ws_table and whose DEPLOYMENT#COST and UNATTRIBUTED#COST rows are no workspace's.
    'lambda/api/workspaces_handler.py': (3, {'cached_table': 2}),
    # 3h-S5: +1 Table (voc-workspaces, the workspace's status) and +1 get_projects_table (a workspace link's own row,
    # `WS#{ws}#DOCSHARE#{id}`, read only once that status says active): the trigger bundle is stdlib-only and cannot
    # take ws_repo; its two key spellings are pinned to shared's (test_project_keys.py), its grants to those keys
    # (core-engagement.test.ts).
    'lambda/auth/board_triggers.py': (3, {'Table': 3, 'get_projects_table': 2}),
    # 8.00.00 (the PR #606 review's cdk-03, main's invitation email restored): the app pool's message trigger, a
    # self-contained bundle (no `shared/`, as board_triggers.py): one Table (voc-aggregates, the brand and design system
    # rows: the deployment's, or the invited workspace's own `WS#{ws}#SETTINGS#…`, its grant those keys alone,
    # core-auth-messages.ts) and the logo's one presigned GET (the deployment's logo, or one under `ws/{ws}/`).
    'lambda/auth/logo_signing.py': (3, {'generate_presigned_url': 1}),
    'lambda/auth/user_messages.py': (3, {'Table': 1}),
    'lambda/briefing/handler.py': (3, {'Table': 1}),
    # 8.00.00 (3h-S10): the brief per workspace; its counter, date and urgency reads go through the layer (only the
    # category-sentiment counter's deployment spelling and the urgent reviews' batch read on the scope's view stay).
    'lambda/briefing/signals.py': (3, {'METRIC#': 1, 'batch': 1}),
    'lambda/custom_resources/model_pin.py': (3, {'Table': 1, 'meta.client': 1}),
    # 7.93.00: the review registries marker's seed, an inline custom resource (no `shared/`, as model_pin.py): one
    # index row read once a deploy (the index and partition the stack's properties name) and the marker's put.
    'lambda/custom_resources/review_registries_marker.py': (3, {'Table': 1, 'meta.client': 1}),
    'lambda/design_capture/capture_handler.py': (3, {'Table': 1}),
    # +1 Table (E2, 7.331.00): voc-workspaces, only a claiming workspace's META status, through
    # shared/workspace_routing.py route_inbox (the claim is read in voc-aggregates); a workspace's own rows go through
    # ws_table (email_intake/state.py).
    'lambda/email_intake/handler.py': (2, {'Table': 3, 'delete_object': 1}),
    'lambda/email_intake/intake.py': (2, {'copy_object': 1}),
    # The raw reader takes its root from the review's own scope (shared/raw_versions.py raw_root), no `raw/` literal.
    # Both paths since 7.13.00: a workspace's job scans and rewrites through `ws_table` (its index partitions from
    # `category_pk` / `urgency_pk`); left: the deployment's one CATEGORY# and URGENCY# spelling (`category_partition`,
    # `urgency_partition`) and the module-level voc-feedback / voc-aggregates tables.
    'lambda/jobs/category_reprocess/handler.py': (2, {'CATEGORY#': 1, 'Table': 2, 'URGENCY#': 1}),
    # Stays raw by design: voc-aggregates for the DEPLOYMENT#COST and UNATTRIBUTED#COST rows (no workspace's; a
    # workspace's WS#{ws}#COST goes through ws_table) and voc-workspaces for a META's status (the control plane).
    'lambda/jobs/cost_rollup/handler.py': (0, {'Table': 2}),
    # Since 7.33.00 (voc-wiki) a prototype draft reads and records its job row (get_jobs_table) and the HTML puts
    # moved to shared/prototype_versions.py and shared/prototype_drafts.py.
    # 3h-S1b: +5 accessor calls, the chain's job progress and outcome (`JobContext`, `update_job_status`).
    # 3h-S8 part 4: -5, those five take the run's scope (each Step Functions step's `run_scope`).
    # Merge of main 7.09.04: -1 `Table` call.
    'lambda/jobs/document_generator/handler.py': (3, {'Table': 5, 'delete_objects': 1, 'get_jobs_table': 2, 'put_object': 1}),
    # 3h-S8 part 5: -1 each, the merge's and the import's accessor calls take the job's scope.
    'lambda/jobs/document_merger/handler.py': (3, {'Table': 2}),
    'lambda/jobs/persona_importer/handler.py': (3, {'Table': 1}),
    # 8.00.00 (G123): voc-projects' TTL removals, recorded in the deployment's AUDIT#delete whichever scope's row the
    # TTL removed (a workspace's named by its id in the record): table-wide by design, as the TTL is.
    'lambda/jobs/projects_ttl_audit/handler.py': (0, {'get_projects_table': 1}),
    # 8.00.00 (G71): +1 transaction, the scan's LAST with its requester and the check that the lock still names them
    # (_put_last); both keys the scope's own (scan_key); the deployment's view (DeploymentTable) has no transaction.
    'lambda/jobs/radar_scan/handler.py': (3, {'Table': 1, 'meta.client': 1, 'transact': 1}),
    # (jobs/retention/boards.py: none since 8.00.00, G82: a row's raw folder is shared/raw_versions.py item_folder's,
    # through shared/feature_requests_raw_gone.py folder_of, the folder the copies are written to.)
    'lambda/jobs/retention/boards_rekey.py': (3, {'meta.client': 1, 'transact': 1}),
    # 7.582.00: the erasure's version deletes of a reached engineering run's objects in voc-eng-workspace, the
    # engineering agents' own bucket (no workspace layer reaches it; its keys are the engineering scope's).
    'lambda/jobs/retention/engineering_objects.py': (3, {'delete_objects': 1}),
    # 7.593.00: the actors walk reads voc-engineering's runs as the deployment's whichever job walks them (the
    # deployment's, or the engineering scope's own workspace's): each run partition names its walked scope itself
    # (WS#{scope}#RUN#…, ``default`` among them, no workspace's), so no workspace's view can hold them. Bounded
    # twice: the walk reads only ``walked_scopes()``'s partitions (engineering_lineage.py), and the worker's role is
    # granted only those (lib/utils/migration-default.ts ``erasureScopesOf``, LOCKSTEP).
    'lambda/jobs/retention/engineering_actors.py': (3, {'ingest_table(None)': 1}),
    'lambda/jobs/retention/handler.py': (3, {'Table': 3}),
    # 7.93.00 (3g-d2): the registries phase's two reads of the deployment's own rows on voc-projects seen as itself
    # (the marker is the deployment's, as is its project index; no workspace has either): the backfill's marker
    # (marker_present, until 7.93.00 workspaces.py's deployment_found) and the project index's page (step).
    'lambda/jobs/retention/registries.py': (3, {'ingest_table(None)': 2}),
    # 8.00.00 (G90): a plan's rows read and rewritten through voc-agents' deployment view whichever job reaches them:
    # they are keyed by plan outside every workspace's partitions by design (shared/plans_store.py plan_key, as the
    # workspace delete's and export's plans), so no workspace's view can hold them; a workspace's job reaches only a
    # plan whose META names it (plan_approvers.py, plans_store.workspace_plan), the deployment's the person's own.
    'lambda/jobs/retention/plan_text.py': (3, {'ingest_table(None)': 1}),
    # (8.00.00, W7b item 6) the citation walk's Query of voc-conversations' kind index, which spans every scope by
    # design (keys only): each conversation found is then read and indexed through its own scope's view.
    'lambda/jobs/retention/review_backfill.py': (3, {'ingest_table(None)': 1}),
    # (8.00.00, decision #4) the scope kinds walk's Query of the same kind index (keys only), every scope's by design:
    # each conversation found is then stamped through its own scope's view (scope_kinds.py ``_stamp``).
    'lambda/jobs/retention/scope_kinds.py': (3, {'ingest_table(None)': 1}),
    # 8.00.00 (G66, G67): an email's copies rows of its sender address, a batch read on the scope's view
    # (table_view: WorkspaceTable checks each key in a workspace; DeploymentTable the deployment's own).
    'lambda/jobs/retention/email_copies.py': (3, {'batch': 1}),
    # 8.00.00 (G70): the knowledge walk reads voc-engineering's connections and voc-agents' connection lists as the
    # deployment's whichever job walks them, as engineering_actors.py: each partition names its walked scope itself
    # (engineering_actors.actor_scopes), so no workspace's view can hold them.
    'lambda/jobs/retention/engineering_knowledge.py': (3, {'ingest_table(None)': 2}),
    # 8.00.00 (stream R3D): the notes walk reads and rewrites the skills' partitions (voc-engineering) and the
    # administrators' partitions (voc-agents) the same way, each partition naming its walked scope itself.
    'lambda/jobs/retention/engineering_notes.py': (3, {'ingest_table(None)': 2}),
    # 8.00.00 (G124): the transcripts' expiry reads voc-engineering's runs as engineering_actors.py does (its
    # partitions name their scope) and deletes transcript versions in voc-eng-workspace, the engineering agents' own
    # bucket, which no workspace layer reaches (as engineering_objects.py), each page's AUDIT#delete row first.
    'lambda/jobs/retention/engineering_transcripts.py': (3, {'delete_objects': 1, 'ingest_table(None)': 1}),
    # 8.00.00 (G91): a whole-file original rewritten without the erased records, put once beside its old version
    # (If-None-Match), its key under the item's own raw root in its scope (raw_root).
    'lambda/jobs/retention/file_rewrite.py': (3, {'put_object': 1}),
    # 8.00.00 (G95): a kept Silver version of an erased item deleted by its version ids, each tombstoned first; its
    # prefix the item's own (silver_item_prefix in its scope).
    'lambda/jobs/retention/silver_history.py': (3, {'delete_objects': 1}),
    # 8.00.00 (the owner's decision of 2026-12-27, the pii_check window): a Silver version re-redacted once its check
    # passed, the redacted one put beside it (If-None-Match), then the old one's versions deleted; the prefix the
    # item's own (silver_item_prefix in its scope).
    'lambda/jobs/retention/silver_redaction.py': (3, {'delete_objects': 1, 'put_object': 1}),
    # 8.00.00 (G104): voc-feature-requests' AUDIT#delete partition read as the deployment's, where every scope's +1
    # delete records are written (a workspace's named in its target); a record's workspace twin in voc-workspaces is
    # updated by its own key (delete_audit.workspace_twin), and a workspace's own job keeps to its records.
    'lambda/jobs/retention/support_audit_ids.py': (3, {'DeploymentTable': 1}),
    # A trial's end (7.71.00): voc-workspaces for the trial, its plugin rows and audit rows (the control plane); its
    # forms go through ws_table (shared/trial_pause.py).
    'lambda/jobs/trial_expiry/handler.py': (0, {'Table': 1}),
    # 4d-2: `ingest_table(None)` is voc-aggregates handed to the closed counter families' readers, which load the
    # workspace's OWN category and dimension settings through it (sweeps.py `_closed_counters`, in the job's scope).
    # Table: voc-projects (7.28.00), handed only to the layer's own project-id calls, which build their keys
    # themselves: the registry's scoped Query (iter_registered_project_ids) and the claim's read and conditional
    # delete (project_claim, release_project_claim), outside every workspace by design; and (the entry after
    # 7.299.00) shared/voice_sessions.py release_workspace_session, a session row's conditional delete by its own
    # key (VOICE#{session}, also outside every workspace). The counts do not move. +1 Table (7.480.00, working):
    # voc-participants, handed only to shared/participants_asks.py release_token, a workspace's token row's
    # conditional delete by its own key (TOKEN#{sha}, outside every workspace by design; the participant_tokens entry).
    # 3g3-c part 4: +1 Table, voc-agents itself for the engineering scope's families the engineering module keys by
    # the scope's id outside WS#{ws}# (CONNECTIONS#{ws}…, ISSUE_RUN#{ws}, ISSUE_TRIAGE#{ws}); sweeps.py checks each
    # partition is that one id's before any call, and the role's grants name that id alone.
    # W6 (7.617.00): +1 Table, voc-agents itself for the heartbeat's registry row of the workspace (the AGENTS_ON
    # partition, outside every workspace's partitions by design; the agents_on entry), deleted only while it names this
    # workspace (shared/agents_on.py release's condition), the role's DeleteItem held to AGENTS_ON. W6b: +1 Table,
    # voc-agents itself for the plans the workspace's agents registry lists, keyed by plan outside every workspace's
    # partitions by design (the plans entry); each is read and written only once its META names this workspace, by
    # the store's own check, and the role's calls are held to the plans' and their slots' prefixes.
    # 8.00.00 (W3b): +1 Table, voc-engineering for a run's routing rows (jobs/workspace_delete/engineering_routing.py),
    # keyed by run outside the workspace's partitions; each is deleted only while it names this workspace.
    'lambda/jobs/workspace_delete/handler.py': (3, {'Table': 6, 'ingest_table(None)': 1}),
    # W6b (7.617.00): voc-agents itself for the plans the workspace's agents registry lists, keyed by plan outside
    # every workspace's partitions by design (jobs/workspace_export/plans.py); each is read only once its META names
    # this workspace, by the store's own check, and the role's reads are held to the plans' prefix.
    'lambda/jobs/workspace_export/handler.py': (3, {'Table': 1}),
    # (8.00.00, W7b item 6) and each memory's citation index rows, in the memory's own scope (index_learned).
    'lambda/memory/extractor/handler.py': (3, {'Table': 1, 'get_aggregates_table': 4}),
    'lambda/memory/scanner/handler.py': (3, {'Table': 1}),
    # The processor's two paths (docs/multi-workspace.md) go through shared/ingest_tables.py `table_view` (its message's
    # scope, or None deployment-wide); its five key literals moved to shared/feedback_partitions.py. Table: the
    # module-level voc-feedback, voc-aggregates and voc-radar the view is taken of; and since 4d-1 voc-workspaces,
    # read only for a workspace message's META status (shared/ws_repo.py `workspace_is_active`, the control plane).
    'lambda/processor/handler.py': (2, {'Table': 4}),
    # A stdlib-only bundle with no shared/ (its module docstring): since 3f (7.38.00) it spells the project partition
    # once (`_project_pk`, the workspace's `WS#{ws}#PROJECT#{id}` built from it) and a project id's claim
    # (`PROJECT_ID#{id}`, read only), each pinned to shared/'s by schemas/project-keys-cases.json; and it deletes
    # only its own text, put a moment before, when the record was deleted meanwhile (`_delete_own_output`).
    'lambda/product_doc_extractor/handler.py': (3, {'PROJECT#': 1, 'PROJECT_ID#': 1, 'Table': 1, 'delete_object': 1,
                                                    'put_object': 1}),
    # 3h-S1b: +15 accessor calls, each step's job status (`update_job_status`) and the completed notice.
    # 3h-S8, the second half of part 5: -16 accessor calls, every step's take its run's scope.
    'lambda/research/research_step_handler.py': (3, {'delete_object': 1, 'get_feedback_table': 1, 'get_projects_table': 1, 'put_object': 2}),
    # S1c-b: +5 accessor calls, a run's resume (its agent and run keys, the run read); -1 at the landing, the
    # last-run-status write's agent key now in shared/agents_store.py's write_last_run_status.
    # (lambda/shared/agent_seed.py: none since 8.00.00, the default agent seeded per scope, its scope passed on.)
    # 3g3-c (c1): the engineering settings' transaction (shared/engineering_settings_rows.py) is sent by
    # shared/agents_store.py's `transact`, counted there.
    # 7.51.00: the run workspace's steering and restart read the supervisor's session rows (voc-engineering, as the
    # Agents API's run monitor does), keyed in the current engineering scope (every workspace's own since 8.00.00, W4).
    'lambda/shared/agents_engineering_run_routes.py': (3, {'Table': 1}),
    # 7.52.00: the docs' publish reads the requesting administrator's way of working (USERFLAGS#{sub} in voc-aggregates,
    # a person's own row, the same in every workspace, as the broker's dial reads it).
    'lambda/shared/agents_engineering_knowledge_routes.py': (3, {'get_aggregates_table': 1}),
    # 7.52.00: the Registry's read of the month's spend ledger by role (voc-engineering, as GET
    # /agents/engineering/spend reads it), keyed in the current engineering scope (every workspace's own since 8.00.00).
    # S1c-b: +2 accessor calls, the engineering registry's revision and workflow reads.
    'lambda/shared/agents_engineering_registry_routes.py': (3, {'Table': 1}),  # (7.590.00: their scope's)
    # 7.60.00: a fine-grained token connection's save reads the connection's live runs (voc-engineering's run registry, as
    # the connections' own store does in agents_handler.py), keyed in the current engineering scope (8.00.00, W4).
    'lambda/shared/agents_engineering_token_routes.py': (3, {'Table': 1}),
    # (7.80.00, 3g3-a: the deployment's four transactions, an agent's pause with its history row among them, go through
    # one helper, ``_transact``; in a workspace every call goes through the layer)
    # S1c-b: +9 accessor calls, the store's own key builds where its function takes no workspace.
    # 8.00.00 review (agents-04): +1 transaction, a workspace's issue-triggered start (``_start_transaction``): its
    # entries checked by the layer (``checked_transact_items``), its ``ISSUE_RUN#{ws}`` claim checked here (the
    # engineering scope's own key, outside ``WS#{ws}#``), as ``run_end_calls`` sends a run's end.
    'lambda/shared/agents_store.py': (3, {'Table': 1, 'meta.client': 2, 'transact': 2}),
    'lambda/shared/avatar.py': (3, {'put_object': 1}),
    # BatchGetItem's one bounded helper (MCP tokens, projects); the layer's `batch_get_item` is the workspace's.
    'lambda/shared/batch_get.py': (0, {'batch': 1, 'meta.client': 1}),
    # 8.00.00 (W7b): the erasure marks' read, a BatchGetItem on the scope's own view (table_view: a workspace's
    # keys checked by the layer), the brief citation index's one multi-item call.
    'lambda/shared/briefing_citations.py': (3, {'batch': 1}),
    # (8.00.00, W7b item 6) the erasure marks of the conversations' and memories' index, read in one BatchGetItem
    # through the scope's view (``marks``), as the briefs' are.
    'lambda/shared/review_citations.py': (3, {'batch': 1}),
    'lambda/shared/cloudfront_signing.py': (3, {'generate_presigned_url': 1}),
    # 7.253.00: the connectors' and scrapers' last-run read, its deployment-wide batch read (a workspace's goes through
    # its own view, uncounted).
    'lambda/shared/connector_last_import.py': (2, {'batch': 1}),
    'lambda/shared/csv_dataset_plan.py': (2, {'batch': 1, 'meta.client': 1}),
    'lambda/shared/data_version.py': (2, {'batch': 1, 'meta.client': 1}),
    'lambda/shared/design_assets.py': (3, {'put_object': 1}),
    'lambda/shared/design_icons.py': (3, {'put_object': 1}),
    'lambda/shared/design_logo.py': (3, {'put_object': 2}),
    # Its transaction goes through `transact_project_writes` since 7.27.00 (`ws_table` in a workspace); left: the
    # deployment's batch delete of a document's revisions (a workspace's go through `WorkspaceTable.batch_delete`).
    # 7.200.00: a deployment project's delete removes each series' comment partition in batches; since 3h-S4 part 2
    # a workspace project's delete too, through the same batch (its keys the workspace's).
    'lambda/shared/comment_series_delete.py': (3, {'batch': 1}),
    # (3h-S4, part 2: shared/document_comments.py's accessor call left: a thread's transaction takes its scope.)
    'lambda/shared/earliest_date.py': (2, {'METRIC#': 1}),
    # 8.00.00 (G82): its one voc-aggregates handle (aggregates_table) also gives the boards' raw sweep rows theirs,
    # put through the scope's view (shared/feature_requests_raw_gone.py queue_sweep).
    'lambda/shared/engagement_config.py': (3, {'cached_table': 1, 'get_aggregates_table': 1}),
    # (lambda/shared/engineering_agent_runs.py: no raw access since 7.590.00, its revision read the agents' scope's.)
    'lambda/shared/feature_boards_limits.py': (3, {'meta.client': 1, 'transact': 1}),
    'lambda/shared/feature_boards_store.py': (3, {'meta.client': 1, 'transact': 1}),
    'lambda/shared/feature_requests_enrich.py': (3, {'get_aggregates_table': 1}),
    # 7.508.00 (B4c): +1 transaction, a new +1 with its request's ConditionCheck (keys from the +1's own pk, in its
    # place), beside create_request's: the deployment's calls take the raw table, so not through the layer's view.
    # 8.00.00: +1 transaction, a kept enrichment with its request's META check (the board's scope).
    'lambda/shared/feature_requests_store.py': (3, {'batch': 1, 'meta.client': 3, 'transact': 3}),
    # 3h-S8 part 2: its window's date and category partitions come from shared/feedback_partitions.py.
    'lambda/shared/feedback.py': (2, {'METRIC#': 1}),
    'lambda/shared/feedback_form_participants.py': (2, {'Table': 1}),
    # (feedback_keys.py has no entry since 8.00.00: its SOURCE# moved to shared/feedback_partitions.py `source_partition`)
    # (8.00.00, G107) a hold: one transaction of the delete job row's check and the held row (shared/held_messages.py).
    'lambda/shared/held_messages.py': (3, {'meta.client': 1, 'transact': 1}),
    'lambda/shared/image_model_quota.py': (3, {'get_aggregates_table': 1}),
    'lambda/shared/job_knowledge.py': (3, {'get_aggregates_table': 1}),
    'lambda/shared/memory_store.py': (3, {'Table': 1, 'batch': 1, 'meta.client': 1}),
    # The counter partitions' one declaration (writer and readers), consolidated: METRIC#urgent from the aggregator
    # and the metrics API (URGENT_PK), and the prefix `metric_partition` names a workspace's counters from.
    # 8.00.00 (G226): +1, the per-source category and sentiment counters' prefix; (the owner's decision of 2026-12-27)
    # +1, the per-source subcategory counters' prefix.
    'lambda/shared/metric_keys.py': (2, {'METRIC#': 18}),
    'lambda/shared/model_config.py': (3, {'Table': 1}),
    'lambda/shared/model_quota_store.py': (3, {'get_aggregates_table': 1}),
    # 3h-S1b: +8 accessor calls, the participants' and asks' project gate (`require_project_access`,
    # `can_view_project`). S1c-a: +15, the project view's, the links', the intake's and the asks' store calls (the
    # deployment's people: the engagement API passes no workspace). -1 (7.292.00's follow-ups): an ask's recipients
    # read their lists through `own_lists` (participants_access.py, counted there).
    # -2 (7.558.00): its two link loops move to participants_lists.py (now `link_while_project_stands`).
    # 8.00.00 (participants per workspace): its 19 accessor calls take the request's scope.
    'lambda/shared/participants_ask_routes.py': (3, {'get_aggregates_table': 1}),
    # (8.00.00, G103: a person's erasure by id took the aggregates handle for the boards erasure's job row; since review
    # cdk-02 the settings API writes it, so the route holds none.)
    # (feature_requests_routes.py, feature_requests_promote.py: none since 8.00.00, the promote takes the board's scope.)
    # (3h-S3c part 5: persona_copy_routes.py's promote left: it takes the request's scope.)
    # +1 batch (the ask's delete): its rows, mirrors and response tokens, the deployment's as every ask is.
    # (7.480.00: the two token mints' `remember_token` calls take the mint's scope, -2 accessor calls.)
    'lambda/shared/participants_asks.py': (3, {'batch': 2}),
    # S1c-a: +2 accessor calls, the deployment path's person read and list removals (`_erase_deployment`).
    'lambda/shared/participants_erasure.py': (3, {'batch': 1, 'project accessor(workspace=None)': 2}),
    # (8.00.00: `link_while_project_stands` puts the scope's links, -1 accessor call.)
    'lambda/shared/participants_lists.py': (3, {'batch': 1}),
    # The deployment's one transaction call of the participants stores (a person's create, a list membership's add
    # since 7.31.00), moved here from participants_store.py; in a workspace they go through `ws_table`.
    'lambda/shared/participants_tables.py': (3, {'meta.client': 1, 'transact': 1}),
    'lambda/shared/persona_copy.py': (3, {'copy_object': 1}),
    'lambda/shared/plans_store.py': (3, {'meta.client': 2, 'transact': 2}),
    'lambda/shared/platform_workspaces.py': (0, {'meta.client': 1, 'transact': 1}),
    'lambda/shared/plugin_circuit.py': (2, {'get_aggregates_table': 2}),
    # Both writers' transactions go through `transact_project_writes` since 7.21.00 (`ws_table` in a workspace); left:
    # the deployment's one call on the table's client.
    'lambda/shared/project_writes.py': (3, {'meta.client': 1, 'transact': 1}),
    'lambda/shared/prompt_labels_store.py': (3, {'Table': 1}),
    # lambda/shared/radar_store.py: none since 7.336.00's landing (its transactions go through
    # shared/participants_tables.py `transact`, the workspace's view in one).
    'lambda/shared/radar_views.py': (3, {'METRIC#': 1}),
    'lambda/shared/raw_object_summary.py': (2, {'raw/': 1}),
    'lambda/shared/raw_versions.py': (2, {'put_object': 1, 'raw/': 1}),
    # lambda/shared/release_watch.py: none since the 8.00.00 review (metrics-feedback-07: its day partitions come from
    # shared/feedback_partitions.py, the scope's own).
    'lambda/shared/retention.py': (3, {'delete_objects': 2, 'raw/': 2}),
    # The run rows' one deployment-wide spelling, consolidated from the integrations API's two (Run now's row and
    # the run status) and the ingestors' one (plugins/_shared/base_ingestor.py); a workspace's partitions come from
    # the layer (source_run_pk).
    'lambda/shared/run_rows.py': (2, {'SOURCE_RUN#': 1}),
    # The deployment's run partition, spelled once (CDK's test reads it); a workspace's from the layer (run_rows).
    'lambda/shared/s3_import_runs.py': (2, {'SOURCE_RUN#': 1}),
    'lambda/shared/s3_versions.py': (3, {'delete_objects': 1}),
    # 8.00.00: its partition's source read back by shared/feedback_partitions.py `partition_source` (SOURCE# 2 -> 0)
    'lambda/shared/silver_provenance.py': (2, {'put_object': 1, 'silver/': 1}),
    # 7.133.00 (3h-M0c): the platform's retention defaults, one GetItem of `PLATFORM#retention` / `config` in the
    # ingestion paths' cache: the platform's setting, not the deployment's data nor any workspace's (no workspace form;
    # docs/multi-workspace.md keeps it out of the migration), like the control plane's own rows (phase 0).
    'lambda/shared/retention_defaults.py': (0, {'Table': 1}),
    'lambda/shared/source_profiles.py': (2, {'Table': 1}),
    # Merge of main 7.09.04: +1 `Table`, `optional_aggregates_table` (the callers' own resource seam). 8.00.00: +1,
    # `env_tables`, the tables a job is handed by name (the adoption rollup's five, raw by design since 7.70.00: each
    # scope's projects and its rollup item go through `table_view`, the rest are the control plane's listing, the
    # deployment's agents and a COUNT of the conversations' index; the daily aggregates check's three, its scope the
    # event's), moved here from each job's handler.
    'lambda/shared/tables.py': (2, {'Table': 4}),
    # A trial's map (7.71.00): one transaction on voc-workspaces' control plane (META's and the listing row's `trial`).
    'lambda/shared/trials.py': (0, {'meta.client': 1, 'transact': 1}),
    'lambda/shared/user_flags.py': (3, {'Table': 1, 'batch': 1, 'meta.client': 1, 'transact': 1}),
    'lambda/shared/workspace_members.py': (0, {'meta.client': 1, 'transact': 1}),
    # The hard delete's request and its cancel (4d-2): each one transaction on voc-workspaces' control plane (META and
    # the listing row's status, the job row, the audit rows), like a workspace's creation above; no data-path key.
    'lambda/shared/workspace_deletes.py': (3, {'meta.client': 2, 'transact': 2}),
    # voc-workspaces opened deployment-wide (one helper, `_workspaces_table`) for the tick's fan-out (the control
    # plane's PLUGIN# list) and, since 4d-1, a workspace's META status before a run or a fan-out invoke. Its run row's
    # partition moved to shared/run_rows.py (source_run_partition), the spelling the API uses too. transact: the
    # tick's claim in voc-idempotency, a one-item transaction.
    'plugins/_shared/base_ingestor.py': (2, {'ingest_table(None)': 1, 'meta.client': 1, 'transact': 1}),
    # 8.00.00 (W5a): voc-agents for a workspace's App row on its own address (``workspace_owns_app``), one GetItem of
    # `pk` and `removed` in the path's workspace's connections: the workspace is the path's, never the body's.
    'plugins/github_issues/webhook/handler.py': (3, {'Table': 1}),
    # The one place an ingestor run opens a table by name, for both paths: the three call sites base_ingestor,
    # circuit_breaker and the webscraper held, consolidated (the deployment-wide tables and voc-workspaces).
    'lambda/shared/ingest_tables.py': (2, {'DeploymentTable': 1, 'Table': 1}),
    # The deployment-wide keys and index partitions of a feedback item, one place for the processor, the in-place
    # refreshes and the gsi4/gsi5 readers (consolidated: the processor's DATE#, CATEGORY#, URGENCY# and SOURCE#,
    # source_updates' CATEGORY# and URGENCY#; CHANNEL# is gsi5pk's, new with the re-key; RDATE# gsi6pk's, the
    # review-date index of 8.00.00).
    # (8.00.00, G177) The pending registry's partition, spelled once (``REGISTRY_PARTITION``): the deployment's; a
    # workspace's is ``scope.key`` of it, read and written through ``table_view`` by the processor, the re-enrich pass
    # and voc-retention.
    'lambda/shared/enrichment_pending.py': (0, {'ENRICH_PENDING': 1}),
    'lambda/shared/feedback_partitions.py': (
        2, {'CATEGORY#': 1, 'CHANNEL#': 1, 'DATE#': 1, 'RDATE#': 1, 'SOURCE#': 1, 'URGENCY#': 1}),
    # The low-level client (``.meta.client``: transactions and batch reads) and getter references, counted since
    # 7.00.00 (ported from 6.14.00's audit). Phase 0: stays raw by design (the control plane, the handle plumbing).
    # 7.104.00 (review round 1, Q4/F4): ``count_once``, the one rate-limit counter, counts several counters in one
    # TransactWriteItems (all or none) on the table it is handed; the caller's table decides the scope.
    'lambda/shared/aws.py': (0, {'meta.client': 2, 'transact': 1}),
    'lambda/shared/persona_feedback_preview.py': (2, {'meta.client': 1}),
    # (8.00.00) The review-date index's backfill mark, read once per container in voc-aggregates: the deployment's
    # row raw, a workspace's through `ws_table` (its index reads through scoped_query and the view's batch read).
    'lambda/shared/review_date_index.py': (2, {'get_aggregates_table': 1}),
    'lambda/shared/request_workspace.py': (0, {'cached_table': 1}),
    'lambda/shared/workspace_plugin_settings.py': (0, {'meta.client': 1, 'transact': 1}),
    # A workspace's rename (7.40.00): one transaction on voc-workspaces' control plane (META's name, the listing row's
    # move, the acting admin's check), like a workspace's creation; no data-path key.
    'lambda/shared/workspace_rename.py': (0, {'meta.client': 1, 'transact': 1}),
    # The projects' and jobs' tables (get_projects_table, get_jobs_table) and the PROJECT# / TYPE#PROJECT keys,
    # counted since the project key builder (shared/project_keys.py): since 8.00.00 a workspace's projects and jobs
    # go through the layer, and these counts are the deployment's own scope and the rows kept deployment-wide (the
    # MCP tokens' and grants' rows included).
    # The platform's listing of workspaces (the control plane), to sweep each workspace's memories.
    'lambda/memory/retention/handler.py': (0, {'Table': 1}),
    'lambda/api/mcp_global_handler.py': (3, {'get_jobs_table': 2, 'get_projects_table': 3}),
    'lambda/shared/assist_jobs.py': (3, {'get_jobs_table': 1}),
    # (8.00.00, focus groups on the library: the grounding reader from shared/persona_grounding_routes.py
    # grounding_reader, the one builder of a request's reader.)
    'lambda/shared/company_personas_routes.py': (3, {'get_projects_table': 1}),
    'lambda/shared/document_review_routes.py': (3, {'get_projects_table': 1}),
    # (8.00.00: the gate and `project_stands` share one table read, `_projects_table`, -1.)
    'lambda/shared/engagement_identity.py': (3, {'get_projects_table': 1}),
    'lambda/shared/job_notices.py': (3, {'get_jobs_table': 1}),
    # Since 7.29.00 every job-row call on these four handles goes through `table_view` / `get_scoped_item`.
    'lambda/shared/jobs.py': (3, {'get_jobs_table': 4}),
    'lambda/shared/mcp_oauth_consent_routes.py': (3, {'get_jobs_table': 1, 'get_projects_table': 1}),
    'lambda/shared/mcp_oauth_routes.py': (3, {'get_jobs_table': 1, 'get_projects_table': 1}),
    # voc-wiki's prototype builder (7.33.00): a version's and a draft's HTML, each one write-once put.
    # 3h-S7's drafts part 1 (7.357.00): -1 accessor call, a draft's object is read in its store's scope.
    'lambda/shared/prototype_drafts.py': (3, {'put_object': 1}),
    'lambda/shared/prototype_versions.py': (3, {'put_object': 1}),
    # Its DOCUMENT_VERSIONS# is the version partition's one spelling, moved from shared/document_versions.py in 7.27.00;
    # its STATUS# the jobs' status index partition's, shared/assist_jobs.py's own two spellings moved here in 7.29.00.
    # Its DCOMMENTS# and DCRATE#: a series' comment partition and a reviewer's counter, moved here in 7.37.00 from
    # shared/document_comments.py and shared/document_share.py (each a workspace's too, through scoped_pk).
    'lambda/shared/project_keys.py': (3, {'DCOMMENTS#': 1, 'DCRATE#': 1, 'DOCUMENT_VERSIONS#': 1, 'PROJECT#': 1,
                                          'STATUS#': 1, 'TYPE#PROJECT': 1}),
    # A review link's DOCSHARE# (7.37.00): the one spelling, which the board pool's stdlib-only trigger bundle ships
    # and shared/project_keys.py review_link_key scopes for a workspace.
    'lambda/shared/review_share_audience.py': (3, {'DOCSHARE#': 1}),
    # voc-participants' keys, moved here in 7.31.00 from shared/participants_store.py, participants_lists.py,
    # participants_asks.py and participants_erasure.py (each a workspace's too, through scoped_pk).
    'lambda/shared/participants_keys.py': (3, {'EMAIL#': 1, 'LIST#': 1, 'LISTS': 1, 'PEOPLE': 1, 'PERSON#': 1}),
    # The Documents Library (7.62.00, docs/documents-library.md): its keys' one spelling (each a workspace's too,
    # through scoped_pk and scoped_object_key); its routes' and extraction's voc-projects handle (every key through
    # table_view and the participants' transact, as the project stores'); its passages' batch writer and delete on
    # the deployment's path (a workspace's through ws_table); and its object view, which checks every key against the
    # scope's own library prefix before S3 (the presigned PUT and GET, the extracted text's put).
    'lambda/shared/library_keys.py': (3, {'LIBRARY': 2, 'library/': 1}),
    'lambda/shared/library_routes.py': (3, {'get_projects_table': 1}),
    # A persona's evidence routes (7.64.00): the project's personas, the deployment's feedback (read by id and by day
    # through shared/feedback_partitions.py, as the project's own), and the caller's category access row.
    'lambda/shared/persona_grounding_routes.py': (3, {'get_aggregates_table': 1, 'get_feedback_table': 1,
                                                      'get_projects_table': 1}),
    # 7.68.00: the Validate step's routes read the projects, the pin forms and their answers. Since 3h-S3c every
    # project read and the assists' start take the request's or the job's scope (the routes' 3 accessor calls and
    # validation_documents.py's 1 left; the pin forms stay the deployment's until 3h-S7).
    'lambda/shared/project_validation_routes.py': (3, {'get_aggregates_table': 1, 'get_feedback_table': 1,
                                                       'get_projects_table': 1}),
    'lambda/shared/library_worker.py': (3, {'get_projects_table': 1}),
    # The Product tab's sources (7.104.00, docs/project-workspace.md): their store (every key takes the workspace; a
    # workspace's since 7.106.00, 3h-S3b, behind the projects seam): the projects table, a source's text put at its
    # derivable key, and the reads' counters, a project's and a person's link reads a day (PRODUCTURL#) and a person's
    # file reads (PRODUCTFILE#, 7.104.00 round 1), kept 2 days, a project's under WS#{ws}# in a workspace (scoped_pk),
    # a person's deployment-wide in every scope since 8.00.00 (G17: one cap a person, as the voice sessions' day and
    # minute); the routes' voc-aggregates handle for those counters.
    'lambda/shared/product_sources.py': (3, {'PRODUCTFILE#': 1, 'PRODUCTURL#': 1, 'get_projects_table': 1,
                                             'put_object': 1}),
    'lambda/shared/product_source_routes.py': (3, {'get_aggregates_table': 1}),
    # The Product tab's extract and proposals (7.104.00): the routes' voc-projects handle (the project's proposals,
    # its context and its lock) and the extract limits' counters in voc-aggregates, the request's scope's since
    # 7.106.00 (3h-S3b).
    'lambda/shared/product_proposal_routes.py': (3, {'get_aggregates_table': 1, 'get_projects_table': 1}),
    # Their store (7.104.00): the extract limits' counters' keys, a project's extracts a minute and a day and a
    # person's a day (PRODUCTX#, 7.109.01: counted here since), kept 2 days; a project's under WS#{ws}# in a workspace
    # (scoped_pk, 7.106.00), a person's deployment-wide in every scope since 8.00.00 (G17), counted only for the deployment until the extract's job moves (`count_extract` refuses a workspace,
    # 3h-S8).
    'lambda/shared/product_proposals.py': (3, {'PRODUCTX#': 3}),
    # The voice sessions (7.69.00, docs/voice-personas.md): their keys' one spelling (a session's own partition, the
    # month's usage, the live set, a person's day and minute: the deployment's in every scope since 3h-S3c, one runtime
    # and one bill), a session's evidence put in scratch/, and the routes' handles (the project's persona and pointer
    # rows, the feedback for the evidence pack, the caller's category access row and the counters). Since 3h-S3c every
    # project row and the transcript job take the request's or the job's scope (the voice_transcripts.py entry and
    # the routes' accessor call left).
    # 8.00.00 (G27): the relay's GET of one session's evidence, presigned for the activate window.
    'lambda/shared/voice_sessions.py': (3, {'VOICE#': 1, 'VOICEDAY#': 1, 'VOICERATE#': 1, 'VOICEUSE#': 2,
                                         'generate_presigned_url': 1, 'put_object': 1}),
    'lambda/shared/voice_session_routes.py': (3, {'get_aggregates_table': 2, 'get_feedback_table': 1,
                                                  'get_projects_table': 1}),
    'lambda/shared/library_index.py': (3, {'batch': 2}),
    'lambda/shared/library_objects.py': (3, {'generate_presigned_url': 2, 'put_object': 1}),
    # The autonomous engineering agents (voc-autonomous, merged in 7.35.00; built with the engineering agents, on by default,
    # administrators only): their own tables and objects (voc-engineering, voc-agents' engineering rows, the
    # voc-eng-workspace bucket, the raw bucket's engineering/ prefix), keyed in the current engineering scope (every
    # workspace's own since 8.00.00, W4: shared/engineering_scope.py). The Agents API's three Table calls are the
    # engineering views' handles.
    'lambda/engineering/agent_memory/store.py': (3, {'transact': 1}),
    'lambda/engineering/board/store.py': (3, {'transact': 2}),
    # 7.51.00: a run's direction, a create-only DIRECTION#v<n> row with META's version, one transaction.
    'lambda/engineering/board/directions.py': (3, {'transact': 1}),
    'lambda/engineering/connectors/cache.py': (3, {'put_object': 2}),
    # (also the deployment's GitHub Apps, 7.45.00: an App's row with its audit row in the connections' partition,
    # written through connections.put_with_audit since 7.54.00)
    'lambda/engineering/connectors/connections.py': (3, {'meta.client': 3, 'transact': 3}),
    # The broker's one Table call is voc-aggregates: the starter's way of working (USERFLAGS#{sub}, shared/ai_mode.py),
    # a person's own row, the same in every workspace by design (the users API's flags are deployment-wide;
    # docs/ways-of-working.md).
    'lambda/engineering/connectors/handler.py': (3, {'Table': 1}),
    # 8.00.00 (W3b): voc-agents for an App's `removed` mark in its scope's connections (app_belongs_to), one GetItem.
    'lambda/engineering/connectors/app_tokens.py': (3, {'Table': 1}),
    'lambda/engineering/conversation/store.py': (3, {'transact': 1}),
    'lambda/engineering/flow/record.py': (3, {'transact': 1}),
    # 7.52.00: a tenets version's draft and decisions, each with its log row, in the connection's partition (the
    # engineering agents' own table, in the current engineering scope).
    'lambda/engineering/knowledge/tenets.py': (3, {'transact': 2}),
    # 7.50.00: Learn's spend, its LEARN#spend row in the run's partition with its spend ledger rows, one transaction
    # (the engineering agents' own table, in the current engineering scope, as the sessions' metering).
    # (7.53.00: also the scheduled cross-run Learn pass's spend, its flow's SPEND# row and the ledger in one
    # transaction, through budget.spent_with_ledger since 7.54.00)
    'lambda/engineering/learning/budget.py': (3, {'meta.client': 1, 'transact': 1}),
    'lambda/engineering/rows.py': (3, {'transact': 1}),
    'lambda/engineering/runtime/delivery.py': (3, {'meta.client': 1, 'transact': 1}),
    # The readiness probe's create-only put of its one object (7.50.00, ws/default/_readiness/probe.json).
    'lambda/engineering/readiness_aws.py': (3, {'put_object': 2}),
    # (7.51.00: the fifth, a child run's Learn budget on voc-engineering; 8.00.00, G173: the aggregates getter, the
    # starter's way of working read at a run's start, a deployment-wide USERFLAGS row, never a workspace's data)
    'lambda/engineering/runtime/handler.py': (3, {'Table': 5, 'get_aggregates_table': 1}),
    # 8.00.00 (P-TOOLS): +1, a long command output's whole file, create-only, under the agent's own keys.
    'lambda/engineering/runtime/harness/main.py': (3, {'put_object': 2}),
    # 7.51.00: a child run's seeds, create-only, under the child's own ws/default/runs/<child>/_seed/.
    'lambda/engineering/runtime/restart.py': (3, {'put_object': 1}),
    # 8.00.00 (W3a): +1 transaction, a workspace's run's start writes its routing rows (RUN_SCOPE#, RUN_SCOPES;
    # shared/engineering_run_scopes.py) in the one transaction with its META: routing data keyed by run, outside every
    # workspace's partitions by design. 8.00.00 (A5, R3A): +1 transaction, a person's signal: its history row with
    # its ACTOR# and NOTE# rows, create-only, keyed by the current scope's run (engineering/run_history.py
    # plain_rows, the history and run partitions of current_ws), as the start's and the status change's.
    'lambda/engineering/runtime/runs.py': (3, {'meta.client': 4, 'transact': 4}),
    'lambda/engineering/runtime/sessions.py': (3, {'meta.client': 2, 'transact': 2}),
    'lambda/engineering/skills/store.py': (3, {'transact': 1}),
    'lambda/engineering/workspace/store.py': (3, {'put_object': 1}),
    # 8.00.00 (G156): a flow month's budget hold, taken and given back in one transaction each (the engineering
    # agents' own table, in the current engineering scope).
    'lambda/engineering/budget_holds.py': (3, {'meta.client': 2, 'transact': 2}),
    # 8.00.00 (G250, Y10): the dependency cache's content-addressed objects, create-only, in the run cache bucket.
    'lambda/engineering/connectors/deps_store.py': (3, {'put_object': 2}),
    # 8.00.00 (G249, Y9): a benchmark's scorecard, create-only, under the agent's own _bench keys. +1 (decision #13):
    # its running token count, create-only objects beside the scorecard (benchmark/case_budget.py `running_prefix`:
    # `<result stem>-tokens/<n>.json`), the same bucket and the request's own result key, so the same agent keys.
    'lambda/engineering/runtime/harness/benchmark_cmd.py': (3, {'put_object': 2}),
    # 8.00.00 (G261): a run's raised caps and their audit row in one transaction (voc-engineering, the run's scope).
    'lambda/engineering/runtime/run_caps_raise.py': (3, {'meta.client': 1, 'transact': 1}),
    # 8.00.00 (S4d): a recount's stored rows read in one batch in the scope it recounts (ingest_tables.table_view: the
    # deployment's counters through its DeploymentTable when the scope is the deployment's, a workspace's through its
    # WorkspaceTable); a workspace's window reads through ws_table. (8.00.00, review cdk-01) +1: the rebuild's window,
    # the scope's rows its counters index lists, read by key the same way (the deployment's listed on `COUNTERS`, no
    # Scan of the table).
    'lambda/shared/aggregates_recount.py': (2, {'batch': 2}),
    # (8.00.00, G138, S4f: a document's lineage takes its reader from shared/persona_grounding_routes.py
    # grounding_reader; no entry.)
    # 8.00.00: the deployment's batch delete of a project's rows (a workspace's through WorkspaceTable.batch_delete).
    'lambda/shared/project_tables.py': (3, {'batch': 1}),
    # 8.00.00 (G136, G139): the write audit's table by its env name, its rows the scope's audit partition.
    'lambda/shared/write_audit.py': (3, {'cached_table': 1}),
}


def _modules() -> list[Path]:
    found = []
    for top in SCANNED:
        for path in sorted((ROOT / top).rglob('*.py')):
            parts = path.relative_to(ROOT).parts
            name = path.name
            if ('test' in parts or 'tests' in parts or 'layers' in parts or 'node_modules' in parts
                    or name.startswith('test_') or name.endswith('_test.py') or name == 'conftest.py'):
                continue
            found.append(path)
    return found


def _unscoped_prefix(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        text = node.value
    elif isinstance(node, ast.JoinedStr) and node.values and isinstance(node.values[0], ast.Constant):
        text = str(node.values[0].value)
    else:
        return None
    return next((prefix for prefix in UNSCOPED_KEY_PREFIXES if text.startswith(prefix)), None)


def _getter_names(tree: ast.AST) -> dict[str, str]:
    """Local name → getter, for each getter imported under its own name or an alias."""
    names = {getter: getter for getter in RAW_GETTERS}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name in RAW_GETTERS and alias.asname:
                    names[alias.asname] = alias.name
    return names


def _called(node: ast.Call) -> str | None:
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return None


def _s3_change(node: ast.Call) -> str | None:
    """The kind of an S3 copy or delete that is not a plain client call (``RAW_CALLS``), or None."""
    func = node.func
    if not isinstance(func, ast.Attribute):
        return None
    if func.attr == 'copy' and any(keyword.arg == 'CopySource' for keyword in node.keywords):
        return S3_COPY
    if func.attr == 'delete' and any(isinstance(inner, ast.Attribute) and inner.attr in S3_COLLECTIONS
                                     for inner in ast.walk(func.value)):
        return COLLECTION_DELETE
    inner = func.value
    if (func.attr in ('put', 'delete') and isinstance(inner, ast.Call) and isinstance(inner.func, ast.Attribute)
            and inner.func.attr in S3_RESOURCES):
        return RESOURCE_CHANGE
    return None


def _call_kind(node: ast.Call) -> str | None:
    name = _called(node)
    if name is None:
        return None
    if isinstance(node.func, ast.Attribute) and name in RAW_CALLS:
        return name
    if name == DEPLOYMENT_TABLE:
        return DEPLOYMENT_TABLE
    if (name in ('ingest_table', 'table_view') and node.args and isinstance(node.args[0], ast.Constant)
            and node.args[0].value is None):
        return UNSCOPED_INGEST_TABLE
    if (name in PROJECT_ACCESSORS | PARTICIPANT_ACCESSORS | COMMENT_AND_OBJECT_ACCESSORS | AGENT_ACCESSORS
            and _spells_no_workspace(node, PROJECT_ACCESSOR_SCOPE_POSITION.get(name))):
        return UNSCOPED_PROJECT_ACCESS
    if _qualified(node) in QUALIFIED_ACCESSORS and _spells_no_workspace(node, None):
        return UNSCOPED_PROJECT_ACCESS
    return _s3_change(node)


def _qualified(node: ast.Call) -> tuple[str, str] | None:
    """``(module, name)`` of a call through a plain module name (``assist_jobs.start(…)``), else None."""
    func = node.func
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        return func.value.id, func.attr
    return None


def _is_none(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and node.value is None


def _spells_no_workspace(node: ast.Call, position: int | None) -> bool:
    """A literal ``workspace=None`` (or ``scope=None``), or a literal None at the accessor's scope position."""
    if any(keyword.arg in ('workspace', 'scope') and _is_none(keyword.value) for keyword in node.keywords):
        return True
    return position is not None and len(node.args) > position and _is_none(node.args[position])


def _reference_kind(node: ast.AST, getters: dict[str, str]) -> str | None:
    """A getter referenced (called, bound to a name or passed on), the low-level client, or the layer's handle."""
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id in getters:
        return getters[node.id]
    if isinstance(node, ast.Constant) and node.value == LAYER_PRIVATE:
        return LAYER_PRIVATE
    if not isinstance(node, ast.Attribute):
        return None
    if node.attr in RAW_GETTERS:
        return node.attr
    if node.attr == 'client' and isinstance(node.value, ast.Attribute) and node.value.attr == 'meta':
        return META_CLIENT
    return LAYER_PRIVATE if node.attr == LAYER_PRIVATE else None


def _kinds(tree: ast.AST) -> Counter[str]:
    """Each raw access of one parsed module, counted by kind (a call name, a reference, or an unscoped key prefix)."""
    kinds: Counter[str] = Counter()
    getters = _getter_names(tree)
    inside_fstring = {id(value) for node in ast.walk(tree) if isinstance(node, ast.JoinedStr) for value in node.values}
    for node in ast.walk(tree):
        kind = _call_kind(node) if isinstance(node, ast.Call) else _reference_kind(node, getters)
        if kind is None and id(node) not in inside_fstring:
            kind = _unscoped_prefix(node)
        if kind is not None:
            kinds[kind] += 1
    kinds.update(_multi_item_kinds(tree))
    return kinds


def _multi_item_kinds(tree: ast.AST) -> Counter[str]:
    """Each attribute naming a multi-item call (``MULTI_ITEM_KINDS``), called or kept, but on a layer view."""
    builders = _view_builders(tree)
    views = _views(tree, builders)
    return Counter(MULTI_ITEM_KINDS[node.attr] for node in ast.walk(tree)
                   if isinstance(node, ast.Attribute) and node.attr in MULTI_ITEM_KINDS
                   and not _on_a_view(node, views, builders))


def _view_builders(tree: ast.AST) -> frozenset[str]:
    """The ``VIEW_BUILDERS`` a module imports, under their own names, from the layer (``LAYER_MODULE``) and binds
    nowhere else (no local def, class, assignment or other import of the name)."""
    imported = {alias.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module == LAYER_MODULE
                for alias in node.names if alias.name in VIEW_BUILDERS and alias.asname is None}
    bindings = Counter(spelling for node in ast.walk(tree) for target, _view in _bindings(node, frozenset())
                       for spelling, _bound in _spellings(target, False))
    return frozenset(name for name in imported if bindings[name] == 1)


def _builds_a_view(value: ast.AST | None, builders: frozenset[str]) -> bool:
    """``ws_table(…)`` or ``WorkspaceTable(…)`` called by its plain name, one the layer's (never ``x.ws_table(…)``)."""
    return isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id in builders


def _is_view_type(node: ast.AST, builders: frozenset[str]) -> bool:
    return isinstance(node, ast.Name) and node.id == VIEW_TYPE and VIEW_TYPE in builders


def _names_the_view_type(annotation: ast.AST | None, builders: frozenset[str]) -> bool:
    """Exactly ``WorkspaceTable``, ``Optional[WorkspaceTable]`` or ``WorkspaceTable | None`` (also as a string)."""
    if isinstance(annotation, ast.Constant) and isinstance(annotation.value, str):
        try:
            annotation = ast.parse(annotation.value, mode='eval').body
        except SyntaxError:
            return False
    if isinstance(annotation, ast.Subscript):
        return (isinstance(annotation.value, ast.Name) and annotation.value.id == 'Optional'
                and _is_view_type(annotation.slice, builders))
    if isinstance(annotation, ast.BinOp) and isinstance(annotation.op, ast.BitOr):
        sides = (annotation.left, annotation.right)
        return (any(_is_view_type(side, builders) for side in sides)
                and any(isinstance(side, ast.Constant) and side.value is None for side in sides))
    return annotation is not None and _is_view_type(annotation, builders)


def _raw_names(node: ast.AST) -> list[str]:
    """The names an import (``as`` included), an ``except … as``, a def or a class binds: never a view."""
    if isinstance(node, ast.Import | ast.ImportFrom):
        return [alias.asname or alias.name.split('.')[0] for alias in node.names]
    if isinstance(node, ast.ExceptHandler):
        return [node.name] if node.name else []
    if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
        return [node.name]
    return []


def _raw_targets(node: ast.AST) -> list[ast.AST]:
    """The targets a loop, an augmented assignment or a ``with … as`` binds: never a view."""
    if isinstance(node, ast.AugAssign | ast.For | ast.AsyncFor | ast.comprehension):
        return [node.target]
    if isinstance(node, ast.withitem) and node.optional_vars is not None:
        return [node.optional_vars]
    return []


def _bindings(node: ast.AST, builders: frozenset[str]) -> list[tuple[ast.AST | str, bool]]:
    """What ``node`` binds (a target, or a name), each with whether it is bound to a layer view."""
    if isinstance(node, ast.Assign):
        return [(target, _builds_a_view(node.value, builders)) for target in node.targets]
    if isinstance(node, ast.AnnAssign):
        bound = (_builds_a_view(node.value, builders) if node.value is not None
                 else _names_the_view_type(node.annotation, builders))
        return [(node.target, bound)]
    if isinstance(node, ast.NamedExpr):
        return [(node.target, _builds_a_view(node.value, builders))]
    if isinstance(node, ast.arguments):
        return _parameters(node, builders)
    return [(target, False) for target in [*_raw_names(node), *_raw_targets(node)]]


def _parameters(node: ast.arguments, builders: frozenset[str]) -> list[tuple[ast.AST | str, bool]]:
    """A signature's parameters: a view only when annotated exactly ``WorkspaceTable`` and without a default (a
    default could be anything); ``*args`` and ``**kwargs`` are raw."""
    positional = [*node.posonlyargs, *node.args]
    defaulted = {id(arg) for arg in positional[len(positional) - len(node.defaults):]}
    defaulted |= {id(arg) for arg, default in zip(node.kwonlyargs, node.kw_defaults, strict=True)
                  if default is not None}
    named = [(arg.arg, id(arg) not in defaulted and _names_the_view_type(arg.annotation, builders))
             for arg in [*positional, *node.kwonlyargs]]
    return [*named, *((arg.arg, False) for arg in (node.vararg, node.kwarg) if arg is not None)]


def _spellings(target: ast.AST | str, is_view: bool) -> list[tuple[str, bool]]:
    """Each spelling ``target`` binds (an unpacking binds each of its parts, raw)."""
    if isinstance(target, str):
        return [(target, is_view)]
    if isinstance(target, ast.Tuple | ast.List | ast.Starred):
        return [(ast.unparse(part), False) for part in ast.walk(target)
                if isinstance(part, ast.Name | ast.Attribute | ast.Subscript) and isinstance(part.ctx, ast.Store)]
    return [(ast.unparse(target), is_view)]


def _views(tree: ast.AST, builders: frozenset[str]) -> set[str]:
    """The receivers (``repo``, ``self._repo``) a module binds to a layer view only: every binding of the spelling is
    the layer's ``ws_table(…)`` / ``WorkspaceTable(…)`` or a parameter annotated exactly ``WorkspaceTable``."""
    bound: dict[str, set[bool]] = {}
    for node in ast.walk(tree):
        for target, is_view in _bindings(node, builders):
            for spelling, view in _spellings(target, is_view):
                bound.setdefault(spelling, set()).add(view)
    return {spelling for spelling, kinds in bound.items() if kinds == {True}}


def _on_a_view(node: ast.Attribute, views: set[str], builders: frozenset[str]) -> bool:
    """A plain name only (``repo.batch_writer()``), never an attribute (``self._repo``: assigned anywhere, from any
    instance), or the builder's own call (``ws_table(…).batch_writer()``)."""
    receiver = node.value
    return _builds_a_view(receiver, builders) or (isinstance(receiver, ast.Name) and receiver.id in views)


#: Every test here scans the whole tree: each file is parsed once for the module (shared/test/source_trees.py).
_TREES: Final = SourceTrees()
_release_trees = _TREES.release()


def _parse(path: Path) -> ast.AST:
    return _TREES.parse(path)


def _rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _all_kinds() -> dict[str, dict[str, int]]:
    found = {}
    for path in _modules():
        if _rel(path) in LAYER:
            continue
        kinds = _kinds(_parse(path))
        if kinds:
            found[_rel(path)] = dict(sorted(kinds.items()))
    return found


def _local_names(tree: ast.AST, name: str) -> set[str]:
    """``name`` and every ``import … as`` alias of it in one module."""
    return {name} | {alias.asname for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
                     for alias in node.names if alias.name == name and alias.asname}


def _call_index(tree: ast.Module) -> tuple[frozenset[str], dict[str, set[str]]]:
    """One module's called names (``_called``) and, by imported name, its ``import … as`` aliases: one walk serves
    every ``_calls_of``."""
    aliases: dict[str, set[str]] = {}
    called: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.asname:
                    aliases.setdefault(alias.name, set()).add(alias.asname)
        elif isinstance(node, ast.Call) and (name := _called(node)) is not None:
            called.add(name)
    return frozenset(called), aliases


_CALL_INDEX: Final = _TREES.derive(_call_index)


def _calls_of(name: str) -> list[str]:
    """Every production module outside the layer that calls ``name`` (by name, alias or as an attribute)."""
    found = []
    for path in _modules():
        if _rel(path) in LAYER:
            continue
        called, aliases = _CALL_INDEX(path)
        if not called.isdisjoint({name} | aliases.get(name, set())):
            found.append(_rel(path))
    return sorted(found)


def _request_facing(module: str) -> bool:
    return (module.startswith(REQUEST_FACING) or REQUEST_FACING_DIR_PART in module) and module not in ASYNC_API_WORKERS


def test_counts_match_the_allowlist():
    """Each module holds exactly the raw access its ``ALLOWED`` entry names, kind by kind (none without one)."""
    actual = _all_kinds()
    expected = {module: kinds for module, (_phase, kinds) in ALLOWED.items()}
    differ = {module: {'allowed': expected.get(module, {}), 'found': actual.get(module, {})}
              for module in sorted(set(actual) | set(expected)) if actual.get(module, {}) != expected.get(module, {})}
    assert not differ, ('raw data-path access differs from ALLOWED: build new access through shared/ws_repo.py, '
                        f'and lower an entry when a module moves: {differ}')


def test_every_entry_names_the_phase_that_moves_it():
    assert all(phase in (0, 2, 3) and kinds and all(count > 0 for count in kinds.values())
               for phase, kinds in ALLOWED.values())


def test_a_scope_is_built_only_in_the_layer():
    assert _calls_of('WorkspaceScope') == []


def test_the_claim_writer_is_called_by_the_project_create_only():
    """The claim is the layer's one write outside a workspace (``PROJECT_ID#{id}``), and only a workspace's project
    create makes it (shared/project_writes.py ``create_workspace_project``)."""
    name, callers = CLAIM_WRITER
    assert set(_calls_of(name)) == callers


def test_the_route_writer_is_called_by_the_review_link_create_only():
    """A review link's routing row is the layer's other write outside a workspace (``DOCSHARE#{id}``), and only a
    workspace's link create makes it (shared/document_share.py ``create_share``)."""
    name, callers = ROUTE_WRITER
    assert set(_calls_of(name)) == callers


def test_no_request_facing_module_takes_its_scope_from_what_was_sent():
    """A request's workspace is its resolved membership (``scope_of``), never a field, a path or a cursor."""
    assert [module for name in ('scope_from_message', 'scope_from_key', 'scope_from_lookup', 'event_scope')
            for module in _calls_of(name) if _request_facing(module)] == []


def test_the_rules_see_aliases(tmp_path):
    sample = tmp_path / 'sample.py'
    sample.write_text('from shared.ws_repo import WorkspaceScope as S\nscope = S(x)\n', encoding='utf-8')
    tree = _parse(sample)
    assert any(isinstance(node, ast.Call) and _called(node) in _local_names(tree, 'WorkspaceScope')
               for node in ast.walk(tree))
    assert _request_facing('plugins/github_issues/webhook/handler.py')
    assert _request_facing('lambda/api/metrics_handler.py')
    assert not _request_facing('lambda/api/manual_import_processor.py')
    assert not _request_facing('lambda/processor/handler.py')


#: The message field naming the workspace (shared/ws_repo.py WORKSPACE_FIELD), by its literal and its name.
WORKSPACE_FIELD_LITERAL: Final = 'workspace_id'
WORKSPACE_FIELD_NAME: Final = 'WORKSPACE_FIELD'


def _names_the_workspace_field(node: ast.AST | None) -> bool:
    return ((isinstance(node, ast.Constant) and node.value == WORKSPACE_FIELD_LITERAL)
            or (isinstance(node, ast.Name) and node.id == WORKSPACE_FIELD_NAME)
            or (isinstance(node, ast.Attribute) and node.attr == WORKSPACE_FIELD_NAME))


def _workspace_field_writes(tree: ast.AST) -> list[int]:
    """Lines that put ``workspace_id`` into a mapping: a dict display key, ``x['workspace_id'] = …``, or a
    keyword ``workspace_id=`` of a call (``dict(...)``). A logger's ``extra={…}`` is a log line, not a message."""
    log_extras = {id(keyword.value) for node in ast.walk(tree) if isinstance(node, ast.Call)
                  for keyword in node.keywords if keyword.arg == 'extra'}

    def writes(node: ast.AST) -> TypeGuard[ast.Dict | ast.Subscript | ast.Call]:
        if isinstance(node, ast.Dict):
            return id(node) not in log_extras and any(map(_names_the_workspace_field, node.keys))
        if isinstance(node, ast.Subscript):
            return isinstance(node.ctx, ast.Store) and _names_the_workspace_field(node.slice)
        if isinstance(node, ast.Call):
            return any(keyword.arg == WORKSPACE_FIELD_LITERAL for keyword in node.keywords)
        return False

    return sorted(node.lineno for node in ast.walk(tree) if writes(node))


def test_no_request_facing_module_writes_the_workspace_field_into_a_message():
    """A request's body never chooses the workspace its feedback lands in: no module under ``lambda/api/`` (nor a
    webhook) puts ``workspace_id`` into a mapping it could queue or send, and the source policy every producer applies
    drops it (shared/source_policy.py ``apply_source_policy``). A plugin ingestor's run in a workspace sets it from its
    verified scope (plugins/_shared/base_ingestor.py ``send_to_queue``); an operator route's invoke payload (Run now,
    a scraper's run) gets it only through ``PAYLOAD_WRITER``, from the request's resolved membership (below)."""
    found = {_rel(path): lines for path in _modules()
             if _request_facing(_rel(path)) or _rel(path) in ASYNC_API_WORKERS
             if (lines := _workspace_field_writes(_parse(path)))}
    assert found == {}


#: The one helper a request-facing module names a workspace on a payload or message with (an operator route's invoke
#: payload, a form's submission, a webhook's delivery), its module and its workspace parameter, and the only two types
#: that parameter may be: a request's resolved membership, or the workspace a stored lookup row routes to.
PAYLOAD_WRITER: Final = ('lambda/shared/workspace_routing.py', 'workspace_payload', 'source')
WORKSPACE_SOURCES: Final = frozenset({'WorkspaceContext', 'RoutedWorkspace'})
#: Where a ``WorkspaceContext`` (a resolved membership) is built: the request middleware and the members' changes.
CONTEXT_BUILDERS: Final = ('lambda/shared/workspace.py', 'lambda/shared/workspace_members.py')
#: The one module that reads a public entry point's lookup row and builds its ``RoutedWorkspace``.
LOOKUP_READER: Final = 'lambda/shared/workspace_routing.py'
#: The strongly consistent GetItem (shared/aws.py) the lookup reader reads its stored rows with.
STORED_ROW_READ: Final = 'consistent_item'


def _function(module: str, name: str) -> ast.FunctionDef:
    tree = _parse(ROOT / module)
    return next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == name)


def test_the_payload_writer_has_one_home():
    """No other module defines a writer of its own: every caller imports the one."""
    defining = [_rel(path) for path in _modules()
                if any(isinstance(node, ast.FunctionDef) and node.name == PAYLOAD_WRITER[1]
                       for node in ast.walk(_parse(path)))]
    assert defining == [PAYLOAD_WRITER[0]]


def test_the_payload_writer_takes_the_field_from_a_server_side_workspace_only():
    """``workspace_payload(payload, source)``: it drops a ``workspace_id`` the payload carries, refuses anything but a
    ``WorkspaceContext`` or a ``RoutedWorkspace`` (exactly those two, in its one ``isinstance``), and its one write of
    the field is ``source.ws``, after every other field. So the workspace an operator route's run, a form's submission
    or a webhook's delivery lands in is the one the server resolved (a membership, a stored lookup row), never a body
    field (a request-facing module holds no other way: the rule above; a ``WorkspaceContext`` is built only by
    ``CONTEXT_BUILDERS``, a ``RoutedWorkspace`` only by ``LOOKUP_READER``)."""
    module, name, parameter = PAYLOAD_WRITER
    function = _function(module, name)
    [context] = [arg.arg for arg in function.args.args if arg.arg == parameter]
    [check] = [node for node in ast.walk(function) if isinstance(node, ast.Call) and _called(node) == 'isinstance']
    assert isinstance(check.args[0], ast.Name)
    assert check.args[0].id == context
    assert {node.id for node in ast.walk(check.args[1]) if isinstance(node, ast.Name)} == WORKSPACE_SOURCES
    writes = [node for node in ast.walk(function) if isinstance(node, ast.Dict) and any(map(_names_the_workspace_field,
                                                                                          node.keys))]
    assert len(writes) == 1
    [display] = writes
    assert _names_the_workspace_field(display.keys[-1]), 'the workspace goes after every other field'
    value = display.values[-1]
    assert isinstance(value, ast.Attribute)
    assert value.attr == 'ws'
    assert isinstance(value.value, ast.Name)
    assert value.value.id == context


def test_a_resolved_membership_is_built_only_by_the_control_plane():
    """``WorkspaceContext(…)`` (what ``workspace_payload`` and shared/workspace_plugin_store.py accept as a resolved
    request) is built only where a membership is resolved or changed, never by a request-facing module."""
    assert _calls_of('WorkspaceContext') == sorted(CONTEXT_BUILDERS)


def test_a_routed_workspace_is_built_only_from_a_stored_row():
    """A public entry point's workspace (``RoutedWorkspace``, which ``workspace_payload`` accepts) is built only by
    ``LOOKUP_READER``, and the layer's ``scope_from_lookup`` is called only there, each time on an item that module
    read itself (``STORED_ROW_READ``, shared/aws.py's strongly consistent GetItem, imported under its own name), never
    on a value the caller sent: no request-facing module calls either."""
    assert _calls_of('RoutedWorkspace') == [LOOKUP_READER]
    assert _calls_of('scope_from_lookup') == [LOOKUP_READER]
    tree = _parse(ROOT / LOOKUP_READER)
    functions = {node.name: node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
    assert any(isinstance(node, ast.ImportFrom) and node.module == 'shared.aws'
               and any(alias.name == STORED_ROW_READ and alias.asname is None for alias in node.names)
               for node in ast.walk(tree))
    assert STORED_ROW_READ not in functions
    callers = [function for function in functions.values()
               if any(isinstance(node, ast.Call) and _called(node) == 'scope_from_lookup' for node in ast.walk(function))]
    assert callers
    for function in callers:
        stored = {target.id for node in ast.walk(function) if isinstance(node, ast.Assign)
                  and isinstance(node.value, ast.Call) and _called(node.value) == STORED_ROW_READ
                  for target in node.targets if isinstance(target, ast.Name)}
        arguments = [node.args for node in ast.walk(function) if isinstance(node, ast.Call)
                     and _called(node) == 'scope_from_lookup']
        assert all(len(args) == 1 and isinstance(args[0], ast.Name) and args[0].id in stored for args in arguments), (
            function.name)
        # The row is never rebound between the read and the call (no other assignment to the name).
        rebound = [node for node in ast.walk(function) if isinstance(node, ast.Assign | ast.AugAssign | ast.AnnAssign)
                   and not (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
                            and _called(node.value) == STORED_ROW_READ)
                   and any(isinstance(target, ast.Name) and target.id in stored
                           for target in (node.targets if isinstance(node, ast.Assign) else [node.target]))]
        assert rebound == [], function.name


def test_the_workspace_field_rule_sees_each_write(tmp_path):
    sample = tmp_path / 'sample.py'
    sample.write_text(
        "a = {'workspace_id': ws}\n"
        "b = {WORKSPACE_FIELD: ws}\n"
        "message['workspace_id'] = ws\n"
        "c = dict(text='t', workspace_id=ws)\n"
        "logger.info('x', extra={'workspace_id': ws})\n"
        "d = body.get('workspace_id')\n",
        encoding='utf-8')
    assert _workspace_field_writes(_parse(sample)) == [1, 2, 3, 4]


def test_the_async_api_workers_exist():
    assert all((ROOT / module).is_file() for module in ASYNC_API_WORKERS)


def test_the_scan_sees_each_kind_of_raw_access(tmp_path):
    """The detector itself: each kind is counted, and the scoped forms are not (so the guard can fail)."""
    sample = tmp_path / 'sample.py'
    sample.write_text(
        "from shared.tables import get_feedback_table as feedback\n"
        "from shared.ws_repo import WorkspaceTable, ws_table\n"
        "t = resource.Table('x')\n"
        "s3.put_object(Bucket='b', Key='k')\n"
        "s3.copy_object(Bucket='b', Key='k', CopySource={})\n"
        "a = 'SOURCE#web'\n"
        "b = f'METRIC#{name}'\n"
        "c = f'raw/{source}/'\n"
        "d = f'WS#{ws}#SOURCE#{source}'\n"
        "e = 'FEEDBACK#x'\n"
        "f = f'{prefix}SOURCE#'\n"
        "g = repo.get_item({'pk': key})\n"
        "h = feedback()\n"
        "i = tables.get_aggregates_table()\n"
        "j = f'silver/{source}/'\n"
        "s3.upload_file('f', 'b', 'k')\n"
        "s3.upload_fileobj(f, 'b', 'k')\n"
        "k = cached_table(resource, 'voc-radar')\n"
        "s3.generate_presigned_url('put_object', Params={})\n"
        "s3.delete_object(Bucket='b', Key='k')\n"
        "l = DeploymentTable(table)\n"
        "m = ingest_tables.DeploymentTable(table)\n"
        "n = ingest_table(None, resource, 'voc-workspaces')\n"
        "o = ingest_table(scope, resource, 'voc-aggregates')\n"
        "p = table_view(None, table)\n"
        "q = table_view(scope, table)\n"
        # The project accessors: a spelled-out workspace=None is the deployment's path, a scope passed on is not.
        "pr = iter_project_rows(table, 'p1', workspace=None)\n"
        "pw = project_writes.transact_project_writes(table, [], workspace=None)\n"
        "ps = iter_project_rows(table, 'p1', workspace=scope)\n"
        "pd = iter_project_rows(table, 'p1')\n"
        "pi = put_project_item(table, 'p1', item, workspace=None)\n"
        "pa = transact_project_actions(table, 'p1', [], workspace=None)\n"
        "pc = put_project_item_and_increment(table, 'p1', item, 'document_count', workspace=None)\n"
        "pn = create_counted_project_child(table, 'p1', 'doc', build, workspace=None)\n"
        "pg = get_scoped_item(table, key, None)\n"
        "ph = get_scoped_item(table, key, scope)\n"
        "pp = create_workspace_project(table, item, workspace=None)\n"
        "pq = iter_registered_project_ids(table, workspace=None)\n"
        "pv = iter_version_rows(table, 'p1', workspace=None)\n"
        "pu = iter_version_rows(table, 'p1', workspace=scope)\n"
        # The job stores (7.29.00), by name and, for the common names, through their module.
        "jc = create_job('p1', 'research', 'config', {}, workspace=None)\n"
        "ju = jobs.update_job_status('p1', 'j1', 'running', 10, workspace=None)\n"
        "jx = JobContext('p1', 'j1', workspace=None)\n"
        "jn = notify_project_job('p1', 'j1', 'failed', workspace=None)\n"
        "jw = notify_project_job('p1', 'j1', 'failed', workspace=scope)\n"
        "ja = assist_jobs.start(pk, 'assist_x', {}, worker_function='w', initiated_by=None, workspace=None)\n"
        "jg = assist_jobs.get(pk, 'job_1', workspace=None)\n"
        "jp = plan_waits.poll(wait, {}, workspace=None)\n"
        "jd = config.get('key', workspace=None)\n"
        # The participants stores and what they reach (7.31.00): by name, and scoped_calls by position too.
        "qa = create_list(table, {}, 'sub', workspace=None)\n"
        "qb = erase_person(table, 'per_1', legal_basis='b', actor={}, workspace=None)\n"
        "qc = scoped_calls(table, None)\n"
        "qd = scoped_calls(table, scope)\n"
        "qe = persona_copy.copy_personas(table, s3, 'b', workspace=None)\n"
        "qf = engagement_config.brand_name(workspace=None)\n"
        "qg = f'PERSON#{person_id}'\n"
        # The comment, review link and object stores (7.37.00): by name, and scoped_object_key by position too.
        "qh = comments.put_thread(table, item, workspace=None)\n"
        "qi = document_share.create_share(table, project_id='p', series={}, document_id='d', creator={}, values={},"
        " workspace=None)\n"
        "qj = prototype_s3_key('p', 'd', workspace=None)\n"
        "qk = scoped_object_key(None, 'prototypes/p/')\n"
        "ql = scoped_object_key(scope, 'prototypes/p/')\n"
        # The agents store (7.80.00): by name, a spelled-out workspace=None counted, a scope passed on not.
        "qm = store.get_agent(table, 'ag_0123456789ab', workspace=None)\n"
        "qn = agent_seed.default_workflow_copy(table, 'n', caller, workspace=None)\n"
        "qo = store.list_agents(table, workspace=scope)\n"
        "registry = f'AGENT_REGISTRY#{ws}'\n"
        "thread_pk = f'DCOMMENTS#{project_id}#{series_id}'\n"
        "link = f'DOCSHARE#{share_id}'\n"
        # A project id's claim, and a document-version partition, spelled outside the layer and the key builders.
        "claim = f'PROJECT_ID#{project_id}'\n"
        "versions = f'DOCUMENT_VERSIONS#PROJECT#{project_id}'\n"
        # The multi-item calls: raw on a table, a resource or a client, and a bound method kept for later ...
        "r = table.meta.client.transact_write_items(TransactItems=[])\n"
        "s = client.transact_get_items(TransactItems=[])\n"
        "transact = table.meta.client.transact_write_items\n"
        "u = dynamodb.batch_get_item(RequestItems={})\n"
        "v = client.batch_write_item(RequestItems={})\n"
        "with table.batch_writer() as writer:\n"
        "    writer.put_item(Item={})\n"
        # ... but not on the layer's view (built here, or a parameter of its type) ...
        "view = ws_table(scope, table)\n"
        "view.transact_write_items([])\n"
        "view.batch_delete([])\n"
        "ws_table(scope, table).batch_get_item([])\n"
        "def scoped(repo: WorkspaceTable):\n"
        "    repo.batch_writer()\n"
        # ... unless the name is also bound to something else, or the call reaches past the view.
        "mixed = ws_table(scope, table)\n"
        "mixed = table\n"
        "mixed.batch_writer()\n"
        "mixed.batch_delete([])\n"
        "view.meta.client.transact_write_items(TransactItems=[])\n",
        encoding='utf-8')
    assert _kinds(_parse(sample)) == Counter({
        'Table': 1, 'put_object': 1, 'copy_object': 1, 'get_feedback_table': 1, 'get_aggregates_table': 1,
        'SOURCE#': 1, 'METRIC#': 1, 'raw/': 1, 'silver/': 1, 'upload_file': 1, 'upload_fileobj': 1,
        'cached_table': 1, 'generate_presigned_url': 1, 'delete_object': 1, 'DeploymentTable': 2,
        'ingest_table(None)': 2, 'project accessor(workspace=None)': 28, 'PROJECT_ID#': 1, 'DOCUMENT_VERSIONS#': 1,
        'PERSON#': 1, 'DCOMMENTS#': 1, 'DOCSHARE#': 1, 'AGENT_REGISTRY': 1,
        'transact': 4, 'batch': 5,
        # The low-level client itself (7.00.00's rule), beside the multi-item calls made on it.
        'meta.client': 3})


_LAYER_IMPORT: Final = 'from shared.ws_repo import WorkspaceTable, ws_table\n'
_ON_A_PARAMETER: Final = 'def f(repo: {annotation}):\n    repo.batch_writer()\n'
_ON_A_BOUND_VIEW: Final = 'view = ws_table(s, t)\n{rebinding}view.batch_writer()\n'


@pytest.mark.parametrize(('source', 'raw'), [
    # Annotations: exactly WorkspaceTable, as a name or a string, or optional.
    (_LAYER_IMPORT + _ON_A_PARAMETER.format(annotation='WorkspaceTable'), 0),
    (_LAYER_IMPORT + _ON_A_PARAMETER.format(annotation="'WorkspaceTable'"), 0),
    (_LAYER_IMPORT + _ON_A_PARAMETER.format(annotation='Optional[WorkspaceTable]'), 0),
    (_LAYER_IMPORT + _ON_A_PARAMETER.format(annotation='WorkspaceTable | None'), 0),
    (_LAYER_IMPORT + _ON_A_PARAMETER.format(annotation="'WorkspaceTable | None'"), 0),
    (_LAYER_IMPORT + _ON_A_PARAMETER.format(annotation='WorkspaceTable | Any'), 1),
    (_LAYER_IMPORT + _ON_A_PARAMETER.format(annotation='list[WorkspaceTable]'), 1),
    (_LAYER_IMPORT + _ON_A_PARAMETER.format(annotation="'WorkspaceTableLike'"), 1),
    (_LAYER_IMPORT + _ON_A_PARAMETER.format(annotation='Any'), 1),
    (_ON_A_PARAMETER.format(annotation='WorkspaceTable'), 1),
    # A parameter with a default could be bound to anything: raw, positional or keyword-only.
    (_LAYER_IMPORT + _ON_A_PARAMETER.format(annotation='WorkspaceTable = None'), 1),
    (_LAYER_IMPORT + _ON_A_PARAMETER.format(annotation='WorkspaceTable | None = None'), 1),
    (_LAYER_IMPORT + 'def f(*, repo: WorkspaceTable = fallback):\n    repo.batch_writer()\n', 1),
    (_LAYER_IMPORT + 'def f(*, repo: WorkspaceTable):\n    repo.batch_writer()\n', 0),
    (_LAYER_IMPORT + 'def f(other=1, /, repo: WorkspaceTable = None):\n    repo.batch_writer()\n', 1),
    # Only a plain name is exempt, never an attribute receiver.
    (_LAYER_IMPORT + 'class C:\n    def __init__(self, s, t):\n        self.repo = ws_table(s, t)\n\n'
     '    def go(self):\n        self.repo.batch_writer()\n', 1),
    # Builders: the layer's own, imported under its own name and bound nowhere else.
    (_LAYER_IMPORT + _ON_A_BOUND_VIEW.format(rebinding=''), 0),
    (_LAYER_IMPORT + 'ws_table(s, t).batch_writer()\n', 0),
    (_LAYER_IMPORT + 'view = WorkspaceTable(s, t)\nview.batch_writer()\n', 0),
    (_ON_A_BOUND_VIEW.format(rebinding=''), 1),
    ('from helpers import ws_table\n' + _ON_A_BOUND_VIEW.format(rebinding=''), 1),
    ('from shared.ws_repo import ws_table as wt\nview = wt(s, t)\nview.batch_writer()\n', 1),
    ('def ws_table(s, t):\n    return t\n' + _ON_A_BOUND_VIEW.format(rebinding=''), 1),
    (_LAYER_IMPORT + 'def ws_table(s, t):\n    return t\n' + _ON_A_BOUND_VIEW.format(rebinding=''), 1),
    ('from shared import helpers\nview = helpers.ws_table(s, t)\nview.batch_writer()\n', 1),
    (_LAYER_IMPORT + 'helpers.ws_table(s, t).batch_writer()\n', 1),
    # A name an import, an except clause, a def or a class (re)binds is raw.
    (_LAYER_IMPORT + _ON_A_BOUND_VIEW.format(rebinding='import boto3 as view\n'), 1),
    (_LAYER_IMPORT + _ON_A_BOUND_VIEW.format(rebinding='from x import table as view\n'), 1),
    (_LAYER_IMPORT + _ON_A_BOUND_VIEW.format(rebinding='try:\n    pass\nexcept Exception as view:\n    pass\n'), 1),
    (_LAYER_IMPORT + _ON_A_BOUND_VIEW.format(rebinding='def view():\n    pass\n'), 1),
    (_LAYER_IMPORT + _ON_A_BOUND_VIEW.format(rebinding='class view:\n    pass\n'), 1),
    (_LAYER_IMPORT + _ON_A_BOUND_VIEW.format(rebinding='for view in tables:\n    pass\n'), 1),
])
def test_only_the_layers_own_view_is_exempt(source, raw):
    """The view exemption is narrow: anything that is not plainly the layer's view counts as raw access."""
    assert _multi_item_kinds(ast.parse(source)) == Counter({'batch': raw} if raw else {})


def test_the_scan_sees_the_copies_deletes_clients_references_and_the_layers_handle(tmp_path):
    """The kinds ported from 6.14.00's audit, each counted once, and the look-alikes that are not raw access."""
    sample = tmp_path / 'sample.py'
    sample.write_text(
        "from shared.tables import get_aggregates_table as aggregates\n"
        "from shared import tables\n"
        "table.meta.client.transact_write_items(TransactItems=[])\n"
        "client = feedback.meta.client\n"
        "s3.copy(CopySource={'Bucket': 'b', 'Key': 'k'}, Bucket='b', Key='k2')\n"
        "s3.Object('b', 'k').copy_from(CopySource='b/k0')\n"
        "s3.Object('b', 'k').delete()\n"
        "s3.Bucket('b').objects.filter(Prefix='p').delete()\n"
        "s3.Bucket('b').object_versions.delete()\n"
        "s3.put_object_tagging(Bucket='b', Key='k', Tagging={})\n"
        "s3.create_multipart_upload(Bucket='b', Key='k')\n"
        "reader = aggregates\n"
        "factory = tables.cached_table\n"
        "handle = repo._unscoped_table\n"
        "same = getattr(repo, '_unscoped_table')\n"
        "copy_of = settings.copy()\n"
        "items.delete()\n"
        "row = record.meta\n",
        encoding='utf-8')
    assert _kinds(_parse(sample)) == Counter({
        'meta.client': 2, 'copy(CopySource)': 1, 'copy_from': 1, 'Object(…).put/delete': 1,
        'collection.delete()': 2, 'put_object_tagging': 1, 'create_multipart_upload': 1,
        'get_aggregates_table': 1, 'cached_table': 1, '_unscoped_table': 2,
        # The multi-item call on that client (the multi-item rule), beside the client itself.
        'transact': 1})


def test_the_layer_modules_exist():
    assert all((ROOT / module).is_file() for module in LAYER)
