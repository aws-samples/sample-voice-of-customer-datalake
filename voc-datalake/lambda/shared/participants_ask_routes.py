"""Participants routes, part 2: project links, asks and the public unsubscribe.

Every signed-in route acts in its request's scope (shared/participants_access.py ``participants_scope``, 8.00.00): a
workspace's links and asks for its admins only (an editor or a viewer refused, 403), its own project found through the
request's membership; else the deployment's, as before. The reads (a project's participants, the asks) are the scope's
administrator's (the privacy fix, 12-02). Project writes need edit on the scope's project (``shared/project_access.py``;
404 without view), and a project link answers its view of the linked people to an administrator only. An ask tied to a
project needs edit to create; its send job runs in the ask's scope (shared/participants_send.py). ``POST /unsubscribe`` is PUBLIC and answers 200
whether or not its token is known, M3's freeze or not: an opt-out removes access, so it goes through (the owner,
2026-12-09; shared/deployment_freeze_routes.py ``REMOVES_ACCESS``).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final
from urllib.parse import urlparse

from aws_lambda_powertools.event_handler.api_gateway import Router
from botocore.exceptions import BotoCoreError, ClientError

from shared import engagement_config, participants_send
from shared.api import get_caller_subject
from shared.delete_audit import actor_from_event
from shared.engagement_common import (
    created,
    id_list,
    is_id,
    optional_text,
    required_text,
)
from shared.engagement_identity import (
    can_view_project,
    link_projects_table,
    project_stands,
    require_project_access,
    verified_email,
)
from shared.exceptions import AuthorizationError, ConflictError, NotFoundError, TooManyRequestsError, ValidationError
from shared.ingest_tables import scoped_calls
from shared.logging import logger, tracer
from shared.onboarding import forms_partition
from shared.participants_access import (
    ParticipantsScope,
    own_lists,
    participants_scope,
    refuse_person_ids,
    require_participants_reader,
)
from shared.participants_asks import (
    CANCELLABLE,
    CAP_SENDER_FIELD,
    DAILY_CAP_REFUSAL,
    DEPLOYMENT_DAILY_CEILING,
    MAX_RECIPIENTS,
    PER_SENDER_DAILY_CAP,
    SENDER_CAP_REFUSAL,
    UNSUBSCRIBE_SK,
    ask_view,
    cancel_ask,
    create_ask,
    delete_ask,
    draft_ask,
    get_ask,
    list_asks,
    recipient_rows,
    resolve_token,
    sent_today,
    sent_today_by,
    sent_today_by_everyone,
    token_workspace,
)
from shared.participants_intake import branded_scope_settings, collect_people
from shared.participants_lists import (
    LIST_PREFIX,
    get_lists,
    link_while_project_stands,
    list_view,
    member_ids,
    project_links,
    unlink,
)
from shared.participants_store import (
    PERSON_NOT_FOUND,
    PERSON_PREFIX,
    get_people,
    is_active,
    mark_unsubscribed,
    person_view,
)
from shared.project_access import LEVEL_EDIT, LEVEL_VIEW
from shared.project_gate import PROJECT_NOT_FOUND
from shared.request_body import json_body_value, json_object_body
from shared.tables import get_aggregates_table
from shared.ws_repo import WorkspaceScope

app = Router()
MAX_LIST_IDS: Final = 50
MAX_SUBJECT: Final = 160
MAX_MESSAGE: Final = 4000
MAX_URL: Final = 2000
ASK_NOT_FOUND: Final = 'Ask not found'
_FORM_ID_CHARS: Final = frozenset('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_')


def _event() -> dict[str, Any]:
    return app.current_event.raw_event


def _table() -> Any:
    return engagement_config.participants_table()


# ── Project links ─────────────────────────────────────────────────────────────

def _project_id(scope: ParticipantsScope, project_id: object, level: str) -> str:
    """The scope's project id when the caller has ``level`` on it (404 without view, 403 without the level)."""
    return require_project_access(_event(), project_id, level, workspace=scope.workspace,
                                  membership=scope.membership)


