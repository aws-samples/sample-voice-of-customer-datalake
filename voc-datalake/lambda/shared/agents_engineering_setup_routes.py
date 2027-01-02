"""The engineering setup guide's progress (7.50.00; included by ``api/agents_handler.py``).

    GET /agents/engineering/setup                              -> {steps, intro, revision, updated_at, updated_by}
    PUT /agents/engineering/setup {revision, steps?, intro?}   -> the same, as saved

The guide (Agents → Setup guide, ``/agents/setup``: frontend ``pages/Agents/SetupGuide``) walks an administrator
through the deployment's engineering automations in a recommended order. What is set up is read from the deployment
itself, through the routes that already serve it (connections, GitHub Apps, sources, agents, readiness), and never
stored here; this row keeps only what a person chose: a step skipped for now or marked done (``steps``), and the
first visit's choice (``intro``: ``started`` for "Help me set up", ``skipped`` for "Skip").

One row per deployment (and, behind the projects seam, per workspace: below) in voc-agents, ``SETTINGS#engineering_setup`` / ``config``, beside the hard cap's
``SETTINGS#engineering`` (engineering/settings.py), written the same way: each change also writes a create-only
history row, ``LOG#<at>#<n>`` (D1, D4: who, when, what changed), in the same transaction, so the state and its history
never drift; since 8.00.00 (stream A3) in the setting's audit partition (shared/engineering_settings_rows.py
``history_put``, who by their sub alone: stream R3A), before it in the same partition. A PUT names the ``revision`` it was made from and changes only the steps it
names; a revision that moved since answers 409, so two administrators never overwrite each other unseen.

Administrators only, acting for themselves (403 for anyone else, a delegated credential included); 404 while the
engineering agents are off, as every ``/agents/engineering/*`` route; 503 when the table cannot be read or written.
Inside a workspace (3g3-c, behind the projects seam: shared/engineering_workspace.py), the workspace's own row,
``WS#{ws}#SETTINGS#engineering_setup`` / ``config``, read and written by its admins acting for themselves, with its
registry row in each save's transaction (shared/engineering_settings_rows.py); without one, the deployment's.

Kept in ``shared/`` because an API bundle ships ``api/<handler>.py`` and ``shared/`` only
(api/test/test_api_bundle_imports.py).
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Final

from aws_lambda_powertools.event_handler.api_gateway import Router
from botocore.exceptions import BotoCoreError, ClientError

from shared.agents_store import require_agents_table as _table
from shared.aws import cancelled_by_condition, is_conditional_check_failure
from shared.dynamo_values import text_or_none as _text
from shared.engineering_agents import require_engineering_on as _engineering_on
from shared.engineering_gate import require_engineering_admin
from shared.engineering_settings_rows import history_put, read_setting, setting_key, transact_setting
from shared.engineering_workspace import engineering_scope
from shared.exceptions import (
    ConflictError,
    ServiceUnavailableError,
    ValidationError,
)
from shared.logging import logger, tracer
from shared.project_gate import caller_from_event
from shared.request_body import json_object_body
from shared.ws_repo import WorkspaceScope

__all__ = ['app']

#: The guide's one row (voc-agents), the deployment's; a workspace's is ``setting_key('engineering_setup', 'config',
#: workspace)``.
SETUP_KEY: Final = {'pk': 'SETTINGS#engineering_setup', 'sk': 'config'}
#: The guide's steps, in the order it recommends them (frontend setupGuideRules.ts STEP_IDS, in lockstep).
STEP_IDS: Final = ('prerequisites', 'understand', 'tenets', 'triage', 'bug_fixer', 'feature_builder', 'ready')
#: What a person chose for a step: nothing yet, skipped for now, or marked done.
STEP_STATES: Final = ('pending', 'skipped', 'done')
#: The first visit's choice: not made yet, "Help me set up", or "Skip".
INTROS: Final = ('unseen', 'started', 'skipped')
#: Who a change with no caller name is recorded as (never a blank in the history).
NO_NAME: Final = 'unknown'
_MAX_NAME: Final = 128
_MAX_REVISION: Final = 1_000_000
_BODY_KEYS: Final = frozenset({'revision', 'steps', 'intro'})
CHANGED: Final = 'the setup guide changed since you opened it: read it again'
_SHAPE: Final = ('the body is {revision: <the revision read>, steps?: {<step>: pending | skipped | done}, '
                 'intro?: started | skipped}')

app = Router()


def _blank() -> dict[str, Any]:
    return {'steps': dict.fromkeys(STEP_IDS, 'pending'), 'intro': 'unseen', 'revision': 0,
            'updated_at': None, 'updated_by': None}


def setup_view(item: Mapping[str, Any] | None) -> dict[str, Any]:
    """The stored row as the guide reads it: every step (an unknown or missing one as ``pending``), the intro and the
    revision; a deployment that never saved one reads as nothing chosen at revision 0."""
    view = _blank()
    if not item:
        return view
    stored = item.get('steps')
    if isinstance(stored, Mapping):
        for step in STEP_IDS:
            state = stored.get(step)
            if state in STEP_STATES:
                view['steps'][step] = state
    intro = item.get('intro')
    view['intro'] = intro if intro in INTROS else 'unseen'
    revision = item.get('revision')   # (a Decimal as DynamoDB answers it)
    number = revision if isinstance(revision, int | Decimal) and not isinstance(revision, bool) else None
    view['revision'] = int(number) if number is not None and number == int(number) and number >= 0 else 0
    view['updated_at'] = _text(item.get('updated_at'))
    view['updated_by'] = _text(item.get('updated_by'))
    return view


def setup_change(body: Mapping[str, Any]) -> tuple[int, dict[str, str], str | None]:
    """A PUT's body as ``(revision, steps, intro)``: the revision it was made from, the steps it changes (each a known
    step and state) and the intro it sets (None: unchanged). A body that changes nothing is refused."""
    if not set(body) <= _BODY_KEYS or 'revision' not in body:
        raise ValidationError(_SHAPE)
    revision = body['revision']
    if isinstance(revision, bool) or not isinstance(revision, int) or not 0 <= revision < _MAX_REVISION:
        raise ValidationError('revision is the whole number the guide read (0 for a guide never saved)')
    steps = body.get('steps', {})
    if not isinstance(steps, Mapping):
        raise ValidationError(_SHAPE)
    unknown = sorted(str(step) for step in steps if step not in STEP_IDS)
    if unknown:
        raise ValidationError(f'steps are {", ".join(STEP_IDS)}: not {", ".join(unknown)}')
    if any(state not in STEP_STATES for state in steps.values()):
        raise ValidationError(f'a step is {" | ".join(STEP_STATES)}')
    intro = body.get('intro')
    if intro is not None and intro not in INTROS[1:]:
        raise ValidationError('intro is started or skipped')
    if not steps and intro is None:
        raise ValidationError('name the steps to change or the intro to set')
    return revision, {str(step): str(state) for step, state in steps.items()}, intro


def read_setup(table: Any, *, workspace: WorkspaceScope | None = None) -> dict[str, Any]:
    """The guide's state as last saved (consistent: a change shows at once); ``workspace``: its own row."""
    return setup_view(read_setting(table, 'engineering_setup', SETUP_KEY['sk'], workspace))


