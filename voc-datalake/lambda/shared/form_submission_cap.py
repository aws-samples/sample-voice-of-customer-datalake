"""A public feedback form's daily submission cap (8.00.00, G25; docs/feedback-forms.md, "Each form's own daily cap").

``POST /feedback-forms/{id}/submit`` is anonymous, and each response it queues drives a model call in the processor.
Its stage throttle (api-gateway.ts, 20 rps / 40) is a rate shared by every form and every workspace, not a bound on a
form's volume: 20 a second, sustained, is about 1.7 million responses a day. So each form also counts its responses of
the UTC day, once each, in voc-aggregates (``FORMSUBMITS#{form id}#{day}`` / ``COUNT``, kept 2 days: shared/aws.py
``COUNTER_TTL``), and the response past the form's limit is a 429 whose ``error`` the widget shows
(``form_daily_limit``), nothing queued and nothing kept. A form's count is its own, whichever workspace holds it (a form
id is unique across the deployment: shared/workspace_routing.py), so one busy embed never uses up another form's. No
WAF (tenet 7): one conditional write a response, pay per use.

The limit is ``DEFAULT_DAILY_LIMIT`` (10,000) unless an admin raised it for the form (``POST …/daily-limit``, the
admins of the form's workspace, else the deployment's, acting as themselves): then the form row holds
``daily_response_limit``, a whole number from the default to ``HIGHEST_DAILY_LIMIT`` (100,000), with who set it and
when. A stored value outside that range (never written by the route) reads as the default, so a malformed row never
raises the cap.

A test response (the form's test link) and a prototype's pin are not counted: they queue no model call. A response is
counted before it is queued, so one the queue then fails to take still used one of the day's.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal
from typing import Any, Final

from shared.aws import Counter, count_once
from shared.dynamo_values import is_whole
from shared.exceptions import ValidationError

#: The most responses one form takes in a UTC day unless an admin raised it: far above a busy embed's (a form answered
#: every 10 seconds, day and night, is 8,640), far below what the shared stage throttle lets an anonymous caller send.
DEFAULT_DAILY_LIMIT: Final = 10_000
#: The most an admin may raise one form's limit to: a form answered more than once a second all day (1.16 a second),
#: still about a seventeenth of what the shared stage throttle lets through, each response one model call.
HIGHEST_DAILY_LIMIT: Final = 100_000
#: The form row's attributes: the raised limit, and who raised it when (absent while the form keeps the default).
LIMIT_ATTRIBUTE: Final = 'daily_response_limit'
SET_BY_ATTRIBUTE: Final = 'daily_response_limit_set_by'
SET_AT_ATTRIBUTE: Final = 'daily_response_limit_set_at'
#: The refusal's code and the text the widget shows.
FORM_DAILY_LIMIT: Final = 'form_daily_limit'
FORM_DAILY_LIMIT_MESSAGE: Final = 'This form has taken all the answers it can today. Please try again tomorrow.'
#: A request's limit out of range (``validated_daily_limit``).
LIMIT_OUT_OF_RANGE: Final = 'daily_limit_out_of_range'


def submission_count_key(form_id: str, now: datetime) -> dict[str, str]:
    """The row counting ``form_id``'s responses of ``now``'s UTC day."""
    return {'pk': f'FORMSUBMITS#{form_id}#{now:%Y-%m-%d}', 'sk': 'COUNT'}


def _in_range(value: int) -> bool:
    return DEFAULT_DAILY_LIMIT <= value <= HIGHEST_DAILY_LIMIT


def daily_limit_of(form: Mapping[str, Any]) -> int:
    """The most responses ``form`` takes in a day: its raised ``daily_response_limit`` when it holds a whole number
    from the default to the highest (DynamoDB hands it back as a Decimal), else the default."""
    stored = form.get(LIMIT_ATTRIBUTE)
    if isinstance(stored, Decimal) and stored == stored.to_integral_value():
        stored = int(stored)
    return stored if is_whole(stored) and _in_range(stored) else DEFAULT_DAILY_LIMIT


def daily_limit_view(form: Mapping[str, Any]) -> dict[str, Any]:
    """The form's limit as the signed-in form routes show it: ``{limit, default, highest, raised}``, and who raised it
    when (``set_by``, ``set_at``) once an admin did. Never in the public widget config."""
    limit = daily_limit_of(form)
    view: dict[str, Any] = {'limit': limit, 'default': DEFAULT_DAILY_LIMIT, 'highest': HIGHEST_DAILY_LIMIT,
                            'raised': limit != DEFAULT_DAILY_LIMIT}
    if view['raised']:
        for name, attribute in (('set_by', SET_BY_ATTRIBUTE), ('set_at', SET_AT_ATTRIBUTE)):
            if isinstance(form.get(attribute), str):
                view[name] = form[attribute]
    return view


def validated_daily_limit(body: Mapping[str, Any]) -> int | None:
    """The limit a ``POST …/daily-limit`` body asks for: a whole number from the default to the highest, or None (the
    form goes back to the default). Anything else, or no ``daily_limit`` at all, is a 400 naming the range."""
    if 'daily_limit' not in body:
        raise ValidationError('daily_limit is required: a whole number, or null for the default',
                              code=LIMIT_OUT_OF_RANGE)
    value = body['daily_limit']
    if value is None:
        return None
    if not is_whole(value) or not _in_range(value):
        raise ValidationError(f'daily_limit must be a whole number from {DEFAULT_DAILY_LIMIT} to {HIGHEST_DAILY_LIMIT}, '
                              'or null for the default', code=LIMIT_OUT_OF_RANGE)
    return value


def limit_update(limit: int | None, actor: str, now_iso: str) -> dict[str, Any]:
    """The UpdateItem arguments (without the key) that store ``limit`` on a form row, or remove it (``None``: back to
    the default), with who and when; conditional on the form being there. ``updated_at`` / ``updated_by`` move as the
    test link's do; ``write_count`` does not, so an editor's open draft stays saveable."""
    names = {'#limit': LIMIT_ATTRIBUTE, '#by': SET_BY_ATTRIBUTE, '#at': SET_AT_ATTRIBUTE}
    values: dict[str, Any] = {':now': now_iso, ':actor': actor}
    if limit is None:
        expression = 'SET updated_at = :now, updated_by = :actor REMOVE #limit, #by, #at'
    else:
        values[':limit'] = limit
        expression = 'SET #limit = :limit, #by = :actor, #at = :now, updated_at = :now, updated_by = :actor'
    return {'UpdateExpression': expression, 'ConditionExpression': 'attribute_exists(sk)',
            'ExpressionAttributeNames': names, 'ExpressionAttributeValues': values, 'ReturnValues': 'ALL_NEW'}


def count_submission(aggregates: Any, form: Mapping[str, Any], form_id: str, now: datetime) -> None:
    """One more response for ``form_id`` today; 429 ``form_daily_limit`` once it has taken its day's
    (``daily_limit_of(form)``)."""
    count_once(aggregates, Counter(submission_count_key(form_id, now), daily_limit_of(form),
                                   FORM_DAILY_LIMIT, FORM_DAILY_LIMIT_MESSAGE), now)
