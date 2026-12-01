"""`POST /agents/engineering/knowledge/<connection>/<package>/versions/<version>/reject {reason}` (the owner's 08:48):
an administrator rejects a knowledge-pack draft with a reason; the version shows rejected with who and why, can no
longer be approved, and anyone else is refused."""
from __future__ import annotations

from typing import Any

import pytest
from agents_handler_fixtures import USER
from agents_handler_fixtures import call as _call
from test_agents_engineering_knowledge import CONN, DELEGATED_ADMIN, World, _draft_pack, world

__all__ = ['world']   # (the fixture, taken from the knowledge routes' tests)

REJECT = f'/agents/engineering/knowledge/{CONN}/=2E/versions/1/reject'
REASON = 'The conventions document misreads the indent rule.'


def test_an_administrator_rejects_a_draft_and_it_shows_rejected_with_who_and_why(lambda_context: Any,
                                                                                 world: World) -> None:
    _draft_pack(world)
    status, answer = _call(lambda_context, 'POST', REJECT, body={'reason': REASON})
    assert status == 200
    version = answer['version']
    assert (version['status'], version['rejected_by'], version['rejected_reason']) == ('rejected', 'admin-sub', REASON)
    status, read = _call(lambda_context, 'GET', f'/agents/engineering/knowledge/{CONN}/=2E/versions/1')
    assert (status, read['version']['status'], read['version']['rejected_reason']) == (200, 'rejected', REASON)
    status, overview = _call(lambda_context, 'GET', f'/agents/engineering/knowledge/{CONN}')
    assert overview['packages'][0]['versions'][0]['status'] == 'rejected'


def test_a_rejected_version_is_refused_approval_with_a_409(lambda_context: Any, world: World) -> None:
    _draft_pack(world)
    _call(lambda_context, 'POST', REJECT, body={'reason': REASON})
    status, _ = _call(lambda_context, 'POST', f'/agents/engineering/knowledge/{CONN}/=2E/versions/1/approve', body={})
    assert status == 409
    assert _call(lambda_context, 'POST', REJECT, body={'reason': REASON})[0] == 409   # (only a draft is rejected)


@pytest.mark.parametrize('body', [{}, {'reason': ''}, {'reason': '   '}, {'reason': 'x' * 501}, {'reason': 3},
                                  {'reason': REASON, 'more': 1}])
def test_a_rejection_says_why_in_bounded_text_and_nothing_else(lambda_context: Any, world: World,
                                                               body: dict[str, Any]) -> None:
    _draft_pack(world)
    assert _call(lambda_context, 'POST', REJECT, body=body)[0] == 400
    assert world.packs.version('default', CONN, '.', 1).status == 'draft'


@pytest.mark.parametrize('claims', [USER, DELEGATED_ADMIN])
def test_only_an_administrator_acting_for_themselves_rejects(lambda_context: Any, world: World,
                                                             claims: dict[str, str]) -> None:
    _draft_pack(world)
    assert _call(lambda_context, 'POST', REJECT, body={'reason': REASON}, claims=claims)[0] == 403
    assert world.packs.version('default', CONN, '.', 1).status == 'draft'


def test_an_unknown_version_is_404(lambda_context: Any, world: World) -> None:
    del world
    assert _call(lambda_context, 'POST', REJECT, body={'reason': REASON})[0] == 404


def test_a_reasons_runs_of_spaces_are_folded_to_one_and_kept_folded(lambda_context: Any, world: World) -> None:
    # (voc-eval's 17:34 gap: the store keeps a person's words as one line, runs of spaces and line breaks folded)
    _draft_pack(world)
    status, answer = _call(lambda_context, 'POST', REJECT,
                           body={'reason': '  The conventions   document\n misreads\tthe indent rule.  '})
    assert status == 200
    assert answer['version']['rejected_reason'] == REASON
    read = _call(lambda_context, 'GET', f'/agents/engineering/knowledge/{CONN}/=2E/versions/1')[1]
    assert read['version']['rejected_reason'] == REASON
