"""Every entry of families.py, seeded: one row (or object) of each key family the code builds, written with that
family's own builder, then the whole delete run; each is gone, or kept when its entry says ``KEPT``. A ``TTL`` entry
lives in a table the job never reaches (voc-idempotency), so it is not seeded: its reason says why. A family added to
families.py without a seed here fails, so the seeds follow the registry (test_registry.py holds the registry to the
code)."""
from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from unittest.mock import patch

from jobs.workspace_delete.sweeps import WORKSPACE_SETTINGS_KINDS
from jobs.workspace_delete.test.conftest import (
    OTHER,
    WS,
    World,
    day,
    request_job,
    run_to_the_end,
    seed_deployment,
    seed_workspace,
)
from jobs.workspace_delete.test.families import FAMILIES
from shared import agents_on, agents_store, plans_store, radar_store, workflow_schema
from shared import feature_boards_store as feature_boards
from shared import feature_requests_store as feature_requests
from shared.adoption import rollup_partition
from shared.aggregates_check import check_partition
from shared.company_context import my_context_key, put_my_context
from shared.conversations import SCOPE_KIND, conversant_key, conversation_partition, scope_kind
from shared.document_comments import put_thread, thread_item, user_author
from shared.document_share import create_share
from shared.engineering_settings_view import engineering_audit_pk
from shared.enrichment_pending import REGISTRY_PARTITION as ENRICH_PENDING
from shared.enrichment_pending import registry_partition as pending_registry_partition
from shared.form_test_responses import TEST_RESPONSES_PK
from shared.import_runs import LIST_PK
from shared.library_keys import chunks_pk as library_chunks_pk
from shared.library_keys import item_key as library_item_key
from shared.manual_import_jobs import MANUAL_IMPORT_JOBS_PK
from shared.memory_store import append_event, company_pk, cursor_key, import_key, scope_pk, status_partition
from shared.onboarding import FEEDBACK_FORM_PK
from shared.participants_keys import list_partition, participants_index_key, person_key
from shared.participants_settings import board_audience_key
from shared.participants_settings import settings_key as participant_settings_key
from shared.participants_store import create_person
from shared.platform_costs import cost_partition
from shared.product_proposals import audit_pk
from shared.project_keys import (
    job_status_pk,
    project_pk,
    project_registry_key,
    project_type_pk,
    review_link_registry_key,
    version_partition_key,
)
from shared.prototype_pins import pin_form_ids_pk, pin_forms_pk, pins_pk
from shared.radar_keys import owned_row, radar_settings_key, scan_key
from shared.scoped_keys import scoped_pk
from shared.test.plan_fixture_plans import fixture_plan
from shared.web_review_methods import methods_partition
from shared.workspace_settings import settings_key
from shared.ws_repo import (
    SENDER_DIRECTORY,
    WATERMARK_DIRECTORY,
    WorkspaceScope,
    agent_history_pk,
    agent_registry_pk,
    agent_run_pk,
    agents_index_pk,
    category_pk,
    channel_pk,
    control_partition,
    date_pk,
    delete_work_pk,
    engineering_settings_history_pk,
    engineering_settings_pk,
    erasure_job_pk,
    export_job_pk,
    exports_prefix,
    feedback_id_pk,
    feedback_key,
    memory_company_pk,
    memory_cursor_pk,
    memory_event_pk,
    memory_import_pk,
    memory_status_pk,
    metric_pk,
    metric_type,
    plans_listing_pk,
    plugin_config_history_key,
    plugin_config_history_pk,
    plugin_config_key,
    plugin_config_pk,
    radar_brand_guard_pk,
    reprocess_job_pk,
    review_date_pk,
    s3_key,
    s3_prefix,
    scheduled_run_pk,
    scraper_run_pk,
    sender_directory_row_key,
    source_run_pk,
    urgency_pk,
    user_context_owners_pk,
    watermark_directory_key,
    watermark_key,
    workspace_tombstone_key,
)

SCOPE = WorkspaceScope(WS)


@dataclass(frozen=True)
class Probe:
    """Where a seeded row is (a table of ``World`` and its key), or an object's key (``table`` ``'objects'``)."""

    table: str
    key: Any


def _put(world: World, table: str, item: dict[str, Any], key: tuple[str, ...] = ('pk', 'sk')) -> Probe:
    getattr(world, table).put_item(Item=item)
    return Probe(table, {name: item[name] for name in key})


def _item(world: World, n: str, partition: str = 'webscraper', **index: str) -> Probe:
    """A feedback item of the workspace (in a partition the feedback sweep finds), with ``index`` attributes."""
    return _put(world, 'feedback', {**feedback_key(SCOPE, partition, f'fam-{n}'), 'feedback_id': f'fam-{n}',
                                    'source_platform': 'webscraper', **index})


def _aggregate(world: World, pk: str, sk: str = 'fam', **fields: Any) -> Probe:
    return _put(world, 'aggregates', {'pk': pk, 'sk': sk, **fields})


#: A pin form's id (prototype_pins.py ``pin_form_id``'s shape).
PIN_FORM = 'pf_' + 'f' * 16


def _pin(world: World) -> Probe:
    """A pin of a workspace pin form: the sweep finds its partition through the form's row, seeded beside it."""
    _aggregate(world, pin_forms_pk(workspace=SCOPE), f'FORM#{PIN_FORM}', form_id=PIN_FORM)
    return _aggregate(world, pins_pk(PIN_FORM, workspace=SCOPE), 'PIN#pin_fam', replies=[])


def _memory(world: World, pk: str, sk: str, **fields: Any) -> Probe:
    return _put(world, 'memory', {'pk': pk, 'sk': sk, **fields})


def _object(world: World, key: str) -> Probe:
    world.s3.put_object(Bucket='test-raw-data-bucket', Key=key, Body=b'fam')
    return Probe('objects', key)