def save_setup(table: Any, *, revision: int, steps: Mapping[str, str], intro: str | None, by: str, by_sub: str,
               at: datetime, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """Apply a change made from ``revision`` with its history row, in one transaction; the state as saved. Raises
    ConflictError when the stored revision is no longer ``revision``. ``by``: the name the guide's row shows;
    ``by_sub``: the caller's sub, the history row's who (an audit row: never a name, stream R3A). ``workspace``: its
    own row."""
    current = read_setup(table, workspace=workspace)
    if current['revision'] != revision:
        raise ConflictError(CHANGED)
    when = at.astimezone(UTC).isoformat()
    name = ''.join(char for char in by if char.isprintable())[:_MAX_NAME] or NO_NAME
    merged = {**current['steps'], **steps}
    saved_intro = intro or current['intro']
    following = revision + 1
    condition: dict[str, Any] = ({'ConditionExpression': 'attribute_not_exists(pk)'} if revision == 0
                 else {'ConditionExpression': 'revision = :expected', 'ExpressionAttributeValues': {':expected': revision}})
    values = {':steps': merged, ':intro': saved_intro, ':revision': following, ':at': when, ':by': name,
              **condition.get('ExpressionAttributeValues', {})}
    change: dict[str, Any] = {'steps': dict(steps)} if steps else {}
    if intro is not None:
        change['intro'] = intro
    key = setting_key('engineering_setup', SETUP_KEY['sk'], workspace)
    try:
        transact_setting(table, [
            {'Update': {'Key': key,
                        'UpdateExpression': ('SET steps = :steps, intro = :intro, revision = :revision, '
                                             'updated_at = :at, updated_by = :by'),
                        'ConditionExpression': condition['ConditionExpression'],
                        'ExpressionAttributeValues': values}},
            history_put('engineering_setup', workspace, when, {**change, 'revision': following, 'at': when},
                        by_sub=by_sub),
        ], which='engineering_setup', workspace=workspace, at=when)
    except ClientError as exc:
        if is_conditional_check_failure(exc) or cancelled_by_condition(exc):
            raise ConflictError(CHANGED) from None
        raise
    return {'steps': merged, 'intro': saved_intro, 'revision': following, 'updated_at': when, 'updated_by': name}


@app.get('/agents/engineering/setup')
@tracer.capture_method
def get_engineering_setup():
    """The setup guide's progress (module doc); administrators of the request's scope acting for themselves, 404
    while the module is off."""
    event = app.current_event.raw_event
    _engineering_on()
    # Gated as every /agents/engineering/* route (8.00.00 review: the 409 once the deployment's moved into
    # default), then its store scope.
    require_engineering_admin(event)
    _context, workspace = engineering_scope(event, fresh=False)
    try:
        return read_setup(_table(), workspace=workspace)
    except (ClientError, BotoCoreError) as exc:
        logger.exception('engineering: the setup guide could not be read')
        raise ServiceUnavailableError('the setup guide could not be read: retry') from exc


@app.put('/agents/engineering/setup')
@tracer.capture_method
def put_engineering_setup():
    """``{revision, steps?, intro?}``: an administrator acting for themselves records steps skipped or done, or the
    first visit's choice, saved with its history row; 409 when the guide changed since the revision read."""
    event = app.current_event.raw_event
    _engineering_on()
    # Gated as every /agents/engineering/* route (8.00.00 review: the 409 once the deployment's moved into
    # default), then its store scope.
    require_engineering_admin(event)
    _context, workspace = engineering_scope(event, fresh=True)
    caller = caller_from_event(event)
    revision, steps, intro = setup_change(json_object_body(app))
    try:
        saved = save_setup(_table(), revision=revision, steps=steps, intro=intro,
                           by=caller.username or caller.subject, by_sub=caller.subject, at=datetime.now(UTC),
                           workspace=workspace)
    except (ClientError, BotoCoreError) as exc:
        logger.exception('engineering: the setup guide could not be saved')
        raise ServiceUnavailableError('the setup guide could not be saved: retry') from exc
    logger.info('engineering: setup guide saved', extra={'revision': saved['revision'], 'steps': sorted(steps),
                                                         'intro': intro})
    return saved
