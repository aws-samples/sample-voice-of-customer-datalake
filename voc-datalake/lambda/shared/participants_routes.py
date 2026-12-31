"""Participants routes, part 1: settings, lists and people (docs/participants.md -> API).

Included by ``api/engagement_handler.py`` (voc-engagement-api). Every route is behind the main Cognito authorizer and
acts in its request's scope (shared/participants_access.py ``participants_scope``, 8.00.00): the workspace
``X-Workspace-Id`` names, whose participants only its admins (and an entered platform admin) see and change, its
editors and viewers refused (403); else the deployment's, as before. Outside a workspace any signed-in app user still
makes lists and adds people, except the ADMIN routes (settings write, list delete, person erasure, and by id a
member's removal and a person's edit) and the reads of lists and people (the deployment's participants are its
administrators' to read; part 2 gates the asks' and a project's reads); a list's edit answers the stored row to an
administrator only. Anyone but an administrator adds to, edits or names (`list_ids`) only lists they made; another's
answers as an unknown list (``refuse_others_lists``). The settings read is any member's in a workspace (any
signed-in user's outside one). The resolver below is a Powertools ``Router`` named ``app`` so the route tooling (the
admin-gate inventory, vulture's registered-decorator list) reads it like a handler's own routes.
"""
from __future__ import annotations

from typing import Any

from aws_lambda_powertools.event_handler.api_gateway import Router

from shared import engagement_config
from shared.api import get_caller_subject
from shared.delete_audit import actor_from_event, delete_target, record_before_delete, scoped_record_id
from shared.engagement_common import created, id_list, is_id, normalize_email
from shared.exceptions import NotFoundError, ValidationError
from shared.ingest_tables import scoped_calls
from shared.legal_basis import required_legal_basis
from shared.logging import logger, tracer
from shared.participant_supports import start_supports_erasure, stored_address
from shared.participants_access import (
    FAILED_PARTICIPANTS_WORKSPACE,
    ParticipantsScope,
    own_lists,
    participants_scope,
    refuse_others_lists,
    refuse_person_ids,
    require_participants_reader,
)
from shared.participants_asks import asks_of_person
from shared.participants_erasure import erase_person
from shared.participants_intake import branded_scope_settings, collect_people
from shared.participants_keys import member_key
from shared.participants_lists import (
    LIST_NOT_FOUND,
    LIST_PREFIX,
    add_member,
    all_lists,
    create_list,
    delete_list,
    get_lists,
    list_fields,
    list_ids_of_person,
    list_view,
    member_ids,
    remove_member,
    require_list,
    update_list,
)
from shared.participants_settings import (
    from_item,
    in_workspace,
    load_settings,
    may_add_person,
    settings_key,
    validate_changes,
)
from shared.participants_store import (
    MAX_PEOPLE_LISTED,
    PERSON_NOT_FOUND,
    PERSON_PREFIX,
    REASON_EXTERNAL,
    create_person,
    get_people,
    get_person,
    list_people,
    matches_query,
    person_fields,
    person_view,
    require_person,
    update_person,
    upsert_person,
)
from shared.request_body import json_body_value, json_object_body
from shared.request_workspace import request_workspace
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope, optional_scope

app = Router()
MAX_LIST_IDS: int = 50


def _table() -> Any:
    return engagement_config.participants_table()


def _event() -> dict[str, Any]:
    return app.current_event.raw_event


def _sub() -> str:
    return get_caller_subject(_event())


def _list_id(raw: str) -> str:
    if not is_id(raw, LIST_PREFIX):
        raise NotFoundError(LIST_NOT_FOUND)
    return raw


def _person_id(raw: str) -> str:
    if not is_id(raw, PERSON_PREFIX):
        raise NotFoundError(PERSON_NOT_FOUND)
    return raw