def _watermark(world: World) -> Probe:
    """A watermark and its directory row (set_watermark writes the row first: the sweep finds it by it)."""
    _put(world, 'aggregates', watermark_directory_key(SCOPE, 'webscraper', 'fam'))
    return _put(world, 'watermarks', {'source': watermark_key(SCOPE, 'webscraper', 'fam'), 'value': '1'},
                ('source',))


def _sender_row(world: World) -> Probe:
    """An inbox sender's counter row and its listing in the senders' own directory (8.00.00, email_intake/state.py
    ``_listed``): the sweep finds the row by it, as it finds a watermark."""
    tail = 'sender#fam1#2026-11-02'
    _put(world, 'aggregates', sender_directory_row_key(SCOPE, 'email_intake', tail))
    return _put(world, 'watermarks', {'source': watermark_key(SCOPE, 'email_intake', tail), 'count': 1}, ('source',))


def _personal_memory(world: World) -> Probe:
    """A personal memory, found only through its status partition of the memory index."""
    return _memory(world, f'WS#{WS}#MEM#user#sub-fam', 'MEM#mem_fam_p', memory_id='mem_fam_p', scope='personal',
                   status='active', gsi1pk=memory_status_pk(SCOPE, 'personal', 'active'),
                   gsi1sk='2026-11-02T00:00:00#mem_fam_p')


def _my_context(world: World) -> Probe:
    put_my_context(world.aggregates, 'sub-fam', {'objectives': []}, updated_at='2026-11-02T00:00:00+00:00',
                   workspace=SCOPE)
    return Probe('aggregates', my_context_key('sub-fam', workspace=SCOPE))


def _design_reference(world: World) -> Probe:
    """The workspace's design system: its ``config`` row and one reference's ``REF#`` row in the same partition
    (the probe is the reference's: the partition sweep must take both)."""
    pk = settings_key(WS, 'design_system')['pk']
    _aggregate(world, pk, 'config', kind='design_system')
    return _aggregate(world, pk, 'REF#ref_00000000fa11', status='ready')


#: A library item of the workspace (shared/library_keys.py ``lib_`` + stamp + 8 hex).
_FAM_ITEM = 'lib_20261102000000_0000fa11'


def _library_passage(world: World) -> Probe:
    """A passage of a library item, listed by the item's row (as the extraction writes them)."""
    world.projects.put_item(Item={**library_item_key(_FAM_ITEM, workspace=SCOPE), 'item_id': _FAM_ITEM})
    return _put(world, 'projects', {'pk': library_chunks_pk(_FAM_ITEM, workspace=SCOPE), 'sk': 'C#00001', 'text': 'x'})


_FAM_STAMP = datetime(2026, 11, 2, tzinfo=UTC)


def _agent(world: World) -> Probe:
    """An agent of the workspace created through the store (its META and registry row): the probe of its ``META``
    (its history rows: test_the_agents_sweep_reaches_the_deleted_workspaces_agents_only)."""
    fields = agents_store.normalize_agent({'name': 'Fam scout'}, [])
    agent = agents_store.create_agent(world.agents, fields, created_by='sub-fam', now=_FAM_STAMP, workspace=SCOPE)
    return Probe('agents', agents_store.agent_key(agent['agent_id'], workspace=SCOPE))


def _workflow(world: World, *, row: str = 'REV') -> Probe:
    """A workflow of the workspace created through the store: its first revision, its registry row, or its
    ``CURRENT`` row, the base row that carries the listing index's ``WS#{ws}#WORKFLOWS`` (``agents_index_pk``: an
    index partition goes with its base rows)."""
    created = agents_store.create_workflow(world.agents, workflow_schema.default_template(), created_by='sub-fam',
                                           username='fam', now=_FAM_STAMP, workspace=SCOPE)
    if row == 'REGISTRY':
        return Probe('agents', {'pk': agent_registry_pk(SCOPE), 'sk': f"WORKFLOW#{created['workflow_id']}"})
    if row == 'CURRENT':
        key = agents_store.workflow_current_key(created['workflow_id'], workspace=SCOPE)
        assert world.agents.get_item(Key=key)['Item']['gsi1pk'] == agents_index_pk(SCOPE, 'WORKFLOWS')
        return Probe('agents', key)
    return Probe('agents', agents_store.workflow_revision_key(created['workflow_id'], 1, workspace=SCOPE))


def _engineering_setting(world: World) -> Probe:
    """The workspace's engineering hard cap saved through engineering/settings.py (its row, history and registry
    row in one transaction): the probe of its row."""
    from engineering.settings import SETTINGS_KEY, save_hard_cap

    save_hard_cap(world.agents, on=True, by='fam', by_sub='sub-admin', at=_FAM_STAMP, workspace=SCOPE)
    return Probe('agents', {'pk': engineering_settings_pk(SCOPE, 'engineering'), 'sk': SETTINGS_KEY['sk']})


def _run_journal(world: World) -> Probe:
    """A run's journal event, its partition listed in the registry (the row a run started in a workspace writes)."""
    run_id = 'ar_019a2b3c4d5e0123'
    _put(world, 'agents', {'pk': agent_registry_pk(SCOPE), 'sk': f'RUN#{run_id}'})
    return _put(world, 'agents', {'pk': agent_run_pk(SCOPE, run_id), 'sk': 'EVT#00000001', 'kind': 'message'})


def _plan(world: World, *, row: str = 'STEP') -> Probe:
    """(8.00.00, review cdk-08 #2) A plan approved in the workspace through the store (its META on the workspace's
    listing, its steps, its registry row): the probe of a step, or of its META, the base row that carries the listing
    index's ``WS#{ws}#PLANS#{sub}`` (``plans_listing_pk``)."""
    meta = plans_store.create_plan(world.agents, fixture_plan(), approver=plans_store.Approver('sub-fam', 'fam'),
                                   conversation_id=None, now=_FAM_STAMP, approval_workspace=SCOPE.ws)
    plan = plans_store.at_of(meta)
    if row == 'META':
        assert meta['gsi1pk'] == plans_listing_pk(SCOPE, 'PLANS', 'sub-fam')
        return Probe('agents', plans_store.plan_key(plan))
    return Probe('agents', plans_store.step_key(plan, fixture_plan()['steps'][0]['id']))


