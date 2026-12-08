"""Participants routes, part 1: settings, lists and people (docs/participants.md -> API).

Included by ``api/engagement_handler.py`` (voc-engagement-api). Every route is behind
the main Cognito authorizer: any signed-in app user, except the ADMIN routes
(settings write, list delete, person erasure, and by id a member's removal and a person's edit) and the reads of
lists and people (shared/participants_access.py: the deployment's participants are its administrators' to read;
part 2 gates the asks' and a project's reads); a list's edit answers the stored row to an administrator only. Anyone
but an administrator adds to, edits or names (`list_ids`) only lists they made; another's answers as an unknown list
(``refuse_others_lists``). The resolver below is a Powertools
``Router`` named ``app`` so the route tooling (the admin-gate inventory, vulture's
registered-decorator list) reads it like a handler's own routes.
"""
from __future__ import annotations

from typing import Any

from aws_lambda_powertools.event_handler.api_gateway import Router

from shared import engagement_config
from shared.api import get_caller_subject, require_admin
from shared.delete_audit import actor_from_event, record_delete
from shared.engagement_common import created, id_list, is_id, normalize_email
from shared.exceptions import NotFoundError, ValidationError
from shared.legal_basis import required_legal_basis
from shared.logging import logger, tracer
from shared.participants_access import (
    may_read_participants,
    own_lists,
    refuse_others_lists,
    refuse_person_ids,
    require_participants_reader,
)
from shared.participants_asks import asks_of_person
from shared.participants_erasure import erase_person
from shared.participants_intake import collect_people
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
from shared.participants_settings import SETTINGS_KEY, from_item, load_settings, may_add_person, validate_changes
from shared.participants_store import (
    MAX_PEOPLE_LISTED,
    PERSON_NOT_FOUND,
    PERSON_PREFIX,
    REASON_EXTERNAL,
    create_person,
    get_people,
    list_people,
    matches_query,
    person_fields,
    person_view,
    require_person,
    update_person,
    upsert_person,
)
from shared.project_request_scope import refuse_deployment_write_in_workspace
from shared.request_body import json_body_value, json_object_body
from shared.timestamps import now_iso

app = Router()
MAX_LIST_IDS: int = 50


def _table() -> Any:
    return engagement_config.participants_table()


def _event() -> dict[str, Any]:
    return app.current_event.raw_event


def _sub() -> str:
    return get_caller_subject(_event())


def _settings(table: Any) -> dict[str, Any]:
    return load_settings(table, engagement_config.brand_name(), workspace=None)


def _list_id(raw: str) -> str:
    if not is_id(raw, LIST_PREFIX):
        raise NotFoundError(LIST_NOT_FOUND)
    return raw


def _person_id(raw: str) -> str:
    if not is_id(raw, PERSON_PREFIX):
        raise NotFoundError(PERSON_NOT_FOUND)
    return raw


def _people_views(table: Any, person_ids: list[str]) -> list[dict[str, Any]]:
    people = get_people(table, person_ids, workspace=None)
    return sorted((person_view(item) for item in people.values()), key=lambda p: str(p.get('email', '')).lower())


# ── Settings ──────────────────────────────────────────────────────────────────

@app.get('/participants/settings')
@tracer.capture_method
def get_settings():
    frontend = engagement_config.frontend_url()
    return {
        'settings': _settings(_table()),
        'email_enabled': bool(engagement_config.email_from()),
        'board_enabled': bool(engagement_config.board_pool_id()),
        'board_url': f'{frontend}/board' if frontend else '',
    }


@app.put('/participants/settings')
@tracer.capture_method
def put_settings():
    """Admin: company domains, external people, the daily send cap, the sender name. The deployment's row: a write in
    a workspace refuses, as the lists' and the people's do, until the switch routes it to the workspace's own form
    (shared/participants_settings.py ``settings_key``)."""
    refuse_deployment_write_in_workspace(app.current_event.raw_event)
    require_admin(_event())
    try:
        changes = validate_changes(json_body_value(app))
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    table = _table()
    stored = table.get_item(Key=SETTINGS_KEY, ConsistentRead=True).get('Item') or {}
    item = {**stored, **changes, **SETTINGS_KEY, 'updated_at': now_iso(), 'updated_by': _sub()}
    table.put_item(Item=item)
    logger.info('Engagement settings saved', extra={'fields': sorted(changes)})
    return {'settings': from_item(item, engagement_config.brand_name())}