def _people_views(table: Any, person_ids: list[str], workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    people = get_people(table, person_ids, workspace=workspace)
    return sorted((person_view(item) for item in people.values()), key=lambda p: str(p.get('email', '')).lower())


# ── Settings ──────────────────────────────────────────────────────────────────

@app.get('/participants/settings')
@tracer.capture_method
def get_settings():
    """The scope's settings: a workspace's own row for any of its members (the one 404 for anyone else), else the
    deployment's for any signed-in user."""
    context = request_workspace(_event(), FAILED_PARTICIPANTS_WORKSPACE)
    workspace = optional_scope(context)
    frontend = engagement_config.frontend_url()
    return {
        'settings': branded_scope_settings(_table(), workspace=workspace),
        'email_enabled': bool(engagement_config.email_from()),
        'board_enabled': bool(engagement_config.board_pool_id()),
        'board_url': f'{frontend}/board' if frontend else '',
    }


@app.put('/participants/settings')
@tracer.capture_method
def put_settings():
    """Admin: company domains, external people, the daily send cap, the sender name, on the scope's own row (a
    workspace's ``WS#{ws}#SETTINGS`` / ``engagement``, shared/participants_settings.py ``settings_key``, for its
    admins; the deployment's for its ``admins``)."""
    scope = require_participants_reader(_event(), write=True)
    # In a workspace its daily cap may be at most the deployment's maximum (8.00.00), which only the deployment's
    # administrators set, on the deployment's row.
    deployment = None if scope.workspace is None else load_settings(_table(), workspace=None)  # deployment: its max
    try:
        changes = validate_changes(json_body_value(app), workspace_max=None if deployment is None else
                                   int(deployment['workspace_daily_max']))
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    key = settings_key(workspace=scope.workspace)
    calls = scoped_calls(_table(), scope.workspace)
    stored = calls.get_item(Key=key, ConsistentRead=True).get('Item') or {}
    item = {**stored, **changes, **key, 'updated_at': now_iso(), 'updated_by': _sub()}
    calls.put_item(Item=item)
    logger.info('Engagement settings saved', extra={'fields': sorted(changes)})
    settings = from_item(item, engagement_config.brand_name(workspace=scope.workspace))
    return {'settings': settings if deployment is None else in_workspace(settings, deployment)}


# ── Lists ─────────────────────────────────────────────────────────────────────

@app.get('/participants/lists')
@tracer.capture_method
def get_all_lists():
    scope = require_participants_reader(_event())
    return {'lists': [list_view(item) for item in all_lists(_table(), workspace=scope.workspace)]}


@app.post('/participants/lists')
@tracer.capture_method
def post_list():
    scope = participants_scope(_event(), write=True)
    item = create_list(_table(), list_fields(json_object_body(app), partial=False), _sub(),
                       workspace=scope.workspace)
    return created({'list': list_view(item)})


@app.get('/participants/lists/<list_id>')
@tracer.capture_method
def get_one_list(list_id: str):
    scope = require_participants_reader(_event())
    table = _table()
    item = require_list(table, _list_id(list_id), workspace=scope.workspace)
    members = member_ids(table, list_id, workspace=scope.workspace)
    return {'list': list_view(item), 'members': _people_views(table, members, scope.workspace)}


@app.put('/participants/lists/<list_id>')
@tracer.capture_method
def put_list(list_id: str):
    scope = participants_scope(_event(), write=True)
    fields = list_fields(json_object_body(app), partial=True)
    if not fields:
        raise ValidationError('Nothing to update: send name, description or kind')
    table = _table()
    # (the list's own edit is its maker's: anyone else is answered as for an unknown list)
    refuse_others_lists(scope, _event(), [require_list(table, _list_id(list_id), workspace=scope.workspace)])
    item = update_list(table, _list_id(list_id), fields, workspace=scope.workspace)
    # (the privacy fix, round 2: the stored list, its count and who made it, is an administrator's to read; anyone
    # else is answered only what they sent)
    if scope.is_admin:
        return {'list': list_view(item)}
    return {'list': {'list_id': item['list_id'], **fields}}


@app.delete('/participants/lists/<list_id>')
@tracer.capture_method
def remove_list(list_id: str):
    """Admin: the list, its memberships and project links go; the people stay. Recorded before anything goes, once
    per list (8.00.00, G115: a record that cannot be written deletes nothing, the 503)."""
    scope = require_participants_reader(_event(), write=True)
    table = _table()
    require_list(table, _list_id(list_id), workspace=scope.workspace)
    record_before_delete(table, kind='participant_list', record_id=scoped_record_id(scope.workspace, list_id),
                         target=delete_target(scope.workspace, list_id=list_id), actor=actor_from_event(_event()))
    delete_list(table, list_id, workspace=scope.workspace)
    logger.info('Participant list deleted', extra={'list_id': list_id})
    return {'success': True}


@app.post('/participants/lists/<list_id>/members')
@tracer.capture_method
def post_members(list_id: str):
    scope = participants_scope(_event(), write=True)
    table = _table()
    # (anyone but an administrator adds to their own lists only: another's is answered as an unknown list)
    refuse_others_lists(scope, _event(), [require_list(table, _list_id(list_id), workspace=scope.workspace)])
    sub = _sub()
    body = json_object_body(app)
    refuse_person_ids(scope, body)
    intake = collect_people(table, branded_scope_settings(table, workspace=scope.workspace), body, created_by=sub,
                            workspace=scope.workspace, reader=scope.is_admin)
    added = sum(add_member(table, list_id, person_id, sub, workspace=scope.workspace)
                for person_id in intake.person_ids)
    logger.info('List members added', extra={'list_id': list_id, 'added': added, 'people_created': intake.created,
                                             'rejected': len(intake.rejected)})
    if not scope.is_admin:
        # (the email probes: who was already a person, or already on the list, is an administrator's to know)
        return {'accepted': intake.accepted, 'rejected': intake.rejected}
    return {'added': added, 'already': len(intake.person_ids) - added, 'created': intake.created,
            'rejected': intake.rejected}


@app.delete('/participants/lists/<list_id>/members/<person_id>')
@tracer.capture_method
def delete_member(list_id: str, person_id: str):
    # (the email probes: a removal by a held id, then an ask on the list, would test that id against an address)
    scope = require_participants_reader(_event(), write=True)
    table = _table()
    require_list(table, _list_id(list_id), workspace=scope.workspace)
    person = _person_id(person_id)
    if _is_member(table, list_id, person, scope.workspace):
        # Recorded before the removal (8.00.00, G115), a new row each time (a person may be added again): a record
        # that cannot be written removes nothing (the 503).
        record_before_delete(table, kind='participant_list_member',
                             target=delete_target(scope.workspace, list_id=list_id, person_id=person),
                             actor=actor_from_event(_event()))
    # (also for a non-member: it tidies a membership's half-written mirror row, recording nothing, as before)
    remove_member(table, list_id, person, workspace=scope.workspace)
    return {'success': True}


def _is_member(table: Any, list_id: str, person_id: str, workspace: WorkspaceScope | None) -> bool:
    """Whether the person is on the list (its member row, read strongly), in the scope."""
    item = scoped_calls(table, workspace).get_item(Key=member_key(list_id, person_id, workspace=workspace),
                                                   ConsistentRead=True, ProjectionExpression='pk').get('Item')
    return isinstance(item, dict)


# ── People ────────────────────────────────────────────────────────────────────

@app.get('/participants/people')
@tracer.capture_method
def get_people_route():
    scope = require_participants_reader(_event())
    workspace = scope.workspace
    params = app.current_event.query_string_parameters or {}
    query = (params.get('q') or '').strip().lower()[:160]
    table = _table()
    list_id = params.get('list_id')
    if not list_id:
        return {'people': [person_view(item) for item in list_people(table, query, workspace=workspace)]}
    require_list(table, _list_id(list_id), workspace=workspace)
    members = get_people(table, member_ids(table, list_id, workspace=workspace), workspace=workspace).values()
    matching = sorted((item for item in members if not query or matches_query(item, query)),
                      key=lambda item: str(item.get('email_lc', '')))
    return {'people': [person_view(item) for item in matching[:MAX_PEOPLE_LISTED]]}


def _add_person(scope: ParticipantsScope, table: Any, settings: dict[str, Any], body: dict[str, Any],
                address: tuple[str, str]) -> dict[str, Any]:
    """The person a POST adds: an administrator's create (a 409 for a known address), else anyone else's find-or-create
    (the email probes, voc-lead 20:28: a known address is the person it names, its stored fields untouched; a new one
    is made, the intake's own find-or-create, a concurrent create included)."""
    email, email_lc = address
    if scope.is_admin:
        return create_person(table, email=email, email_lc=email_lc, fields=person_fields(body), origin='manual',
                             created_by=_sub(), workspace=scope.workspace)
    return {'person_id': upsert_person(table, settings, body, origin='manual', created_by=_sub(),
                                       workspace=scope.workspace)[0]}


@app.post('/participants/people')
@tracer.capture_method
def post_person():
    scope = participants_scope(_event(), write=True)
    body = json_object_body(app)
    table = _table()
    try:
        email, email_lc = normalize_email(body.get('email'))
    except ValueError as exc:
        raise ValidationError('invalid_email') from exc
    settings = branded_scope_settings(table, workspace=scope.workspace)
    if not may_add_person(settings, email_lc):
        raise ValidationError(REASON_EXTERNAL)
    list_ids = id_list(body.get('list_ids'), 'list_ids', LIST_PREFIX, MAX_LIST_IDS)
    own_lists(scope, _event(), table, list_ids)
    fields = person_fields(body)
    # (the address, the settings and the fields were all checked above, before any lookup, for every caller)
    item = _add_person(scope, table, settings, body, (email, email_lc))
    joined = {list_id for list_id in list_ids
              if add_member(table, list_id, item['person_id'], _sub(), workspace=scope.workspace)}
    if not scope.is_admin:
        # What they sent, never a stored row or its id: the same answer whether the address was known or not (an
        # administrator is answered the 409 or the person).
        logger.info('Participant added', extra={'lists': len(list_ids)})
        return created({'person': {'email': email, **fields, 'list_ids': list(list_ids)}})
    logger.info('Participant created', extra={'person_id': item['person_id'], 'lists': len(joined)})
    return created({'person': person_view({**item, 'list_ids': joined})})


@app.get('/participants/people/<person_id>')
@tracer.capture_method
def get_person_route(person_id: str):
    scope = require_participants_reader(_event())
    workspace = scope.workspace
    table = _table()
    item = require_person(table, _person_id(person_id), workspace=workspace)
    lists = get_lists(table, list_ids_of_person(table, person_id, workspace=workspace), workspace=workspace)
    return {'person': person_view(item),
            'lists': sorted((list_view(entry) for entry in lists.values()), key=lambda entry: str(entry.get('name'))),
            'asks': asks_of_person(table, person_id, workspace=workspace)}


@app.put('/participants/people/<person_id>')
@tracer.capture_method
def put_person(person_id: str):
    # (the email probes: an edit by a held id answered whether it exists, and wrote the scope's person)
    scope = require_participants_reader(_event(), write=True)
    body = json_object_body(app)
    if 'email' in body:
        raise ValidationError('email cannot be changed: add the new address as a new person')
    fields = person_fields(body)
    if not fields:
        raise ValidationError('Nothing to update: send name, company, title, notes or tags')
    item = update_person(_table(), _person_id(person_id), fields, workspace=scope.workspace)
    return {'person': person_view(item)}


@app.delete('/participants/people/<person_id>')
@tracer.capture_method
def erase_person_route(person_id: str):
    """Admin: erase the scope's person under the body's ``legal_basis`` (docs/participants.md -> Erasure). First
    (8.00.00, G103) the erasure of their stored address on the scope's feedback boards starts, under the same basis
    (shared/participant_supports.py, through the settings API: voc-retention re-keys their +1s), so a later promote
    finds no address to make a participant of again; a person already gone (a cut erasure's tail) starts none. The
    settings route's refusal is this route's, before the person is erased."""
    event = _event()
    scope = require_participants_reader(event, write=True)
    try:
        legal_basis = required_legal_basis(json_object_body(app).get('legal_basis'))
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    erased_id = _person_id(person_id)
    person = get_person(_table(), erased_id, workspace=scope.workspace)
    address = stored_address(person) if person is not None else None
    if address is not None:
        # (review cdk-02) through the settings API, as the caller: its gate, its job row, its start of voc-retention
        start_supports_erasure(event, address, legal_basis=legal_basis, context=scope.context)
    erase_person(_table(), erased_id, legal_basis=legal_basis, actor=actor_from_event(event),
                 workspace=scope.workspace)
    return {'success': True}