#: A project of the workspace the family seeds sit in: registered (its registry row and claim), as a create writes.
_FAM_PROJECT = 'proj_fam'


def _registered(world: World, project_id: str = _FAM_PROJECT) -> Probe:
    world.projects.put_item(Item={'pk': f'PROJECT_ID#{project_id}', 'sk': 'CLAIM', 'workspace_id': WS,
                                  'claimed_at': '2026-11-02T00:00:00+00:00'})
    return _put(world, 'projects', {**project_registry_key(project_id, workspace=SCOPE),
                                    'created_at': '2026-11-02T00:00:00+00:00'})


def _project_row(world: World, table: str, pk: str, sk: str, **fields: Any) -> Probe:
    """A row of the registered family project (registered first, so the projects sweep finds it)."""
    _registered(world)
    return _put(world, table, {'pk': pk, 'sk': sk, **fields})


#: The family project's series (shared/document_series.py's shape).
_FAM_SERIES = 'ser_' + 'f' * 24


def _comment(world: World) -> Probe:
    """A thread of the family project's series (shared/document_comments.py: its series listed first)."""
    _registered(world)
    item = thread_item(project_id=_FAM_PROJECT, series_id=_FAM_SERIES, document={'document_id': 'doc_fam', 'version': 1},
                       author=user_author('sub-fam', 'Fam'), text='Fam', anchor=None, workspace=SCOPE)
    put_thread(world.projects, item, workspace=SCOPE)
    return Probe('projects', {'pk': item['pk'], 'sk': item['sk']})


def _review_link(world: World, which: str) -> Probe:
    """A review link of the family project, as shared/document_share.py makes it in the workspace: its routing row,
    its own row, its series' pointer and listing, and its registry row, in one transaction."""
    _registered(world)
    # The layer writes a routing row in voc-projects only (the table PROJECTS_TABLE names).
    with patch.dict('os.environ', {'PROJECTS_TABLE': world.projects.name}):
        share, _created = create_share(
            world.projects, project_id=_FAM_PROJECT, document_id='doc_fam',
            series={'series_id': 'ser_' + 'e' * 24, 'document_type': 'prd', 'base_title': 'Fam'},
            creator={'sub': 'sub-fam', 'name': 'Fam'},
            values={'audience': {'mode': 'anyone', 'domains': [], 'emails': []}, 'expires_in_days': 30},
            workspace=SCOPE)
    if which == 'registry':
        return Probe('projects', review_link_registry_key(str(share['share_id']), workspace=SCOPE))
    return Probe('projects', {'pk': share['pk'], 'sk': share['sk']})


def _event(world: World) -> Probe:
    """An event of a company memory the seed holds, as the store appends it."""
    append_event(world.memory, 'mem_c1', 'reinforced', workspace=SCOPE)
    rows = world.memory.query(KeyConditionExpression='pk = :p',
                              ExpressionAttributeValues={':p': memory_event_pk(SCOPE, 'mem_c1')})['Items']
    newest = max(rows, key=lambda row: str(row['sk']))
    return Probe('memory', {'pk': newest['pk'], 'sk': newest['sk']})


def _participant(world: World) -> Probe:
    """A person of the workspace, as the store writes it (its partition and guard listed in the index first)."""
    person = create_person(world.participants, email='fam@example.com', email_lc='fam@example.com', fields={},
                           origin='manual', created_by='sub-fam', workspace=SCOPE)
    return Probe('participants', person_key(str(person['person_id']), workspace=SCOPE))


def _conversation(world: World) -> Probe:
    """A conversation of a listed owner (and its Stop marker), in ``WS#{ws}#USER#{sub}``."""
    _put(world, 'conversations', {**conversant_key(SCOPE, 'sub-fam2'), 'first_at': 'x'})
    _put(world, 'conversations', {'pk': conversation_partition('sub-fam2', SCOPE), 'sk': 'RUNCANCEL#fam'})
    return _put(world, 'conversations', {'pk': conversation_partition('sub-fam2', SCOPE), 'sk': 'CONV#fam',
                                         'kind': 'assistant'})


def _scoped_conversation(world: World) -> Probe:
    """(8.00.00, decision #4) An assistant conversation of a listed owner with its scope's kind, the partition of the
    per-scope index (``WS#{ws}#assistant``): it goes with the conversation."""
    _put(world, 'conversations', {**conversant_key(SCOPE, 'sub-fam3'), 'first_at': 'x'})
    return _put(world, 'conversations', {'pk': conversation_partition('sub-fam3', SCOPE), 'sk': 'CONV#fam3',
                                         'kind': 'assistant', SCOPE_KIND: scope_kind(SCOPE)})