# ── Lists ─────────────────────────────────────────────────────────────────────

@app.get('/participants/lists')
@tracer.capture_method
def get_all_lists():
    require_participants_reader(_event())
    return {'lists': [list_view(item) for item in all_lists(_table(), workspace=None)]}


@app.post('/participants/lists')
@tracer.capture_method
def post_list():
    # The deployment's people: refused first from a workspace other than default before the flip.
    refuse_deployment_write_in_workspace(app.current_event.raw_event)
    item = create_list(_table(), list_fields(json_object_body(app), partial=False), _sub(), workspace=None)
    return created({'list': list_view(item)})


@app.get('/participants/lists/<list_id>')
@tracer.capture_method
def get_one_list(list_id: str):
    require_participants_reader(_event())
    table = _table()
    item = require_list(table, _list_id(list_id), workspace=None)
    return {'list': list_view(item), 'members': _people_views(table, member_ids(table, list_id, workspace=None))}


@app.put('/participants/lists/<list_id>')
@tracer.capture_method
def put_list(list_id: str):
    fields = list_fields(json_object_body(app), partial=True)
    if not fields:
        raise ValidationError('Nothing to update: send name, description or kind')
    table = _table()
    # (the list's own edit is its maker's: anyone else is answered as for an unknown list)
    refuse_others_lists(_event(), [require_list(table, _list_id(list_id), workspace=None)])
    item = update_list(table, _list_id(list_id), fields, workspace=None)
    # (the privacy fix, round 2: the stored list, its count and who made it, is an administrator's to read; anyone
    # else is answered only what they sent)
    if may_read_participants(_event()):
        return {'list': list_view(item)}
    return {'list': {'list_id': item['list_id'], **fields}}


@app.delete('/participants/lists/<list_id>')
@tracer.capture_method
def remove_list(list_id: str):
    """Admin: the list, its memberships and project links go; the people stay."""
    require_admin(_event())
    table = _table()
    delete_list(table, _list_id(list_id), workspace=None)
    record_delete(table, kind='participant_list', target={'list_id': list_id}, actor=actor_from_event(_event()))
    logger.info('Participant list deleted', extra={'list_id': list_id})
    return {'success': True}


@app.post('/participants/lists/<list_id>/members')
@tracer.capture_method
def post_members(list_id: str):
    # The deployment's people: refused first from a workspace other than default before the flip.
    refuse_deployment_write_in_workspace(app.current_event.raw_event)
    table = _table()
    # (anyone but an administrator adds to their own lists only: another's is answered as an unknown list)
    refuse_others_lists(_event(), [require_list(table, _list_id(list_id), workspace=None)])
    sub = _sub()
    admin = may_read_participants(_event())
    body = json_object_body(app)
    refuse_person_ids(_event(), body)
    intake = collect_people(table, _settings(table), body, created_by=sub, workspace=None, reader=admin)
    added = sum(add_member(table, list_id, person_id, sub, workspace=None) for person_id in intake.person_ids)
    logger.info('List members added', extra={'list_id': list_id, 'added': added, 'people_created': intake.created,
                                             'rejected': len(intake.rejected)})
    if not admin:
        # (the email probes: who was already a person, or already on the list, is an administrator's to know)
        return {'accepted': intake.accepted, 'rejected': intake.rejected}
    return {'added': added, 'already': len(intake.person_ids) - added, 'created': intake.created,
            'rejected': intake.rejected}


@app.delete('/participants/lists/<list_id>/members/<person_id>')
@tracer.capture_method
def delete_member(list_id: str, person_id: str):
    # (the email probes: a removal by a held id, then an ask on the list, would test that id against an address)
    require_admin(_event())
    table = _table()
    require_list(table, _list_id(list_id), workspace=None)
    if remove_member(table, list_id, _person_id(person_id), workspace=None):
        record_delete(table, kind='participant_list_member', target={'list_id': list_id, 'person_id': person_id},
                      actor=actor_from_event(_event()))
    return {'success': True}


# ── People ────────────────────────────────────────────────────────────────────