def _project_view(table: Any, project_id: str, workspace: WorkspaceScope | None) -> dict[str, Any]:
    list_ids, person_ids = project_links(table, project_id, workspace=workspace)
    lists = get_lists(table, list_ids, workspace=workspace)
    reach_ids = {pid for list_id in lists for pid in member_ids(table, list_id, workspace=workspace)} | set(person_ids)
    everyone = get_people(table, reach_ids, workspace=workspace)
    return {
        'lists': sorted((list_view(item) for item in lists.values()), key=lambda entry: str(entry.get('name'))),
        'people': sorted((person_view(everyone[pid]) for pid in person_ids if pid in everyone),
                         key=lambda entry: str(entry.get('email', '')).lower()),
        'reach': sum(1 for item in everyone.values() if is_active(item)),
    }


@app.get('/participants/projects/<project_id>')
@tracer.capture_method
def get_project_participants(project_id: str):
    scope = require_participants_reader(_event())
    project_id = _project_id(scope, project_id, LEVEL_VIEW)
    return _project_view(_table(), project_id, scope.workspace)


@app.post('/participants/projects/<project_id>')
@tracer.capture_method
def post_project_participants(project_id: str):
    """Edit: link lists and people (existing ids, or new people by email) to the scope's project."""
    scope = participants_scope(_event(), write=True)
    workspace = scope.workspace
    project_id = _project_id(scope, project_id, LEVEL_EDIT)
    body = json_object_body(app)
    refuse_person_ids(scope, body)
    table = _table()
    sub = get_caller_subject(_event())
    list_ids = id_list(body.get('list_ids'), 'list_ids', LIST_PREFIX, MAX_LIST_IDS)
    # (anyone but an administrator links their own lists only: another's is answered as an unknown list)
    own_lists(scope, _event(), table, list_ids)
    admin = scope.is_admin
    # Read again before the intake (option (A) of 2026-12-11): a delete begun since the gate creates no person. A delete
    # whose fence lands during the intake itself still finds its people kept (as after any promote; a later erasure by
    # email reaches them), its links refused below.
    if not project_stands(project_id, workspace=workspace):
        raise NotFoundError(PROJECT_NOT_FOUND)
    intake = collect_people(table, branded_scope_settings(table, workspace=workspace), body, created_by=sub, workspace=workspace,
                            reader=admin)
    # Each link checks the project in its own transaction (8.00.00): a delete begun since the read above is refused
    # every link it would not read.
    targets = [*(('LIST', list_id) for list_id in list_ids), *(('PERSON', person_id) for person_id in intake.person_ids)]
    if not link_while_project_stands(table, project_id, targets, sub, projects=link_projects_table(),
                                     workspace=workspace):
        raise NotFoundError(PROJECT_NOT_FOUND)
    logger.info('Project participants linked', extra={'project_id': project_id, 'lists': len(list_ids),
                                                      'people': len(intake.person_ids)})
    # (the owner's privacy fix: the project's view names every linked person's email, a read of the deployment's
    # participants, so only an administrator is answered it; anyone else, what their own input did, never who was
    # already a person: the email probes)
    if admin:
        return {**_project_view(table, project_id, workspace), 'created': intake.created,
                'rejected': intake.rejected}
    return {'accepted': intake.accepted, 'rejected': intake.rejected}


@app.delete('/participants/projects/<project_id>/lists/<list_id>')
@tracer.capture_method
def unlink_project_list(project_id: str, list_id: str):
    scope = participants_scope(_event(), write=True)
    project_id = _project_id(scope, project_id, LEVEL_EDIT)
    if is_id(list_id, LIST_PREFIX):
        unlink(_table(), project_id, 'LIST', list_id, workspace=scope.workspace)
    return {'success': True}