#: Each family's seed, by its families.py name (None: not seeded, its entry says why).
SEEDS: dict[str, Callable[[World], Probe] | None] = {
    # The board: a row, a ballot and the scoring setup of WS#{ws}#PRIORITIZATION (3h-S3c).
    '_board_pk': lambda w: _aggregate(w, f'WS#{WS}#PRIORITIZATION', 'ROW#row_fam', project_id='proj_fam'),
    'read_config': lambda w: _aggregate(w, f'WS#{WS}#PRIORITIZATION', 'BALLOT#row_fam#sub-fam', impact=4),
    'write_config': lambda w: _aggregate(w, f'WS#{WS}#PRIORITIZATION', 'CONFIG', config_version=1),
    # voc-retention's walk of the board (7.170.00): a signed-in reviewer's ballot, as the erasure reads it.
    '_board_page': lambda w: _aggregate(w, f'WS#{WS}#PRIORITIZATION', 'BALLOT#row_fam#user:sub-fam', impact=3),
    'PRIORITIZATION': lambda w: _aggregate(w, f'WS#{WS}#PRIORITIZATION', 'ROW#row_fam2', project_id='proj_fam'),
    # (8.00.00, G164) The ballots' own partition: a signed-in reviewer's ballot written since, and the move's marker.
    'ballots_pk': lambda w: _aggregate(w, f'WS#{WS}#PRIORITIZATION_BALLOTS', 'BALLOT#row_fam#user:sub-fam2', impact=5),
    # (G164's done marker, ``MOVED`` in that partition, is the same family: shared/prioritization_ballots.py
    # ``moved_key`` builds its key with ``ballots_pk``.)
    # Its room votes (7.301.00): a session, a row's open-vote pointer, and an anonymous ballot beside the row.
    'session_key': lambda w: _aggregate(w, f'WS#{WS}#VOTING_SESSION', 'SESSION#vs_fam', status='open'),
    'open_row_session_key': lambda w: _aggregate(w, f'WS#{WS}#VOTING_SESSION_ROW', 'ROW#row_fam', session_id='vs_fam'),
    'project_row_ids': lambda w: _aggregate(w, f'WS#{WS}#PRIORITIZATION', 'BALLOT#row_fam#anon:fam', impact=2),
    'feedback_key': lambda w: _item(w, 'key'),
    'SOURCE': lambda w: _put(w, 'feedback', {'pk': SCOPE.key('SOURCE', 'webscraper'), 'sk': 'FEEDBACK#fam-source',
                                             'feedback_id': 'fam-source', 'source_platform': 'webscraper'}),
    # A brand partition no plugin names: found by its day on the date index alone.
    'date_pk': lambda w: _item(w, 'date', 'fam-brand', gsi1pk=date_pk(SCOPE, day(0)), gsi1sk=f'{day(0)}#fam-date',
                               date=day(0)),
    'category_pk': lambda w: _item(w, 'category', gsi2pk=category_pk(SCOPE, 'delivery')),
    'urgency_pk': lambda w: _item(w, 'urgency', gsi3pk=urgency_pk(SCOPE, 'high')),
    'feedback_id_pk': lambda w: _item(w, 'id', gsi4pk=feedback_id_pk(SCOPE, 'fam-id')),
    'channel_pk': lambda w: _item(w, 'channel', gsi5pk=channel_pk(SCOPE, 'email')),
    # (8.00.00) a review on the review-date index, and the backfill's mark of the workspace.
    'review_date_pk': lambda w: _item(w, 'review-day', gsi6pk=review_date_pk(SCOPE, day(3)),
                                      gsi6sk=f'{day(3)}T08:00:00Z#fam-review-day'),
    'mark_key': lambda w: _aggregate(w, SCOPE.key('REVIEW_INDEX'), 'MARK', at='2026-12-01T00:00:00+00:00'),
    'metric_pk': lambda w: _aggregate(w, metric_pk(SCOPE, 'daily_total'), day(1), count=1),
    # A tag counter no stored item names: found through the metric-type index.
    'metric_type': lambda w: _aggregate(w, metric_pk(SCOPE, 'daily_tag', 'fam-tag'), day(1), count=1,
                                        metric_type=metric_type(SCOPE, 'tag')),
    # (7.616.00, P3-3) A free-text subcategory counter no item, setting or metric type names: the counters index's.
    'COUNTERS': lambda w: _aggregate(w, metric_pk(SCOPE, 'daily_subcategory', 'delivery', 'free_text'), day(1),
                                     count=0, ws_counter=SCOPE.key('COUNTERS')),
    'source_run_pk': lambda w: _aggregate(w, source_run_pk(SCOPE, 'webscraper')),
    'scheduled_run_pk': lambda w: _aggregate(w, scheduled_run_pk(SCOPE, 'webscraper')),
    'scraper_run_pk': lambda w: _aggregate(w, scraper_run_pk(SCOPE, 's1')),
    'FAILURES': lambda w: _aggregate(w, SCOPE.key('FAILURES', 'webscraper')),
    'CIRCUIT': lambda w: _aggregate(w, SCOPE.key('CIRCUIT', 'webscraper')),
    'LOGS': lambda w: _aggregate(w, SCOPE.key('LOGS', 'validation', 'webscraper')),
    'erasure_job_pk': lambda w: _aggregate(w, erasure_job_pk(SCOPE), 'er_fam', status='completed'),
    'reprocess_job_pk': lambda w: _aggregate(w, reprocess_job_pk(SCOPE), 'rp_fam', status='completed'),
    'WEB_REVIEWS': lambda w: _aggregate(w, methods_partition(SCOPE), 'g2.com', best_method='browser'),
    # A review stored pending on a Bedrock outage, its registry row (8.00.00, G177, shared/enrichment_pending.py).
    ENRICH_PENDING: lambda w: _aggregate(w, pending_registry_partition(SCOPE), 'FEEDBACK#fp1', feedback_id='fp1',
                                         item_pk=SCOPE.key('SOURCE', 'web'), item_sk='FEEDBACK#fp1',
                                         cause='ThrottlingException'),
    **{f'SETTINGS#{kind}': (lambda w, kind=kind: _aggregate(w, settings_key(WS, kind)['pk'], 'config', kind=kind))
       for kind in WORKSPACE_SETTINGS_KINDS},
    # The design system's partition also holds its references' rows (shared/company_context.py ``reference_key``).
    'SETTINGS#design_system': _design_reference,
    'COST': lambda w: _aggregate(w, cost_partition(SCOPE), '2026-11-01', schema=1, totals={'calls': 1}),
    # The daily aggregates reconciliation's result row of a day (8.00.00, G134, shared/aggregates_check.py).
    'AGGREGATES_CHECK': lambda w: _aggregate(w, check_partition(SCOPE), '2026-11-01', schema=1, status='match'),
    # A member's category access (7.456.00).
    'access_key': lambda w: _aggregate(w, f'WS#{WS}#CATEGORY_ACCESS', 'USER#sub-fam', categories=['delivery']),
    'ADOPTION': lambda w: _aggregate(w, rollup_partition(SCOPE), '2026-11-21', schema=1,
                                     months={'2026-11': {'projects_started': 1}}),
    # A member's morning brief of a day (8.00.00, shared/briefing_store.py), in the workspace's brief partition.
    'BRIEF': lambda w: _aggregate(w, f'WS#{WS}#BRIEF', 'USER#sub-fam#2026-11-21', day='2026-11-21', status='ready'),
    # That brief's citation index row of a review (8.00.00 W7b, shared/briefing_citations.py).
    'BRIEFCITE': lambda w: _aggregate(w, f'WS#{WS}#BRIEFCITE', 'fb_fam#USER#sub-fam#2026-11-21', feedback_id='fb_fam'),
    # A member's conversation's and a memory's citation index rows of a review (8.00.00 W7b item 6,
    # shared/review_citations.py), and an erasure's mark there.
    'CONVCITE': lambda w: _aggregate(w, f'WS#{WS}#CONVCITE', f'fb_fam#WS#{WS}#USER#sub-fam#CONV#c1',
                                     feedback_id='fb_fam'),
    'MEMCITE': lambda w: _aggregate(w, f'WS#{WS}#MEMCITE', 'fb_fam#ERASED', feedback_id='fb_fam'),
    # A member's agent decision email opt-in (8.00.00 G258, shared/agent_decision_mail.py), in its one partition.
    'AGENTMAIL': lambda w: _aggregate(w, f'WS#{WS}#AGENTMAIL', 'USER#sub-fam', sub='sub-fam', enabled=True),
    # A member's own objectives, saved as the settings API saves them (its owner row first), and a former
    # member's owner row whose objectives row is already gone.
    'my_context_key': _my_context,
    'user_context_owners_pk': lambda w: _aggregate(w, user_context_owners_pk(SCOPE), 'sub-former'),
    'SETTINGS#radar': lambda w: _put(w, 'radar', {**radar_settings_key('brands', workspace=SCOPE), 'brands': []}),
    # shared/memory_store.py's own spellings of the memory partitions.
    'company_pk': lambda w: _memory(w, company_pk(workspace=SCOPE), 'MEM#mem_fam_c2', memory_id='mem_fam_c2',
                                    scope='company', status='active'),
    'scope_pk': lambda w: _memory(w, scope_pk('company', None, workspace=SCOPE), 'MEM#mem_fam_c3', memory_id='mem_fam_c3',
                                  scope='company', status='active'),
    'status_partition': lambda w: _memory(w, f'WS#{WS}#MEM#user#sub-fam2', 'MEM#mem_fam_p2', memory_id='mem_fam_p2',
                                          scope='personal', status='active',
                                          gsi1pk=status_partition('personal', 'active', workspace=SCOPE),
                                          gsi1sk='2026-11-02T00:00:00#mem_fam_p2'),
    'append_event': _event,
    'cursor_key': lambda w: _put(w, 'memory', cursor_key('fam2', workspace=SCOPE)),
    'import_key': lambda w: _put(w, 'memory', import_key('imp_fam2', workspace=SCOPE)),
    'export_job_pk': lambda w: _aggregate(w, export_job_pk(SCOPE), 'ex_01JC3Q8ZK6V7W9X2Y4A5B6C7DA',
                                          export_id='ex_01JC3Q8ZK6V7W9X2Y4A5B6C7DA', status='failed'),
    'memory_company_pk': lambda w: _memory(w, memory_company_pk(SCOPE), 'MEM#mem_fam_c', memory_id='mem_fam_c',
                                           scope='company', status='active'),
    'memory_status_pk': _personal_memory,
    'memory_cursor_pk': lambda w: _memory(w, memory_cursor_pk(SCOPE), 'SESSION#fam'),
    'memory_import_pk': lambda w: _memory(w, memory_import_pk(SCOPE), 'imp_fam'),
    'memory_event_pk': lambda w: _memory(w, memory_event_pk(SCOPE, 'mem_c1'), '2026-11-09#fam'),
    'plugin_config_pk': lambda w: _aggregate(w, plugin_config_pk(SCOPE), 'app_reviews_ios', configs='[]'),
    'plugin_config_key': lambda w: _put(w, 'aggregates', {**plugin_config_key(SCOPE, 'feedback_form'), 'configs': '[]'}),
    'plugin_config_history_pk': lambda w: _aggregate(w, plugin_config_history_pk(SCOPE), 'webscraper#fam'),
    'radar_brand_guard_pk': lambda w: _aggregate(w, radar_brand_guard_pk(SCOPE), 'GUARD', brands=['rival-co']),
    'plugin_config_history_key': lambda w: _put(w, 'aggregates', {
        **plugin_config_history_key(SCOPE, 'webscraper', '2026-09-01T00:00:00', 'b2'), 'configs': '[]'}),
    FEEDBACK_FORM_PK: lambda w: _aggregate(w, SCOPE.key(FEEDBACK_FORM_PK), 'FORM#ff_fam', form_id='ff_fam'),
    TEST_RESPONSES_PK: lambda w: _aggregate(w, SCOPE.key(TEST_RESPONSES_PK), 'ff_fam#t#r1', form_id='ff_fam'),
    # A pin form (in the forms partition) and a pin of it, in the pin form's own partition (7.98.00, 3g-pin).
    'pin_forms_pk': lambda w: _aggregate(w, pin_forms_pk(workspace=SCOPE), f'FORM#{PIN_FORM}', form_id=PIN_FORM),
    'pins_pk': _pin,
    # (8.00.00, G77) the pin form's registry row.
    'pin_form_ids_pk': lambda w: _aggregate(w, pin_form_ids_pk(workspace=SCOPE), PIN_FORM, first_at='2026-11-01'),
    LIST_PK: lambda w: _aggregate(w, SCOPE.key(LIST_PK), '2026-11-02T00:00:00+00:00#runfam', run_id='runfam'),
    MANUAL_IMPORT_JOBS_PK: lambda w: _aggregate(w, SCOPE.key(MANUAL_IMPORT_JOBS_PK), 'JOB#job-fam', status='completed',
                                                 raw_text='Great product'),
    'watermark_key': _watermark,
    'watermark_directory_key': lambda w: _put(w, 'aggregates', watermark_directory_key(SCOPE, 'app_reviews_ios', 'fam')),
    WATERMARK_DIRECTORY: lambda w: _aggregate(w, SCOPE.key(WATERMARK_DIRECTORY), 'feedback_form#fam'),
    # (8.00.00) A sender's counter row and its listing in the senders' own directory: the sweep finds it there.
    'sender_directory_row_key': _sender_row,
    SENDER_DIRECTORY: lambda w: _aggregate(w, SCOPE.key(SENDER_DIRECTORY), 'email_intake#sender#fam2#2026-11-02'),
    # An inventory row of a kind the sweeps read (a source with nothing under it).
    'delete_work_pk': lambda w: _aggregate(w, delete_work_pk(SCOPE), 'source#fam-source'),
    's3_key': lambda w: _object(w, s3_key(SCOPE, 'raw', 'fam', 'item.json')),
    's3_prefix': lambda w: _object(w, f'{s3_prefix(SCOPE)}fam-folder/note.txt'),
    'exports_prefix': lambda w: _object(w, f'{exports_prefix(SCOPE)}ex_fam/workspace-export.zip'),
    'control_partition': lambda w: _put(w, 'workspaces', {'pk': control_partition(SCOPE, 'meta'),
                                                          'sk': 'INVITE#fam', 'ttl': 1}),
    'workspace_tombstone_key': lambda w: _put(w, 'aggregates', {
        **workspace_tombstone_key(SCOPE, 'webscraper', 'fam-stone'), 'mode': 'erase', 'run_id': 'r-fam'}),
    'message_idempotency_key': None,
    # A workspace's projects: the registry row, a row of the project's partition, its META on the by-type index, a
    # saved revision in its version partition, and a job on the by-status index in voc-jobs.
    'PROJECT_IDS': lambda w: _registered(w, 'proj_fam_r'),
    'project_pk': lambda w: _project_row(w, 'projects', project_pk(_FAM_PROJECT, workspace=SCOPE), 'DOC#fam'),
    'project_type_pk': lambda w: _project_row(w, 'projects', project_pk(_FAM_PROJECT, workspace=SCOPE), 'META',
                                              gsi1pk=project_type_pk(workspace=SCOPE), gsi1sk='2026-11-02'),
    'version_partition_key': lambda w: _project_row(
        w, 'projects', version_partition_key(_FAM_PROJECT, workspace=SCOPE), 'REVISION#doc_fam#000001'),
    'job_status_pk': lambda w: _project_row(w, 'jobs', project_pk(_FAM_PROJECT, workspace=SCOPE), 'JOB#fam',
                                            gsi1pk=job_status_pk('completed', workspace=SCOPE), gsi1sk='2026-11-02'),
    # A comment thread of the family project, as the store writes it (its series listed in the project first).
    'comments_pk': _comment,
    # A review link of the workspace, as the share store writes it (its route, its row and its registry row).
    'DOCSHARE_IDS': lambda w: _review_link(w, 'registry'),
    'review_link_key': lambda w: _review_link(w, 'link'),
    'reviewer_rate_pk': None,
    # A product proposal accept's audit row in the workspace (7.106.00): kept.
    'audit_pk': lambda w: _put(w, 'projects', {'pk': audit_pk(workspace=SCOPE), 'sk': '2026-11-28T09:00:00#fam',
                                               'kind': 'product_proposal_accepted', 'project_id': _FAM_PROJECT}),
    # A change of the workspace's default PII policy (7.122.00, api/settings_handler.py _audit_row): kept.
    '_audit_row': lambda w: _put(w, 'aggregates', {'pk': SCOPE.key('AUDIT', 'source_default'),
                                                   'sk': '2026-11-28T09:00:00#fam', 'kind': 'source_default_pii',
                                                   'from': None, 'to': 'allow'}),
    # The Product tab's counters (7.106.00): a count each, expiring two days after their day (TTL).
    'link_reads_key': None, 'extract_counter_keys': None,
    # The optional daily token cap's counts (8.00.00, G34): a count each, expiring three days after their day (TTL).
    'token_day_pk': None,
    # A workspace's person (its META, guard and index rows), and an index row naming a list with no rows left.
    'participants_partition': _participant,
    'PARTICIPANTS': lambda w: _put(w, 'participants', participants_index_key(
        list_partition('lst_0123456789abcdef', workspace=SCOPE), workspace=SCOPE)),
    # A workspace's engagement settings (7.448.00, working): its row, beside its boards' audience in one partition.
    'SETTINGS': lambda w: (_put(w, 'participants', {**board_audience_key(workspace=SCOPE), 'anyone': True}),
                           _put(w, 'participants', {**participant_settings_key(workspace=SCOPE),
                                                     'company_domains': ['example.com']}))[1],
    # A library item's row and one of its passages (7.62.00): the passages through the item, the item last.
    'library_pk': lambda w: _put(w, 'projects', {**library_item_key(_FAM_ITEM, workspace=SCOPE), 'item_id': _FAM_ITEM}),
    'chunks_pk': _library_passage,
    # The workspace's agents and workflows (7.80.00), as shared/agents_store.py writes them (each listed in the
    # registry in its first row's transaction); a run's journal through a registry row of its own (RUN#{run}).
    'agent_pk': _agent,
    'agents_index_pk': lambda w: _workflow(w, row='CURRENT'),
    'workflow_pk': _workflow,
    'agent_registry_pk': lambda w: _workflow(w, row='REGISTRY'),
    'agent_run_pk': _run_journal,
    'plan_pk': _plan,
    'plans_listing_pk': lambda w: _plan(w, row='META'),
    # An engineering setting of the workspace (3g3-c), saved through its store: the row, its history and registry row.
    'engineering_settings_pk': _engineering_setting,
    # (8.00.00, decision #14) An engineering write's audit row in the workspace, as the Agents API puts it: kept.
    'engineering_audit_pk': lambda w: _put(w, 'agents', {'pk': engineering_audit_pk(SCOPE),
                                                         'sk': '2026-11-28T09:00:00#fam#done', 'kind': 'skill.promote',
                                                         'status': 'done', 'actor': 'sub-fam'}),
    # (stream A3) A setting's history row in the workspace, as a save puts it since 8.00.00: kept.
    'engineering_settings_history_pk': lambda w: _put(w, 'agents', {
        'pk': engineering_settings_history_pk(SCOPE, 'engineering'), 'sk': 'LOG#2026-11-28T09:00:00#fam',
        'hard_cap': True, 'by': 'fam', 'at': '2026-11-28T09:00:00'}),
    # (stream A4) An agent's pause history row in the workspace, as a pause puts it since 8.00.00: kept.
    'agent_history_pk': lambda w: _put(w, 'agents', {
        'pk': agent_history_pk(SCOPE, 'ag_0123456789ab'), 'sk': 'LOG#2026-11-28T09:00:00.000000#fam',
        'event': 'paused', 'by': 'sub-fam', 'at': '2026-11-28T09:00:00', 'via': 'route'}),
    # A member's assist outside a project (7.29.00): its row expires a day after it starts (TTL).
    'owner_pk': None,
    # A conversation owner's row, and a conversation and its Stop marker in that owner's partition, as the writers
    # keep them (shared/conversations.py: the owner listed first).
    'conversants_pk': lambda w: _put(w, 'conversations', {**conversant_key(SCOPE, 'sub-fam'), 'first_at': 'x'}),
    'USER': _conversation,
    'assistant': _scoped_conversation,
    # voc-radar's rows in a workspace, each per-brand partition named in the owner list first, as the writers do.
    'scoped_key': lambda w: _radar(w, 'RADAR#fam#daily_total', '2026-11-20'),
    'daily_rows': lambda w: _radar(w, 'RADAR#fam#daily_sentiment#negative', '2026-11-20'),
    'item_partitions': lambda w: _radar(w, 'RADAR#fam#ITEMS#2026-11', '2026-11-20#fam-r1'),
    'release_pk': lambda w: _radar(w, 'RELEASE#fam', '2026-11-20#r1'),
    'brand_state_key': lambda w: _radar(w, 'RADARSCAN#fam', 'STATE'),
    'RADAR_OWNED': lambda w: _put(w, 'radar', owned_row(SCOPE, SCOPE.key('RELEASE#fam-gone'))),
    'scan_key': lambda w: _put(w, 'radar', {**scan_key('LAST', workspace=SCOPE), 'status': 'completed'}),
    # A workspace review the processor's own writer stored (shared/radar_store.py, R1): its month, marker, counters.
    'radar_item': lambda w: _stored_review(w, 'item'),
    '_scoped_marker': lambda w: _stored_review(w, 'marker'),
    '_transaction': lambda w: _stored_review(w, 'counter'),
    'content_key': lambda w: _stored_review(w, 'content'),
    'delete_radar_item': lambda w: _stored_review(w, 'marker'),
    # voc-feature-requests' rows in a workspace, each written by its own store's function (as a route will, B2).
    'board_key': lambda w: _feature_board(w, 'fam-board'),
    'boards_partition': lambda w: _feature_board(w, 'fam-listed'),
    'slug_key': lambda w: _feature_slug(w, 'fam-guarded'),
    'seeded_marker_key': lambda w: _put(w, 'feature_requests', feature_boards.seeded_marker_key(workspace=SCOPE)),
    'request_pk': lambda w: _feature_request(w, 'fam-request', support=False),
    'requests_partition': lambda w: _feature_request(w, 'fam-supported', support=True),
    'rate_key': None,
}


