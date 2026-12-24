"""The four engagement writes besides Promote, each refused from a workspace other than default before the flip, as
one test function each (7.240.00's follow-up, the evaluator's note: the registry takes one entry per test function, and
test_shared_until_switched.py's parametrized function is registered by its ``[promote]`` case). Each names its own
request and runs that function's body with it: the one 400, and nothing written. Each request is also checked to be
one of that function's ``ENGAGEMENT_WRITES``, so the two cannot drift apart."""
from __future__ import annotations

from test_shared_until_switched import ENGAGEMENT_WRITES
from test_shared_until_switched import (
    test_each_engagement_write_is_refused_from_a_workspace_other_than_default as _refused_writing_nothing,
)


def _refused(lambda_context, method: str, path: str, body: object) -> None:
    assert (method, path, body) in ENGAGEMENT_WRITES
    _refused_writing_nothing(lambda_context, method, path, body, switch=False)


def test_a_new_list_is_refused_from_a_workspace_other_than_default(lambda_context):
    _refused(lambda_context, 'POST', '/participants/lists', {'name': 'Beta testers'})


def test_adding_a_lists_members_is_refused_from_a_workspace_other_than_default(lambda_context):
    _refused(lambda_context, 'POST', '/participants/lists/lst_0123456789abcdef/members', {'emails': ['pat@example.com']})


def test_a_new_person_is_refused_from_a_workspace_other_than_default(lambda_context):
    _refused(lambda_context, 'POST', '/participants/people', {'email': 'pat@example.com'})


def test_linking_a_projects_participants_is_refused_from_a_workspace_other_than_default(lambda_context):
    _refused(lambda_context, 'POST', '/participants/projects/p1', {'emails': ['pat@example.com']})
