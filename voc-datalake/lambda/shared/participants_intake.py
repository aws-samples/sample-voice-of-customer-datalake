"""People named in a request body: existing ``person_ids`` plus new ``people`` by email.

Shared by ``POST /participants/lists/{id}/members`` and ``POST /participants/projects/{id}``.
A new person whose address is invalid, or external while external people are off,
is reported in ``rejected`` (``{email, reason}``) and the rest go ahead; a known
address resolves to its existing person, unsubscribed or not (they are skipped
at send, never re-subscribed).

A new person's ``origin`` is ``manual`` unless the body says ``origin: 'assistant'`` (the AI
assistant's approved ``add_participants`` card). ``feature_request`` is set only by the board,
server-side: a client cannot claim it (400).
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Final

from shared import engagement_config
from shared.engagement_common import id_list, normalize_email
from shared.exceptions import NotFoundError, ValidationError
from shared.ingest_tables import scoped_calls
from shared.participants_settings import in_workspace, load_settings, may_add_person
from shared.participants_store import (
    PERSON_NOT_FOUND,
    PERSON_PREFIX,
    REASON_EXTERNAL,
    REASON_INVALID_EMAIL,
    get_people,
    person_fields,
    upsert_person,
)
from shared.ws_repo import WorkspaceScope

MAX_PEOPLE_PER_REQUEST: Final = 200
MAX_REJECTED_EMAIL_CHARS: Final = 254
#: The origins a client may claim for the people it adds (``feature_request`` is the board's own).
CLIENT_ORIGINS: Final = ('manual', 'assistant')


@dataclass
class Intake:
    person_ids: list[str] = field(default_factory=list)
    created: int = 0
    rejected: list[dict[str, str]] = field(default_factory=list)
    #: What went ahead as anyone but an administrator is answered it (the email probes): the distinct addresses
    #: taken. Their ``person_ids`` are refused before the intake (7.285.00).
    accepted: int = 0


def scope_settings(table: Any, brand_name: str = '', *, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """The scope's effective engagement settings (shared/participants_settings.py ``load_settings``), read through the
    participants' layer: the table itself for the deployment's row, the workspace's view in one (8.00.00: the settings
    route, an ask's daily cap and the send job read the scope's own row). In a workspace its daily cap is held to the
    deployment's ``workspace_daily_max`` (``in_workspace``: the deployment's row read too, a limit, no data)."""
    own = load_settings(scoped_calls(table, workspace), brand_name, workspace=workspace)
    return own if workspace is None else in_workspace(own, load_settings(table, workspace=None))  # deployment: the cap


def branded_scope_settings(table: Any, *, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """The scope's effective engagement settings, its own brand name the default sender's (the participants' and the
    asks' routes)."""
    return scope_settings(table, engagement_config.brand_name(workspace=workspace), workspace=workspace)


def _new_people(body: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    people = body.get('people')
    if people is None:
        return []
    if not isinstance(people, list) or not all(isinstance(entry, dict) for entry in people):
        raise ValidationError('people must be a list of objects with an email')
    return people


def _rejected(entry: Mapping[str, Any], reason: str) -> dict[str, str]:
    email = entry.get('email')
    return {'email': email.strip()[:MAX_REJECTED_EMAIL_CHARS] if isinstance(email, str) else '', 'reason': reason}


def _checked_before_lookup(settings: Mapping[str, Any], entry: Mapping[str, Any]) -> None:
    """(the email probes) What a caller who may not read the deployment's people is refused before the address is
    looked up, so the answer never tells whether it is known: an invalid address or external one (ValueError, the
    entry rejected), an invalid field (ValidationError, the request's 400)."""
    _, email_lc = normalize_email(entry.get('email'))
    person_fields(entry)
    if not may_add_person(settings, email_lc):
        raise ValueError(REASON_EXTERNAL)


def client_origin(body: Mapping[str, Any]) -> str:
    """The body's ``origin`` (default ``manual``); 400 for anything outside CLIENT_ORIGINS."""
    origin = body.get('origin', 'manual')
    if not isinstance(origin, str) or origin not in CLIENT_ORIGINS:
        raise ValidationError(f'origin must be one of: {", ".join(CLIENT_ORIGINS)}')
    return origin


def collect_people(table: Any, settings: Mapping[str, Any], body: Mapping[str, Any], *, created_by: str,
                   workspace: WorkspaceScope | None, reader: bool = True) -> Intake:
    """Resolve ``person_ids`` (404 for an unknown one) and ``people`` (created as needed, with the body's
    ``origin``), de-duplicated; in ``workspace`` when given (the people of that workspace only, judged by that
    workspace's own settings, read here once for the request's pre-checks, and again by ``upsert_person`` for each new
    person, which never trusts a caller's: the ``settings`` passed are the deployment's). ``reader`` False (anyone but
    an administrator, the email probes): each new entry is checked before its address is looked up
    (``_checked_before_lookup``), by the workspace's settings in a workspace."""
    origin = client_origin(body)
    person_ids = id_list(body.get('person_ids'), 'person_ids', PERSON_PREFIX, MAX_PEOPLE_PER_REQUEST)
    new_people = _new_people(body)
    if len(person_ids) + len(new_people) > MAX_PEOPLE_PER_REQUEST:
        raise ValidationError(f'at most {MAX_PEOPLE_PER_REQUEST} people per request')
    if person_ids and len(get_people(table, person_ids, workspace=workspace)) != len(person_ids):
        raise NotFoundError(PERSON_NOT_FOUND)
    intake = Intake(person_ids=list(person_ids))
    taken: set[str] = set()
    judged = settings if workspace is None or not new_people else scope_settings(table, workspace=workspace)
    for entry in new_people:
        try:
            if not reader:
                _checked_before_lookup(judged, entry)
            person_id, created = upsert_person(table, judged, entry, origin=origin, created_by=created_by,
                                               workspace=workspace)
        except ValueError as exc:
            intake.rejected.append(_rejected(entry, str(exc) or REASON_INVALID_EMAIL))
            continue
        intake.created += int(created)
        taken.add(normalize_email(entry.get('email'))[1])
        if person_id not in intake.person_ids:
            intake.person_ids.append(person_id)
    intake.accepted = len(taken)
    return intake