def _new_feature_board(world: World, slug: str) -> dict[str, Any]:
    """A board of the workspace (shared/feature_boards_store.py ``create_board``; it writes the workspace's own
    sign-up row too, 7.511.00, in a partition the workspace's delete sweeps)."""
    values = feature_boards.validate_create({'name': slug, 'template': 'beta', 'slug': slug})
    return feature_boards.create_board(world.feature_requests, world.participants, values, 'sub-fam', workspace=SCOPE)


def _feature_board(world: World, slug: str) -> Probe:
    board = _new_feature_board(world, slug)
    return Probe('feature_requests', feature_boards.board_key(str(board['board_id']), workspace=SCOPE))


def _feature_slug(world: World, slug: str) -> Probe:
    _new_feature_board(world, slug)
    return Probe('feature_requests', feature_boards.slug_key(slug, workspace=SCOPE))


def _feature_request(world: World, slug: str, *, support: bool) -> Probe:
    """A request on a workspace board (``create_request``: its META and the reporter's +1), and where its META (or
    the +1) is."""
    board = _new_feature_board(world, slug)
    meta, sup = feature_requests.create_request(
        world.feature_requests, board, {'title': 'Fam', 'description': '', 'status': 'new'}, {},
        ('fam@example.com', 'Fam'), workspace=SCOPE)
    row = sup if support else meta
    return Probe('feature_requests', {'pk': row['pk'], 'sk': row['sk']})


