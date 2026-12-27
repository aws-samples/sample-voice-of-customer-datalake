"""A public feedback form's daily submission cap (8.00.00, G25; docs/feedback-forms.md, "Limits").

``POST /feedback-forms/{id}/submit`` is anonymous, and each response it queues drives a model call in the processor.
Its stage throttle (api-gateway.ts, 20 rps / 40) is a rate shared by every form and every workspace, not a bound on a
form's volume: 20 a second, sustained, is about 1.7 million responses a day. So each form also counts its responses of
the UTC day, once each, in voc-aggregates (``FORMSUBMITS#{form id}#{day}`` / ``COUNT``, kept 2 days: shared/aws.py
``COUNTER_TTL``), and the response past ``MAX_SUBMISSIONS_PER_FORM_DAY`` is a 429 whose ``error`` the widget shows
(``form_daily_limit``), nothing queued and nothing kept. A form's count is its own, whichever workspace holds it (a form
id is unique across the deployment: shared/workspace_routing.py), so one busy embed never uses up another form's. No
WAF (tenet 7): one conditional write a response, pay per use.

A test response (the form's test link) and a prototype's pin are not counted: they queue no model call. A response is
counted before it is queued, so one the queue then fails to take still used one of the day's.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Final

from shared.aws import Counter, count_once

#: The most responses one form takes in a UTC day: far above a busy embed's (a form answered every 10 seconds, day
#: and night, is 8,640), far below what the shared stage throttle lets an anonymous caller send.
MAX_SUBMISSIONS_PER_FORM_DAY: Final = 10_000
#: The refusal's code and the text the widget shows.
FORM_DAILY_LIMIT: Final = 'form_daily_limit'
FORM_DAILY_LIMIT_MESSAGE: Final = 'This form has taken all the answers it can today. Please try again tomorrow.'


def submission_count_key(form_id: str, now: datetime) -> dict[str, str]:
    """The row counting ``form_id``'s responses of ``now``'s UTC day."""
    return {'pk': f'FORMSUBMITS#{form_id}#{now:%Y-%m-%d}', 'sk': 'COUNT'}


def count_submission(aggregates: Any, form_id: str, now: datetime) -> None:
    """One more response for ``form_id`` today; 429 ``form_daily_limit`` once it has taken its day's."""
    count_once(aggregates, Counter(submission_count_key(form_id, now), MAX_SUBMISSIONS_PER_FORM_DAY,
                                   FORM_DAILY_LIMIT, FORM_DAILY_LIMIT_MESSAGE), now)