@app.delete('/participants/projects/<project_id>/people/<person_id>')
@tracer.capture_method
def unlink_project_person(project_id: str, person_id: str):
    scope = participants_scope(_event(), write=True)
    project_id = _project_id(scope, project_id, LEVEL_EDIT)
    if is_id(person_id, PERSON_PREFIX):
        unlink(_table(), project_id, 'PERSON', person_id, workspace=scope.workspace)
    return {'success': True}


# ── Asks ──────────────────────────────────────────────────────────────────────

def _api_base() -> str:
    context = _event().get('requestContext') or {}
    host, stage = context.get('domainName'), context.get('stage')
    if not isinstance(host, str) or not host or not isinstance(stage, str) or not stage:
        raise ValidationError('The request has no API host to build links from')
    return f'https://{host}/{stage}'


def _form_exists(form_id: str, workspace: WorkspaceScope | None) -> bool:
    """Whether the scope's forms hold ``form_id`` (shared/onboarding.py ``forms_partition``: a workspace's own forms
    in one, whose public widget page routes by the form's lookup row)."""
    table = get_aggregates_table()
    if table is None:
        return False
    found = scoped_calls(table, workspace).get_item(Key={'pk': forms_partition(workspace), 'sk': f'FORM#{form_id}'},
                                                    ProjectionExpression='pk')
    return 'Item' in found


def _ask_link(raw: object, api_base: str, workspace: WorkspaceScope | None) -> dict[str, str]:
    """``{kind: 'form', form_id, url: <widget page>}`` or ``{kind: 'url', url}`` (https only)."""
    if not isinstance(raw, dict) or raw.get('kind') not in ('form', 'url'):
        raise ValidationError("link must be {kind: 'form', form_id} or {kind: 'url', url}")
    if raw['kind'] == 'form':
        form_id = raw.get('form_id')
        if not isinstance(form_id, str) or not 0 < len(form_id) <= 64 or set(form_id) - _FORM_ID_CHARS:
            raise ValidationError('link.form_id is not a form id')
        if not _form_exists(form_id, workspace):
            raise ValidationError('form_not_found')
        return {'kind': 'form', 'form_id': form_id, 'url': f'{api_base}/feedback-forms/{form_id}/iframe'}
    url = optional_text(raw, 'url', MAX_URL) or ''
    parsed = urlparse(url)
    if parsed.scheme != 'https' or not parsed.netloc:
        raise ValidationError('link.url must be an https:// address')
    return {'kind': 'url', 'url': url}


def _recipients(scope: ParticipantsScope, table: Any, body: Mapping[str, Any], event: dict[str, Any]) -> list[str]:
    """Every person of the named lists plus the named people, de-duplicated (lists first). The lists are read as every
    route that names one reads them (participants_access.py ``own_lists``): to anyone but an administrator only the
    lists that caller made count, another's is answered as an unknown one (the email probes), so its size cannot be
    measured through ``too_many_recipients`` against the sender's cap."""
    list_ids = id_list(body.get('list_ids'), 'list_ids', LIST_PREFIX, MAX_LIST_IDS)
    person_ids = id_list(body.get('person_ids'), 'person_ids', PERSON_PREFIX, MAX_RECIPIENTS)
    own_lists(scope, event, table, list_ids)
    ordered: dict[str, None] = {}
    for list_id in list_ids:
        ordered.update(dict.fromkeys(member_ids(table, list_id, limit=MAX_RECIPIENTS + 1,
                                                workspace=scope.workspace)))
        if len(ordered) > MAX_RECIPIENTS:
            raise ValidationError('too_many_recipients')
    ordered.update(dict.fromkeys(person_ids))
    if len(ordered) > MAX_RECIPIENTS:
        raise ValidationError('too_many_recipients')
    return list(ordered)


