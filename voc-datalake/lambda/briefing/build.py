"""One user's brief, end to end (docs/briefing.md → "How a brief is built").

1. Re-check the reader in Cognito; resolve their category + source scope.
2. Org layer of their scope group (``BRIEFORG#{scope_hash}`` / UTC day): reused when
   fresh, else rebuilt — card providers (code) + ONE model call for the words, with
   SHARED grounding. The code-only alert cards are not sent to that call.
3. Personal layer: the "Things to do" cards (code), then ONE model call that re-words
   and orders everything for the reader in their language (PRIVATE grounding: their
   objectives, personal memories, project names and instructions).
4. Every card naming a category outside the scope is dropped (defence in depth).
5. Store ``BRIEF#{sub}`` / local day (card states kept); a scheduled build is mailed
   when the reader turned email on.
"""
from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from briefing import mailer
from briefing.identity import lookup_reader
from briefing.launches import scope_launches
from briefing.providers import PROVIDERS, run_providers, within_scope
from briefing.signals import read_signals
from briefing.todos import TODO_PROVIDERS, PersonalTables, Reader
from briefing.writer import PersonalInput, Words, write_org, write_personal
from shared import briefing_citations as citations
from shared import briefing_prefs as prefs
from shared import briefing_store as store
from shared import deployment_freeze, job_notices
from shared.brief_cards import CODE_TITLE_FIELD, SEVERITIES, BriefCard, BriefContext, CardAction, Severity
from shared.brief_index_writes import index_existing, indexed_write
from shared.brief_redaction import MARK_FIELD
from shared.briefing_mail import message_scopes
from shared.briefing_requests import REASON_SCHEDULED
from shared.category_access import CategoryScope
from shared.category_gate import scope_for_caller
from shared.grounding import POLICY_PRIVATE, POLICY_SHARED, build_grounding
from shared.indexes import PROJECTS_BY_TYPE_INDEX
from shared.ingest_tables import scoped_calls
from shared.logging import logger
from shared.memory_policy import parse_datetime
from shared.project_access import Caller
from shared.project_keys import project_type_pk
from shared.project_walk import StuckQuery
from shared.release_watch import CARD_RECENT_DAYS
from shared.scoped_query import query_partition
from shared.workspace import WORKSPACE_ADMIN, is_active, stored_role
from shared.ws_repo import WorkspaceScope

#: An org layer with new reviews since it was built is rebuilt after this long.
ORG_MAX_AGE: Final = timedelta(hours=3)
MAX_PROJECT_ROWS: Final = 200
ALERT_PREFIX: Final = 'alert_'
_SEVERITY_BY_NAME: Final[dict[str, Severity]] = {name: name for name in SEVERITIES}


@dataclass(frozen=True)
class Tables:
    feedback: Any
    aggregates: Any
    memory: Any = None
    agents: Any = None
    projects: Any = None
    radar: Any = None
    #: voc-workspaces: a workspace's brief is built only for a member of an active workspace (``_member_role``).
    workspaces: Any = None


@dataclass(frozen=True)
class OrgLayer:
    cards: list[BriefCard]
    summary: str
    model_calls: int


def to_dynamo(value: Any) -> Any:
    """JSON-safe values with floats as Decimal (DynamoDB refuses float)."""
    return json.loads(json.dumps(value, default=str), parse_float=Decimal)


def _text(value: object) -> str:
    return value if isinstance(value, str) else ''


def _strings(value: object) -> tuple[str, ...]:
    return tuple(v for v in value if isinstance(v, str)) if isinstance(value, list) else ()


def card_from_item(item: Mapping[str, Any]) -> BriefCard | None:
    """A stored card back as a ``BriefCard`` (lenient; None when it has no id or kind)."""
    card_id, kind = item.get('id'), item.get('kind')
    if not isinstance(card_id, str) or not isinstance(kind, str):
        return None
    severity = _SEVERITY_BY_NAME.get(str(item.get('severity')), 'info')
    actions = tuple(CardAction(label=_text(a.get('label')), prompt=_text(a.get('prompt')))
                    for a in item.get('actions') or [] if isinstance(a, Mapping))
    facts = item.get('facts')
    code = item.get(CODE_TITLE_FIELD)
    return BriefCard(
        id=card_id, kind=kind, layer='personal' if item.get('layer') == 'personal' else 'org',
        severity=severity, title=_text(item.get('title')), body=_text(item.get('body')),
        facts=store.plain(facts) if isinstance(facts, Mapping) else {}, actions=actions,
        feedback_ids=_strings(item.get('feedback_ids')), urls=_strings(item.get('urls')),
        # A card stored before 8.00.00 has no code title: '' (unknown), never the model's words read as the code's.
        code_title=code if isinstance(code, str) else '',
    )


