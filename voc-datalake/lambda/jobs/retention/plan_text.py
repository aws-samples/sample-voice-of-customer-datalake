"""voc-retention: an erasure by email takes the address out of plan mode's plans' text (8.00.00, G90; TENETS.md D5).

A plan (voc-agents, shared/plans_store.py) keeps what its approver asked for and what it did as text: its ``META``'s
``goal``, its approved document (``plan_json``: the goal and every step's title and arguments) and its ``summary``;
each ``STEP#`` row's ``title``, ``outputs`` and ``error``; each journal event's (``EVT#``) ``summary``. Any of them can
quote a person's address (a goal naming who to invite, a step's output quoting a review). The plan is the team's
history, so it stays: the address itself is taken out of each of these fields (shared/erasure_redact.py: the literal,
case-insensitive, becomes ``[removed]``; the text around it stays; ``plan_json`` read as JSON, its values rewritten,
never its keys, and written back canonical), each cut to its field's limit. ``fingerprint`` is kept: it records what
the approver approved, and nothing reads it against ``plan_json`` again. A step's waiting or accepted write
(``pending_json``, ``approved_pending_json``) is not rewritten: its approval is pinned to its fingerprint, so a
rewrite would turn the approver's card into one they never saw (a plan whose approver went never runs it:
agents/plan_identity.py ``require_approver``). Since 8.00.00 (review retention-04 #2) a step still waiting on a write
that names the address is declined instead (plan_steps.py), so no other approver can approve it.

Each row is one UpdateItem of the fields that held the address, conditioned on each still being the value read (a row
changed meanwhile is read again, at most ``MAX_TRIES`` times, then the job fails, ``RowKeptChanging``: a rerun
finishes, every write is idempotent). A row changed counts once in ``free_text_redacted``.

Which plans (plan_approvers.py): the person's own (their listings, live and hidden, the deployment's job), every plan
a workspace's agents registry lists (each workspace the job walks) and (8.00.00) every plan the deployment's plans
registry lists (the deployment's job). One approved before that registry is reached once the layout backfill listed it
(layout_backfills.py ``deployment_plans``); the walk never Scans.

Load: one Query of the plan's partition (its rows' keys and these fields), paged to its end in the same step (a plan
holds at most ``PLAN_LIMITS['steps']`` steps and the journal of one run, which ends within 24 hours), and one
UpdateItem per row that holds the address.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, Final

from jobs.retention import plan_steps, workspaces
from jobs.retention.deidentify import MAX_TRIES, RowKeptChanging
from shared import plans_store
from shared.agents_store import META_SK
from shared.aws import update_unless_condition_fails
from shared.erasure_redact import LiteralRedactor
from shared.ingest_tables import table_view
from shared.plan_canonical import canonical_json
from shared.plan_schema import FIELD_LIMITS
from shared.project_walk import merged, query_page, sort_key
from shared.retention import FREE_TEXT_COUNTER
from shared.scoped_query import SK_EQUALS

__all__ = ['redact_plan']

#: The approved document's field, rewritten as JSON (its values, never its keys).
PLAN_JSON: Final = 'plan_json'
#: Each row kind's text fields and the limit each is cut to (None: not cut).
TEXT_FIELDS: Final[Mapping[str, Mapping[str, int | None]]] = {
    META_SK: {'goal': FIELD_LIMITS['goalChars'], PLAN_JSON: None, 'summary': plans_store.MAX_SUMMARY_CHARS},
    plans_store.STEP_SK_PREFIX: {'title': FIELD_LIMITS['titleChars'], 'outputs': plans_store.MAX_STORED_OUTPUT_CHARS,
                                 'error': plans_store.MAX_ERROR_CHARS},
    plans_store.EVENT_SK_PREFIX: {'summary': plans_store.MAX_EVENT_SUMMARY_CHARS},
}
#: The rows one Query page reads of a plan's partition.
PLAN_ROWS_PAGE: Final = 100
_READ_FIELDS: Final = ('pk', 'sk', *sorted({name for fields in TEXT_FIELDS.values() for name in fields}),
                       *plan_steps.READ_FIELDS)
_READ: Final = {'ProjectionExpression': ', '.join(f'#f{index}' for index in range(len(_READ_FIELDS))),
                'ExpressionAttributeNames': {f'#f{index}': name for index, name in enumerate(_READ_FIELDS)}}


def redact_plan(run: dict[str, Any], agents: Any, plan: plans_store.PlanRef, text: LiteralRedactor | None,
                started: Callable[[], None]) -> None:
    """Every row of the plan whose text holds the erased address, rewritten without it (the module docstring); nothing
    without an address to erase."""
    if text is None or not text.active:
        return
    # The deployment's view over voc-agents itself: a plan's rows are at ``PLAN#{id}`` (the deployment's, and a
    # workspace's approved before 8.00.00) or in its workspace's layer (``WS#{ws}#PLAN#{id}``, review cdk-08 #2); the
    # caller hands where (shared/plans_store.py ``at_of`` its META, read and checked first).
    view = table_view(None, agents)
    partition = plans_store.at(plan).pk
    at: dict[str, Any] | None = None
    while True:
        rows, at = query_page(view, partition, at, ConsistentRead=True, Limit=PLAN_ROWS_PAGE, **_READ)
        for row in rows:
            if _redact_row(view, row, text, started):
                workspaces.count(run, FREE_TEXT_COUNTER)
            # After its text (that update is conditioned on the text fields, this one on the waiting write): a step
            # waiting on a write that names the address is declined (plan_steps.py, review retention-04 #2).
            plan_steps.decline_if_erased(run, view, agents, plan, row, text, started)
        if at is None:
            return


def _fields_of(sort_key_value: str) -> Mapping[str, int | None]:
    """The text fields of a row of this sort key (none for a row of another kind)."""
    if sort_key_value == META_SK:
        return TEXT_FIELDS[META_SK]
    for prefix in (plans_store.STEP_SK_PREFIX, plans_store.EVENT_SK_PREFIX):
        if sort_key_value.startswith(prefix):
            return TEXT_FIELDS[prefix]
    return {}


def _redact_row(view: Any, row: Mapping[str, Any], text: LiteralRedactor, started: Callable[[], None]) -> bool:
    """The row's fields that hold the address rewritten while each is still the value read (read again when one
    changed, at most ``MAX_TRIES`` times); whether it was rewritten (False: it holds no address, or is gone)."""
    key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
    fields = _fields_of(key['sk'])
    current: Mapping[str, Any] = row
    for _try in range(MAX_TRIES):
        changes = _changes(current, fields, text)
        if not changes:
            return False
        started()
        if _rewritten(view, key, current, changes):
            return True
        rows, _ = query_page(view, key['pk'], None, ConsistentRead=True,
                             **merged(sort_key(SK_EQUALS, {':sk': key['sk']}), _READ))
        if not rows:
            return False
        current = rows[0]
    if any(text.holds(_value(current, name)) for name in fields):
        raise RowKeptChanging('A plan row kept changing while an address was being erased from it')
    return False


def _value(row: Mapping[str, Any], name: str) -> object:
    """A field as the redactor reads it: ``plan_json`` parsed (its text when it is not JSON)."""
    value = row.get(name)
    if name == PLAN_JSON and isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


def _changes(row: Mapping[str, Any], fields: Mapping[str, int | None], text: LiteralRedactor) -> dict[str, Any]:
    """Each field of ``row`` that holds the address, with its new value (``plan_json`` re-encoded canonical)."""
    changes: dict[str, Any] = {}
    for name, limit in fields.items():
        value = _value(row, name)
        new = text.redacted(value, limit)
        if new is None:
            continue
        changes[name] = canonical_json(new) if name == PLAN_JSON and not isinstance(value, str) else new
    return changes


def _rewritten(view: Any, key: dict[str, str], row: Mapping[str, Any], changes: Mapping[str, Any]) -> bool:
    """SET each changed field while it is still the value read; False when one changed or the row went meanwhile."""
    names = {f'#f{index}': name for index, name in enumerate(changes)}
    values: dict[str, Any] = {}
    sets, conditions = [], []
    for index, name in enumerate(changes):
        values[f':n{index}'], values[f':r{index}'] = changes[name], row[name]
        sets.append(f'#f{index} = :n{index}')
        conditions.append(f'#f{index} = :r{index}')
    return update_unless_condition_fails(view, key, UpdateExpression='SET ' + ', '.join(sets),
                                         ConditionExpression=' AND '.join(conditions),
                                         ExpressionAttributeNames=names, ExpressionAttributeValues=values)