def _ask_fields(scope: ParticipantsScope, body: Mapping[str, Any], event: dict[str, Any]) -> dict[str, Any]:
    """subject, message, project_id (edit on the scope's project required), link, api_base and the Reply-To
    address."""
    fields: dict[str, Any] = {'subject': required_text(body, 'subject', MAX_SUBJECT),
                              'message': required_text(body, 'message', MAX_MESSAGE)}
    if body.get('project_id') is not None:
        fields['project_id'] = _project_id(scope, body['project_id'], LEVEL_EDIT)
    api_base = _api_base()
    fields.update(link=_ask_link(body.get('link'), api_base, scope.workspace), api_base=api_base,
                  created_by_email=verified_email(event))
    return fields


def _check_capacity(table: Any, active: int, capped_sender: str, workspace: WorkspaceScope | None) -> None:
    """400 without recipients; 429 over the sender's own cap (when they have one), the scope's daily cap (its effective
    ``daily_send_cap``, a workspace's at most the deployment's maximum, against its own count) or every scope's count
    under the deployment's ceiling (shared/participants_asks.py ``claim_send``, 8.00.00)."""
    if not active:
        raise ValidationError('no_recipients')
    if capped_sender and sent_today_by(table, capped_sender) + active > PER_SENDER_DAILY_CAP:
        raise TooManyRequestsError(SENDER_CAP_REFUSAL)
    settings = branded_scope_settings(table, workspace=workspace)
    if sent_today(table, workspace=workspace) + active > int(settings['daily_send_cap']):
        raise TooManyRequestsError(DAILY_CAP_REFUSAL)
    if sent_today_by_everyone(table) + active > DEPLOYMENT_DAILY_CEILING:
        raise TooManyRequestsError(DAILY_CAP_REFUSAL)


def _shown(view: dict[str, Any], body: Mapping[str, Any], admin: bool) -> dict[str, Any]:
    """An ask's view as its caller is answered it: without ``counts`` for anyone but an administrator when it names
    lists (the email probes: a count of a list's members is a read of the deployment's participants)."""
    if body.get('list_ids') and not admin:
        view.pop('counts', None)
    return view


#: A non-administrator's dry run (the landing review's s1).
DRY_RUN_ADMIN_ONLY: Final = (
    'Only an administrator can run an ask as a dry run: send it to see its answer.'
)

@app.post('/participants/asks')
@tracer.capture_method
def post_ask():
    """Create an ask and start sending it (202): see shared/participants_send.py. ``"dry_run": true`` (an
    administrator's: anyone else's is a 403, ``DRY_RUN_ADMIN_ONLY``) runs every check the same way and answers 200 with
    the ask it would have made, writing and sending nothing (a live check's ask)."""
    if not engagement_config.email_from():
        raise ConflictError('email_not_configured')
    body = json_object_body(app)
    dry_run = body.get('dry_run', False)
    if not isinstance(dry_run, bool):
        raise ValidationError('dry_run must be true or false')
    event = _event()
    scope = participants_scope(event, write=True)
    if dry_run and not scope.is_admin:
        # (the landing review's s1: free and leaving nothing, a dry run would let anyone repeat an ask's answers at no
        # cost, a still-open probe among them)
        raise AuthorizationError(DRY_RUN_ADMIN_ONLY)
    fields = _ask_fields(scope, body, event)
    refuse_person_ids(scope, body)
    table = _table()
    sender = get_caller_subject(event)  # never empty: it raises AuthorizationError without a sub
    admin = scope.is_admin
    recipients = _recipients(scope, table, body, event)
    people = get_people(table, recipients, workspace=scope.workspace)
    if any(pid not in people for pid in body.get('person_ids') or ()):
        raise NotFoundError(PERSON_NOT_FOUND)
    recipients = [pid for pid in recipients if pid in people]
    active = sum(1 for pid in recipients if is_active(people[pid]))
    # The per-sender cap holds any signed-in user's asks to 50 emails a day; an administrator, who
    # already sets the deployment's own daily cap, is bounded by that cap only.
    capped_sender = '' if admin else sender
    # (the email probes) Who is unsubscribed is the deployment's people to know: anyone else is refused and capped on
    # the recipients they named, active or not, so a list holding one known, unsubscribed address answers as one
    # holding a new address (the send still skips the unsubscribed); an administrator, on the active ones.
    _check_capacity(table, active if admin else len(recipients), capped_sender, scope.workspace)
    stored = {**fields, **({CAP_SENDER_FIELD: capped_sender} if capped_sender else {})}
    if dry_run:
        logger.info('Ask dry run', extra={'recipients': len(recipients), 'active': active})
        return {'dry_run': True, 'ask': _shown(ask_view(draft_ask(stored, recipients, sender)), body, admin)}
    ask = create_ask(table, stored, recipients, sender, workspace=scope.workspace)
    participants_send.start(ask['ask_id'], workspace=scope.workspace)
    logger.info('Ask created', extra={'ask_id': ask['ask_id'], 'recipients': len(recipients), 'active': active})
    return created({'ask': _shown(ask_view(ask), body, admin)}, status_code=202)