def _cards_of(items: object) -> list[BriefCard]:
    cards = (card_from_item(i) for i in items if isinstance(i, Mapping)) if isinstance(items, list) else ()
    return [c for c in cards if c is not None]


def _org_is_fresh(row: Mapping[str, Any] | None, marker: str, now: datetime) -> bool:
    """A stored org layer that may be reused: recent, or built from today's reviews; never one an erasure cleared
    (``erased_evidence``: it is written again from what is left)."""
    if not isinstance(row, Mapping) or MARK_FIELD in row:
        return False
    generated = parse_datetime(row.get('generated_at'))
    return generated is not None and (row.get('feedback_marker') == marker or now - generated < ORG_MAX_AGE)


def _launches(tables: Tables, now: datetime, workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    """The release watch's dated launches (none when the projects cannot be read: the brief is built without them)."""
    try:
        return scope_launches(tables.projects, workspace=workspace, today=now.astimezone(UTC).date(),
                              days=CARD_RECENT_DAYS)
    except (ClientError, BotoCoreError, StuckQuery):
        logger.warning('Could not read the launched decisions for the release watch', exc_info=True)
        return []


def org_layer(tables: Tables, scope: CategoryScope, now: datetime, marker: str, *,
              workspace: WorkspaceScope | None) -> OrgLayer:
    """The scope group's org cards: the stored layer when fresh, else built now (one model call), in ``workspace``
    (its own reviews, counters, Radar and company memory; the deployment's when None)."""
    day = now.astimezone(UTC).strftime('%Y-%m-%d')
    key = store.org_key(store.scope_hash(scope), day, workspace=workspace)
    view = scoped_calls(tables.aggregates, workspace)
    row = view.get_item(Key=key).get('Item')
    if _org_is_fresh(row, marker, now) and isinstance(row, Mapping):
        if not row.get(citations.INDEXED_FIELD):
            # A layer written before 8.00.00 is indexed by its first reader (shared/briefing_citations.py).
            index_existing(tables.aggregates, row, now, workspace=workspace)
        return OrgLayer(_cards_of(row.get('cards')), _text(row.get('summary')), 0)
    ctx = BriefContext(feedback_table=tables.feedback, aggregates_table=tables.aggregates, scope=scope, now=now,
                       extra={'signals': read_signals(tables.feedback, tables.aggregates, scope, now,
                                                      workspace=workspace),
                              'radar_table': tables.radar,
                              # The scope's public projects' launched decisions (8.00.00, G231; briefing/launches.py).
                              'launches': _launches(tables, now, workspace)},
                       workspace=workspace)
    cards = within_scope(run_providers(PROVIDERS, ctx), scope)
    alerts = [c for c in cards if c.kind.startswith(ALERT_PREFIX)]
    grounding = build_grounding(query='customer feedback trends, risks and opportunities this week',
                                policy=POLICY_SHARED, aggregates_table=tables.aggregates,
                                memory_table=tables.memory, scope=scope, workspace=workspace)
    words = write_org([c for c in cards if not c.kind.startswith(ALERT_PREFIX)], grounding.text, day)
    org = OrgLayer(alerts + words.cards + within_scope(words.extra, scope), words.summary, words.model_calls)
    item = to_dynamo({
        **key, 'day': day, 'cards': [c.to_item() for c in org.cards], 'summary': org.summary,
        'generated_at': now.isoformat(), 'feedback_marker': marker, 'model_calls': org.model_calls,
        'memory_ids': grounding.memory_ids, 'company_context_included': grounding.company_context_included,
        citations.INDEXED_FIELD: True,
    })
    # Its index rows first, then the row (answering the one it replaced), then the stale index rows and any erasure
    # meanwhile (shared/brief_index_writes.py).
    indexed_write(tables.aggregates, key, item['cards'], item['generated_at'],
                  lambda: view.put_item(Item=item, ReturnValues='ALL_OLD').get('Attributes'), now,
                  workspace=workspace)
    return org


def my_project_names(projects_table: Any, sub: str, *, workspace: WorkspaceScope | None) -> list[str]:
    """Names of the projects of ``workspace`` (the deployment's when None) the reader owns or is a member of (newest
    first, bounded)."""
    if projects_table is None:
        return []
    page = query_partition(
        workspace, projects_table, 'gsi1pk', project_type_pk(workspace=workspace),
        IndexName=PROJECTS_BY_TYPE_INDEX, ScanIndexForward=False, Limit=MAX_PROJECT_ROWS,
        ProjectionExpression='#name, owner_sub, members', ExpressionAttributeNames={'#name': 'name'},
    )
    names = []
    for row in page.get('Items', []):
        members = row.get('members') if isinstance(row.get('members'), Mapping) else {}
        if (row.get('owner_sub') == sub or sub in members) and isinstance(row.get('name'), str):
            names.append(row['name'])
    return names


def _personal_cards(tables: Tables, reader: Reader, scope: CategoryScope, now: datetime,
                    workspace: WorkspaceScope | None) -> list[BriefCard]:
    ctx = BriefContext(feedback_table=tables.feedback, aggregates_table=tables.aggregates, scope=scope, now=now,
                       extra={'reader': reader,
                              'tables': PersonalTables(tables.agents, tables.memory, tables.projects)},
                       workspace=workspace)
    return run_providers(TODO_PROVIDERS, ctx)


def _write_for_reader(tables: Tables, reader: Reader, scope: CategoryScope, cards: list[BriefCard],
                      settings: Mapping[str, Any], day: str, workspace: WorkspaceScope | None) -> Words:
    instructions = str(settings['instructions'])
    grounding = build_grounding(query=instructions or 'what matters in customer feedback today',
                                policy=POLICY_PRIVATE, aggregates_table=tables.aggregates,
                                memory_table=tables.memory, caller_sub=reader.sub, scope=scope,
                                workspace=workspace)
    return write_personal(PersonalInput(
        cards=cards, grounding_text=grounding.text, instructions=instructions, language=str(settings['language']),
        projects=my_project_names(tables.projects, reader.sub, workspace=workspace), day=day,
    ))


def _store_brief(tables: Tables, reader: Reader, day: str, fields: Mapping[str, Any],
                 workspace: WorkspaceScope | None, now: datetime) -> None:
    """Write the reader's brief of ``day`` (card states kept), indexed by the reviews it cites: the index rows
    first, then the row (answering what it replaced), then the stale index rows and any erasure meanwhile
    (shared/brief_index_writes.py). A rebuilt row is no longer one an erasure cleared."""
    values = to_dynamo({**fields, 'day': day, citations.INDEXED_FIELD: True})
    names = {f'#v{n}': name for n, name in enumerate(values)}
    sets = ', '.join(f'#v{n} = :v{n}' for n in range(len(values)))
    key = store.brief_key(reader.sub, day, workspace=workspace)

    def write() -> Mapping[str, Any] | None:
        return scoped_calls(tables.aggregates, workspace).update_item(
            Key=key,
            UpdateExpression=f'SET {sets}, card_state = if_not_exists(card_state, :empty) REMOVE failed_at, #mark',
            ExpressionAttributeNames={**names, '#mark': MARK_FIELD},
            ExpressionAttributeValues={**{f':v{n}': v for n, v in enumerate(values.values())}, ':empty': {}},
            ReturnValues='UPDATED_OLD',
        ).get('Attributes')

    indexed_write(tables.aggregates, key, values['cards'], str(values['generated_at']), write, now,
                  workspace=workspace)


def _deliver(reader: Reader, row: Mapping[str, Any], cards: Iterable[BriefCard], words: Words,
             settings: Mapping[str, Any], day: str, site_url: str, workspace: WorkspaceScope | None) -> bool:
    """Mail a scheduled brief when the reader turned email on (SNS delivers only once confirmed), under its scopes
    (shared/briefing_mail.py ``message_scopes``: default's also under ``deployment``, the scope its copy came from)."""
    if not (settings['enabled'] and settings['email'] and row.get('subscription_arn')):
        return False
    subject, message = mailer.compose(cards=list(cards), headline=words.headline, summary=words.summary,
                                      language=str(settings['language']), day=day, site_url=site_url)
    mailer.publish(reader.sub, subject, message, message_scopes(workspace, deployment_freeze.move_state()))
    return True


#: The notice's ``job_type`` (shared/job_notices.py): Home's brief listens for it.
BRIEF_JOB_TYPE: Final = 'morning_brief'


def notify_brief(sub: str, day: str, status: str, workspace: WorkspaceScope | None = None) -> None:
    """Tell the reader their brief for ``day`` settled, so an open Home re-reads it (best effort, never raises). A
    workspace's brief names its workspace in the notice's ``job_id`` (``brief_{ws}_{day}``)."""
    job_id = f'brief_{day}' if workspace is None else f'brief_{workspace.ws}_{day}'
    job_notices.notify(sub, job_id, status, job_type=BRIEF_JOB_TYPE)


@dataclass(frozen=True)
class BuildRequest:
    sub: str
    username: str
    reason: str
    site_url: str = ''
    #: The workspace whose brief this is (the message's ``workspace_id``), None for the deployment's.
    workspace: WorkspaceScope | None = None




def _member_role(tables: Tables, workspace: WorkspaceScope, sub: str) -> str | None:
    """``sub``'s role in ``workspace`` now (shared/workspace.py ``stored_role``, then the workspace's status), None for
    a non-member or a workspace that is not active. Without voc-workspaces nobody is a member."""
    if tables.workspaces is None:
        return None
    role = stored_role(tables.workspaces, workspace.ws, sub)
    return role if role is not None and is_active(tables.workspaces, workspace.ws) else None


def _reader_for(tables: Tables, request: BuildRequest) -> Reader | None:
    """The reader as Cognito knows them now and, for a workspace's brief, a member of it now (the curator there is
    its admin); None when either check fails: no brief is built for someone who left the workspace."""
    reader = lookup_reader(request.username, request.sub, tables.aggregates)
    if reader is None or request.workspace is None:
        return reader
    role = _member_role(tables, request.workspace, request.sub)
    if role is None:
        return None
    return replace(reader, is_curator=role == WORKSPACE_ADMIN)


def build_for_user(tables: Tables, request: BuildRequest, now: datetime) -> dict[str, Any]:
    """Build (and maybe mail) one reader's brief in the request's workspace (the deployment's without one);
    ``{outcome, model_calls, cards}``."""
    workspace = request.workspace
    row = scoped_calls(tables.aggregates, workspace).get_item(
        Key=prefs.preferences_key(request.sub, workspace=workspace)).get('Item') or {}
    settings = prefs.stored_preferences(row)
    day = prefs.local_day(settings['time_zone'], now)
    reader = _reader_for(tables, request)
    if reader is None:
        store.mark_failed(tables.aggregates, request.sub, day, now, workspace=workspace)
        notify_brief(request.sub, day, store.STATUS_FAILED, workspace)
        return {'outcome': 'reader_gone', 'model_calls': 0, 'cards': 0}
    # In a workspace only its admin role sees every category (``_reader_for`` sets ``is_curator`` to exactly that
    # there); the deployment's ``admins`` group grants nothing inside one.
    scope = scope_for_caller(Caller(subject=reader.sub, is_admin=reader.is_admin, username=reader.username),
                             tables.aggregates, workspace=workspace,
                             workspace_admin=workspace is not None and reader.is_curator)
    marker = store.feedback_marker(tables.aggregates, now, workspace=workspace)
    org = org_layer(tables, scope, now, marker, workspace=workspace)
    words = _write_for_reader(tables, reader, scope,
                              org.cards + _personal_cards(tables, reader, scope, now, workspace),
                              settings, day, workspace)
    cards = within_scope(words.cards + words.extra, scope)
    model_calls = org.model_calls + words.model_calls
    _store_brief(tables, reader, day, {
        'status': store.STATUS_READY, 'cards': [c.to_item() for c in cards],
        'headline': words.headline, 'summary': words.summary or org.summary, 'generated_at': now.isoformat(),
        'feedback_marker': marker, 'settings_marker': store.settings_marker(settings),
        'scope_hash': store.scope_hash(scope), 'language': settings['language'],
        'model_calls': model_calls, 'reason': request.reason,
    }, workspace, now)
    notify_brief(request.sub, day, store.STATUS_READY, workspace)
    mailed = request.reason == REASON_SCHEDULED and _deliver(
        reader, row, cards, words, settings, day, request.site_url, workspace)
    logger.info('Brief built', extra={'cards': len(cards), 'model_calls': model_calls,
                                      'reason': request.reason, 'mailed': mailed})
    return {'outcome': 'built', 'model_calls': model_calls, 'cards': len(cards)}