def _stored_review(world: World, part: str) -> Probe:
    """One workspace review stored by ``radar_store.store_item`` (its owner-list rows with it; storing it again is a
    no-op), and where its ``part`` is."""
    review = {'feedback_id': 'fam-radar-1', 'date': '2026-11-20', 'source_created_at': '2026-11-20',
              'category': 'delivery', 'sentiment_label': 'negative', 'original_text': 'The parcel came late.'}
    stored = radar_store.radar_item(review, 'fam', workspace=SCOPE)
    radar_store.store_item(world.radar, 'fam', stored, workspace=SCOPE)
    content = radar_store.content_key('fam', stored, workspace=SCOPE)
    assert content is not None
    keys = {'item': {'pk': stored['pk'], 'sk': stored['sk']},
            'marker': {'pk': scoped_pk(SCOPE, 'RADARID#fam'), 'sk': 'fam-radar-1'},
            'counter': {'pk': scoped_pk(SCOPE, radar_store.counter_pk('fam', 'daily_category#delivery')),
                        'sk': '2026-11-20'},
            'content': content}
    return Probe('radar', keys[part])


def _radar(world: World, partition: str, sort_key: str) -> Probe:
    """A row of a workspace's per-brand Radar partition (``partition`` the deployment's spelling), named in the
    workspace's owner list first (shared/radar_keys.py ``owned_row``)."""
    pk = scoped_pk(SCOPE, partition)
    world.radar.put_item(Item=owned_row(SCOPE, pk))
    return _put(world, 'radar', {'pk': pk, 'sk': sort_key})