def _listed(scope: ParticipantsScope, ask: Mapping[str, Any], wanted: str | None, event: dict[str, Any],
            seen: dict[str, bool]) -> bool:
    """Whether ``ask`` belongs in the list: the wanted project's only, else any of the scope's the caller may
    view."""
    project_id = ask.get('project_id')
    if wanted:
        return project_id == wanted
    if not isinstance(project_id, str):
        return True
    if project_id not in seen:
        seen[project_id] = can_view_project(event, project_id, workspace=scope.workspace,
                                            membership=scope.membership)
    return seen[project_id]


@app.get('/participants/asks')
@tracer.capture_method
def get_asks():
    scope = require_participants_reader(_event())
    params = app.current_event.query_string_parameters or {}
    event = _event()
    wanted = params.get('project_id')
    if wanted:
        wanted = _project_id(scope, wanted, LEVEL_VIEW)
    seen: dict[str, bool] = {}
    return {'asks': [ask_view(ask) for ask in list_asks(_table(), workspace=scope.workspace)
                     if _listed(scope, ask, wanted, event, seen)]}


def _recipient_view(row: Mapping[str, Any], person: Mapping[str, Any] | None) -> dict[str, Any]:
    """One recipient with the person's email and name read live (None once erased)."""
    return {
        'person_id': row['person_id'], 'email': person.get('email') if person else None,
        'name': person.get('name') if person else None, 'status': row.get('status'),
        'sent_at': row.get('sent_at'), 'responded_at': row.get('responded_at'), 'error': row.get('error'),
    }


@app.get('/participants/asks/<ask_id>')
@tracer.capture_method
def get_one_ask(ask_id: str):
    scope = require_participants_reader(_event())
    workspace = scope.workspace
    table = _table()
    ask = get_ask(table, ask_id, workspace=workspace) if is_id(ask_id, 'ask') else None
    if ask is None:
        raise NotFoundError(ASK_NOT_FOUND)
    if isinstance(ask.get('project_id'), str) and not can_view_project(
            _event(), ask['project_id'], workspace=workspace, membership=scope.membership):
        raise NotFoundError(ASK_NOT_FOUND)
    # (the project check stays live for an administrator: an ask's project deleted since is not found, and hidden)
    rows = recipient_rows(table, ask_id, workspace=workspace)
    people = get_people(table, [str(row['person_id']) for row in rows], workspace=workspace)
    return {'ask': ask_view(ask), 'recipients': [_recipient_view(row, people.get(str(row['person_id'])))
                                                 for row in rows]}


def _own_ask(scope: ParticipantsScope, ask_id: str) -> dict[str, Any]:
    """The scope's ask, for its sender or the scope's administrator; anyone else gets the unknown ask's not-found (an
    ask's existence is the participants', the read gate's rule), never a 403."""
    event = _event()
    ask = get_ask(_table(), ask_id, workspace=scope.workspace) if is_id(ask_id, 'ask') else None
    if ask is None or not (scope.is_admin or ask.get('created_by') == get_caller_subject(event)):
        raise NotFoundError(ASK_NOT_FOUND)
    return ask


