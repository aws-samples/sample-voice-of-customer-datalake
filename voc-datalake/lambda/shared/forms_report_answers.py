"""The answers a form report's AI summary reads (8.00.00, the PR #606 review: auth-10 #1; docs/feedback-forms.md
"The AI summary").

Before 8.00.00 the browser sent the answer texts with the request, and the summary stored as the form's report was
built from whatever text it posted. Now the client sends only the form and the view's filters: the settings assist
worker re-reads the form's STORED responses through the forms API (``GET /feedback-forms/{id}/responses``, the code
path that already applies the caller's category and source access and the workspace's membership), invoked as the
person who started the summary (``reader_claims``: their sub, groups and email from the start's token, never the
request's body), in the job's workspace. Only real responses are read (``include_test=false``), newest first, under
the view's filters (``from``, ``to``, ``language``, ``ending``, ``hidden.<id>``), and each one's free-text answers
are joined in the form's order, as the Report's own reader did: an open text that asks for an email or a phone number
is a contact detail and never read. The first ``MAX_ANSWERS`` answers within ``MAX_TOTAL_CHARS`` are summarized.

The claims are kept in the job row's config only while the job runs (the worker forgets its config when it ends).
"""
from __future__ import annotations

import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from shared import mcp_delegate
from shared.exceptions import ServiceError
from shared.forms_v2 import HIDDEN_PREFIX, MAX_OPEN_TEXT_CHARS, OPEN_TEXT, definition_of
from shared.forms_v2_report_ai import MAX_ANSWERS, MAX_TOTAL_CHARS
from shared.mcp_delegate import DomainCall, DomainResult
from shared.project_access import ACTING_SUBJECT_CLAIM, claims_from_event
from shared.ws_repo import WorkspaceScope

__all__ = ['READER_CLAIMS_KEY', 'read_answers', 'reader_claims']

#: The forms API's function name on the settings API (and its assist twin): the read is delegated to it.
FORMS_FUNCTION_ENV: Final = 'FEEDBACK_FORM_FUNCTION'
#: Where the job's config holds the starter's claims while it runs.
READER_CLAIMS_KEY: Final = 'reader_claims'
#: The claims the read carries, from the start's token alone (shared/mcp_delegate.py's set, and a delegated caller's
#: acting subject, so a delegated start stays delegated).
_READER_CLAIM_NAMES: Final = ('sub', 'cognito:groups', 'email', ACTING_SUBJECT_CLAIM)
#: The view's filters the responses route reads (``_view_filters``); the others (``days``) are only recorded.
_FORWARDED_FILTERS: Final = frozenset({'from', 'to', 'language', 'ending'})
PAGE: Final = 100
#: At most this many pages of responses are read (the newest 1,000): enough for 300 answers with text.
MAX_PAGES: Final = 10
#: One response's joined answers, at most (the request's own bound, shared/forms_v2_report_ai.py ``_answers``).
ANSWER_CHARS: Final = MAX_OPEN_TEXT_CHARS * 2

Call = Callable[..., DomainResult]


def reader_claims(event: Mapping[str, Any]) -> dict[str, str]:
    """The start's caller as the delegated read will carry them: the named claims of its token that are text."""
    claims = claims_from_event(event)
    return {name: claims[name] for name in _READER_CLAIM_NAMES if isinstance(claims.get(name), str)}


def _summary_questions(definition: Mapping[str, Any]) -> list[str]:
    """The ids of the form's free-text questions in its order: an open text that is long or asks for plain text."""
    questions = definition.get('questions')
    return [str(q['id']) for q in questions if isinstance(q, Mapping) and q.get('type') == OPEN_TEXT and q.get('id')
            and (q.get('long') is True or q.get('input_type', 'text') == 'text')] if isinstance(questions, list) else []


#: The forms API's refusals of the starter's read: the form is gone, or no longer the starter's to read.
REFUSED_STATUSES: Final = frozenset({403, 404})
READ_FAILED: Final = "The form's answers could not be read just now: try again in a few minutes"


def _answer(response: Mapping[str, Any], question_ids: Sequence[str]) -> dict[str, str] | None:
    raw = response.get('answers')
    answers: Mapping[str, Any] = raw if isinstance(raw, Mapping) else {}
    texts = [value for qid in question_ids if isinstance(value := answers.get(qid), str) and value.strip()]
    text = '\n'.join(texts)[:ANSWER_CHARS].strip()
    response_id = response.get('response_id')
    return {'response_id': response_id, 'text': text} if text and isinstance(response_id, str) else None


def _query(filters: Mapping[str, str]) -> dict[str, str]:
    forwarded = {key: value for key, value in filters.items()
                 if key in _FORWARDED_FILTERS or key.startswith(HIDDEN_PREFIX)}
    return {**forwarded, 'include_test': 'false', 'limit': str(PAGE)}


@dataclass(frozen=True)
class ReadAnswers:
    """What the read found: the answers to summarize (newest first), and the newest response read."""
    answers: list[dict[str, str]]
    last_response_at: str | None


def _within_limits(answers: list[dict[str, str]]) -> list[dict[str, str]]:
    kept: list[dict[str, str]] = []
    total = 0
    for answer in answers[:MAX_ANSWERS]:
        total += len(answer['text'])
        if total > MAX_TOTAL_CHARS:
            break
        kept.append(answer)
    return kept


def read_answers(form_id: str, form: Mapping[str, Any], filters: Mapping[str, str], claims: Mapping[str, str],
                 scope: WorkspaceScope | None, call: Call | None = None) -> ReadAnswers | None:
    """The form's stored answers the starter may see under the view's ``filters`` (the module docstring), each response
    once (8.00.00 review: a response stored between two page reads shifts the route's offsets, and a repeated id
    failed the whole job); None when the forms API refused the read (403 or 404: the form gone, or the starter's
    access to it). Any other failed answer raises ``ServiceError`` (a "try again", never "the form was deleted"), and
    a transport fault raises (shared/mcp_delegate.py ``DelegationUnavailable``), so the job fails."""
    question_ids = _summary_questions(definition_of(form))
    function_name = os.environ.get(FORMS_FUNCTION_ENV, '')
    answers: list[dict[str, str]] = []
    seen: set[str] = set()
    newest: str | None = None
    cursor: str | None = None
    domain = call or mcp_delegate.call_domain  # read at call time (a stand-in swapped there is seen)
    for _page in range(MAX_PAGES):
        query = {**_query(filters), **({'cursor': cursor} if cursor else {})}
        result = domain(DomainCall(function_name, 'GET', f'/feedback-forms/{form_id}/responses',
                                   path_parameters={'form_id': form_id}, query=query),
                        claims=claims, workspace=None if scope is None else scope.ws)
        if result.status_code in REFUSED_STATUSES:
            return None
        if not result.ok or not isinstance(result.payload, Mapping):
            raise ServiceError(READ_FAILED)
        responses = result.payload.get('responses')
        for response in responses if isinstance(responses, list) else []:
            if not isinstance(response, Mapping):
                continue
            created = response.get('created_at')
            if isinstance(created, str) and created and (newest is None or created > newest):
                newest = created
            if (answer := _answer(response, question_ids)) is not None and answer['response_id'] not in seen:
                seen.add(answer['response_id'])
                answers.append(answer)
        next_cursor = result.payload.get('next_cursor')
        if not isinstance(next_cursor, str) or not next_cursor or len(answers) >= MAX_ANSWERS:
            break
        cursor = next_cursor
    return ReadAnswers(_within_limits(answers), newest)