def test_the_agents_sweep_reaches_the_deleted_workspaces_agents_only(world):
    """7.80.00: the workspace's agents, their pause history (written before 8.00.00: since stream A4 it is an audit
    partition of the agent's, kept), workflows and registry go; another workspace's and the
    deployment's stay; a registry row of an unknown kind or naming a malformed id names no partition (and goes with
    the registry). W6 (7.617.00): the heartbeat's registry row of the workspace (``AGENTS_ON`` / ``WS#{ws}``, put by
    its agents' turning on) goes too, another workspace's stays."""
    seed_workspace(world, WS, status='deleting')
    seed_workspace(world, OTHER, status='active')
    seed_deployment(world)
    event = request_job(world)
    kept = []
    for scope in (SCOPE, WorkspaceScope(OTHER), None):
        fields = agents_store.normalize_agent({'name': 'Scout', 'enabled': True}, [])
        agent = agents_store.create_agent(world.agents, fields, created_by='s', now=_FAM_STAMP, workspace=scope)
        # (its history row, LOG#: a pause and a resume)
        for paused in (True, False):
            agents_store.set_paused(world.agents, agent['agent_id'], paused, by='s', username='s', now=_FAM_STAMP,
                                    workspace=scope)
        agents_store.create_workflow(world.agents, workflow_schema.default_template(), created_by='s', username='s',
                                     now=_FAM_STAMP, workspace=scope)
        if scope is not SCOPE:
            kept.append(agents_store.agent_key(agent['agent_id'], workspace=scope))
    world.agents.put_item(Item={'pk': agent_registry_pk(SCOPE), 'sk': 'PLAN#pl_0123456789ab'})
    world.agents.put_item(Item={'pk': agent_registry_pk(SCOPE), 'sk': 'AGENT#ag_x'})
    # (8.00.00) the seed markers, the engineering one as the move into default copies it: no partition, gone with
    # the registry
    for marker in ('SEED#autonomous-product', 'SEED#bug-fixer'):
        world.agents.put_item(Item={'pk': agent_registry_pk(SCOPE), 'sk': marker, 'state': 'done'})
    ours = agents_on.registry_key(WS)
    assert 'Item' in world.agents.get_item(Key=ours)
    assert 'Item' in world.agents.get_item(Key=agents_on.registry_key(OTHER))
    before_other = sorted(json.dumps(row, sort_keys=True, default=str) for row in world.agents.scan()['Items']
                          if not str(row['pk']).startswith(f'WS#{WS}#') and {'pk': row['pk'], 'sk': row['sk']} != ours)

    assert run_to_the_end(world, event)[-1]['status'] == 'completed'

    rows = world.agents.scan()['Items']
    # (stream A4) but the pause history since 8.00.00, an audit partition of the agent's, kept as every audit row
    history = f'WS#{WS}#AUDIT#agent#'
    assert [row for row in rows if str(row['pk']).startswith(f'WS#{WS}#') and not row['pk'].startswith(history)] == []
    assert sorted(row['event'] for row in rows if str(row['pk']).startswith(history)) == ['paused', 'resumed']
    assert sorted(json.dumps(row, sort_keys=True, default=str) for row in rows
                  if not str(row['pk']).startswith(history)) == before_other
    assert all('Item' in world.agents.get_item(Key=key) for key in kept)
    assert 'Item' not in world.agents.get_item(Key=ours)
    # (W6a) the release was the agents_on entry's own, counted once
    assert world.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': WS})['Item']['counts']['agents_on_released'] == 1