@app.get('/participants/people')
@tracer.capture_method
def get_people_route():
    require_participants_reader(_event())
    params = app.current_event.query_string_parameters or {}
    query = (params.get('q') or '').strip().lower()[:160]
    table = _table()
    list_id = params.get('list_id')
    if not list_id:
        return {'people': [person_view(item) for item in list_people(table, query, workspace=None)]}
    require_list(table, _list_id(list_id), workspace=None)
    members = get_people(table, member_ids(table, list_id, workspace=None), workspace=None).values()
    matching = sorted((item for item in members if not query or matches_query(item, query)),
                      key=lambda item: str(item.get('email_lc', '')))
    return {'people': [person_view(item) for item in matching[:MAX_PEOPLE_LISTED]]}


@app.post('/participants/people')
@tracer.capture_method
def post_person():
    # The deployment's people: refused first from a workspace other than default before the flip.
    refuse_deployment_write_in_workspace(app.current_event.raw_event)
    body = json_object_body(app)
    table = _table()
    try:
        email, email_lc = normalize_email(body.get('email'))
    except ValueError as exc:
        raise ValidationError('invalid_email') from exc
    settings = _settings(table)
    if not may_add_person(settings, email_lc):
        raise ValidationError(REASON_EXTERNAL)
    list_ids = id_list(body.get('list_ids'), 'list_ids', LIST_PREFIX, MAX_LIST_IDS)
    own_lists(_event(), table, list_ids)
    sub = _sub()
    fields = person_fields(body)
    admin = may_read_participants(_event())
    if admin:
        item = create_person(table, email=email, email_lc=email_lc, fields=fields, origin='manual',
                             created_by=sub, workspace=None)
    else:
        # (the email probes, voc-lead 20:28) Anyone else's add: a known address is the person it names, its stored
        # fields untouched; a new one is made (the intake's own find-or-create, a concurrent create included). The
        # address, the settings and the fields were all checked above, before any lookup, for every caller.
        item = {'person_id': upsert_person(table, settings, body, origin='manual', created_by=sub,
                                           workspace=None)[0]}
    joined = {list_id for list_id in list_ids if add_member(table, list_id, item['person_id'], sub, workspace=None)}
    if not admin:
        # What they sent, never a stored row or its id: the same answer whether the address was known or not (an
        # administrator is answered the 409 or the person).
        logger.info('Participant added', extra={'lists': len(list_ids)})
        return created({'person': {'email': email, **fields, 'list_ids': list(list_ids)}})
    logger.info('Participant created', extra={'person_id': item['person_id'], 'lists': len(joined)})
    return created({'person': person_view({**item, 'list_ids': joined})})


@app.get('/participants/people/<person_id>')
@tracer.capture_method
def get_person_route(person_id: str):
    require_participants_reader(_event())
    table = _table()
    item = require_person(table, _person_id(person_id), workspace=None)
    lists = get_lists(table, list_ids_of_person(table, person_id, workspace=None), workspace=None)
    return {'person': person_view(item),
            'lists': sorted((list_view(entry) for entry in lists.values()), key=lambda entry: str(entry.get('name'))),
            'asks': asks_of_person(table, person_id, workspace=None)}


@app.put('/participants/people/<person_id>')
@tracer.capture_method
def put_person(person_id: str):
    # (the email probes: an edit by a held id answered whether it exists, and wrote the deployment's person)
    require_admin(_event())
    body = json_object_body(app)
    if 'email' in body:
        raise ValidationError('email cannot be changed: add the new address as a new person')
    fields = person_fields(body)
    if not fields:
        raise ValidationError('Nothing to update: send name, company, title, notes or tags')
    item = update_person(_table(), _person_id(person_id), fields, workspace=None)
    return {'person': person_view(item)}


@app.delete('/participants/people/<person_id>')
@tracer.capture_method
def erase_person_route(person_id: str):
    """Admin: erase the person under the body's ``legal_basis`` (docs/participants.md -> Erasure)."""
    event = _event()
    require_admin(event)
    try:
        legal_basis = required_legal_basis(json_object_body(app).get('legal_basis'))
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    erase_person(_table(), _person_id(person_id), legal_basis=legal_basis, actor=actor_from_event(event),
                 workspace=None)
    return {'success': True}