@app.post('/participants/asks/<ask_id>/cancel')
@tracer.capture_method
def cancel_one_ask(ask_id: str):
    """Cancel a queued or sending ask (409 ``ask_finished`` once it finished or was cancelled). The send job reads the
    ask before each email, so it stops before the next one and settles what is still queued ``cancelled``; an email
    already handed to SES is sent, and the answer's counts say how many went (an administrator's)."""
    scope = participants_scope(_event(), write=True)
    ask = _own_ask(scope, ask_id)
    table = _table()
    event = _event()
    if ask.get('status') not in CANCELLABLE or not cancel_ask(table, ask_id, get_caller_subject(event),
                                                              workspace=scope.workspace):
        raise ConflictError('ask_finished')
    logger.info('Ask cancelled', extra={'ask_id': ask_id})
    view = ask_view(get_ask(table, ask_id, workspace=scope.workspace) or ask)
    if not scope.is_admin:
        # (the sender's answer, like an ask's that named lists: no counts, which can be a list's members)
        view.pop('counts', None)
    return {'ask': view}


@app.delete('/participants/asks/<ask_id>')
@tracer.capture_method
def delete_one_ask(ask_id: str):
    """Delete a finished or cancelled ask (409 ``ask_sending`` while it is queued or sends: cancel first). A cancelled
    ask's job still running writes nothing to it once deleted (every count, settle and finish is conditional on the
    rows existing), the token of an email it was sending attributes nothing (``live_response``), and that one email
    is logged (the job's warning: in no recipient row). See
    ``participants_asks.delete_ask``: the unsubscribe links stay working."""
    scope = participants_scope(_event(), write=True)
    ask = _own_ask(scope, ask_id)
    if ask.get('status') in CANCELLABLE:
        raise ConflictError('ask_sending')
    table = _table()
    rows = recipient_rows(table, ask_id, limit=MAX_RECIPIENTS + 1, workspace=scope.workspace)
    recipients = delete_ask(table, ask, rows, actor_from_event(_event()), workspace=scope.workspace)
    logger.info('Ask deleted', extra={'ask_id': ask_id, 'recipients': recipients})
    return {'success': True}


# ── Unsubscribe (PUBLIC) ──────────────────────────────────────────────────────

def _unsubscribe_token() -> object:
    """``?t=`` (RFC 8058 one-click posts a form body, the token is in the URL), else JSON ``{token}``."""
    token = (app.current_event.query_string_parameters or {}).get('t')
    if token:
        return token
    try:
        body = json_body_value(app)
    except ValidationError:
        return None
    return body.get('token') if isinstance(body, dict) else None


@app.post('/unsubscribe')
@tracer.capture_method
def unsubscribe():
    """200 ``{success: true}``: the answer never says whether the token was known.

    The person is the one of the workspace the stored token row names (``token_workspace``: the deployment's when
    it names none, every token today), never one the caller names; a row naming no workspace it may be used in
    unsubscribes nobody.

    M3's freeze does not refuse it (the owner, 2026-12-09): a mail provider's one-click request is sent once and never
    retried, so a 503 would lose the opt-out. It writes the person's status only (``mark_unsubscribed``: one
    conditional update of an existing row, never a new one); that a late opt-out reaches default's copy is M3's to
    keep (docs/multi-workspace.md, the cut-over's preconditions)."""
    try:
        table = _table()
        row = resolve_token(table, _unsubscribe_token(), UNSUBSCRIBE_SK)
        workspace = None if row is None else token_workspace(row)
        if row is not None and mark_unsubscribed(table, row['person_id'], workspace=workspace):
            logger.info('Participant unsubscribed', extra={'person_id': row['person_id']})
    except (ClientError, BotoCoreError):
        logger.exception('Unsubscribe could not be recorded')
    except ValueError:
        logger.warning('Unsubscribe token names no workspace it may be used in')
    return {'success': True}