def _present(world: World, probe: Probe) -> bool:
    if probe.table == 'objects':
        listed = world.s3.list_object_versions(Bucket='test-raw-data-bucket', Prefix=probe.key)
        return bool(listed.get('Versions') or listed.get('DeleteMarkers'))
    return 'Item' in getattr(world, probe.table).get_item(Key=probe.key)


def test_every_family_has_a_seed():
    assert sorted(SEEDS) == sorted(FAMILIES)


def test_each_familys_row_is_gone_or_kept_as_its_entry_says(world):
    seed_workspace(world, WS, status='deleting')
    seed_workspace(world, OTHER, status='active')
    seed_deployment(world)
    event = request_job(world)
    probes = {name: seed(world) for name, seed in SEEDS.items() if seed is not None}
    assert all(_present(world, probe) for probe in probes.values())

    assert run_to_the_end(world, event)[-1]['status'] == 'completed'

    outcome = {name: ('kept' if _present(world, probe) else 'gone') for name, probe in probes.items()}
    expected = {name: ('kept' if FAMILIES[name].startswith('KEPT: ') else 'gone') for name in probes}
    assert outcome == expected
    # Not seeded: exactly the entries no sweep deletes yet or that expire (TTL, RESERVED, GAP).
    not_seeded = {name for name, seed in SEEDS.items() if seed is None}
    assert not_seeded == {name for name, entry in FAMILIES.items() if entry.startswith(('TTL: ', 'RESERVED: ', 'GAP: '))}
