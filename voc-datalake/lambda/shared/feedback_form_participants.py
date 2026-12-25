"""Attribute a feedback-form answer to the participant ask it came from (docs/participants.md).

An ask's form link opens the widget page with ``?r=<response token>``; the page posts
it back as ``participant_token`` with the answer. When the token resolves
(``TOKEN#{sha256}`` / ``RESPONSE`` in voc-participants) the submission carries
``metadata.participant = {person_id, ask_id, project_id?}`` and, once it is queued, the
recipient is marked ``responded`` (counted once on the ask). The form's scope decides which tokens count (8.00.00): a
deployment form attributes the deployment's tokens only, a workspace's form only the tokens naming that workspace
(``token_workspace``), its recipient read in that workspace. A token whose recipient row is gone (its ask deleted)
attributes nothing, read on the recipient row (``live_response``). An unknown token, a
missing table (``PARTICIPANTS_TABLE`` unset: the feature is off) or a failed read are
all ignored silently: an attribution never blocks an answer.

Called by the public submit route of ``api/feedback_form_handler.py``; it needs
GetItem + UpdateItem on the participants table and nothing else (the token's row and its recipient's: two GetItems).
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from functools import lru_cache
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from shared.aws import get_dynamodb_resource
from shared.logging import logger
from shared.participants_asks import RESPONSE_SK, live_response, mark_responded, resolve_token, token_workspace
from shared.ws_repo import WorkspaceScope

ATTRIBUTION_FIELD = 'participant_token'


@lru_cache(maxsize=4)
def _table(name: str) -> Any:
    return get_dynamodb_resource().Table(name)


def _participants_table() -> Any | None:
    name = os.environ.get('PARTICIPANTS_TABLE', '')
    return _table(name) if name else None


def resolve_participant(body: Mapping[str, Any]) -> dict[str, str] | None:
    """``resolve_form_participant`` for a deployment form (the forms API's call until it passes the form's scope)."""
    # deployment: the forms API calls this for a deployment form only.
    return resolve_form_participant(body, workspace=None)


def record_response(ref: Mapping[str, str] | None) -> None:
    """``record_form_response`` for a deployment form."""
    # deployment: the forms API calls this for a deployment form only.
    record_form_response(ref, workspace=None)


def resolve_form_participant(body: Mapping[str, Any], *, workspace: WorkspaceScope | None) -> dict[str, str] | None:
    """``{person_id, ask_id, project_id?}`` for the body's ``participant_token`` when it is a token of the form's scope
    (``workspace``: the workspace a workspace form's lookup row names, None for a deployment form), else None."""
    token = body.get(ATTRIBUTION_FIELD)
    table = _participants_table() if token else None
    if table is None:
        return None
    try:
        row = resolve_token(table, token, RESPONSE_SK)
        if row is None or not isinstance(row.get('ask_id'), str) or not _of_scope(row, workspace):
            return None
        if not live_response(table, row, workspace=workspace):
            return None
    except (ClientError, BotoCoreError):
        logger.exception('Participant token could not be read; the answer is kept unattributed')
        return None
    ref = {'person_id': str(row['person_id']), 'ask_id': str(row['ask_id'])}
    if isinstance(row.get('project_id'), str):
        ref['project_id'] = row['project_id']
    return ref


def _of_scope(row: Mapping[str, Any], workspace: WorkspaceScope | None) -> bool:
    """Whether a token row is the form's scope's: the workspace it names (7.480.00) is the form's, or both are the
    deployment's. A row whose workspace field names no workspace is no one's."""
    try:
        return token_workspace(row) == workspace
    except ValueError:
        return False


def record_form_response(ref: Mapping[str, str] | None, *, workspace: WorkspaceScope | None) -> None:
    """Mark the recipient ``responded`` (once) in the form's scope (``resolve_form_participant``'s); a failure is
    logged, never raised."""
    if not ref:
        return
    table = _participants_table()
    if table is None:
        return
    try:
        if mark_responded(table, ref['ask_id'], ref['person_id'], workspace=workspace):
            logger.info('Participant responded', extra={'ask_id': ref['ask_id'], 'person_id': ref['person_id']})
    except (ClientError, BotoCoreError):
        logger.exception('Participant response could not be recorded')
