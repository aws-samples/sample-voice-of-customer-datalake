"""The knowledge routes name who decided (the KB-1 P3, shared/person_names.py): a pack version's ``approved_by_name``
and a tenets version's ``decided_by_name``, the user pool's name for the stored sub at answer time. An unknown or
erased person, or a look-up that fails, answers no name (the screen shows the sub) and never fails the answer; the
stores keep the sub alone, so no name is ever written."""
from __future__ import annotations

from typing import Any

import pytest
from agents_handler_fixtures import call as _call
from botocore.exceptions import ClientError
from test_agents_engineering_knowledge import AGENT, CONN, TENETS, World, _draft_pack
from test_agents_engineering_knowledge import world as _knowledge_world

from engineering.board.test.table import TABLE
from shared import person_names
from shared.person_names import PersonNames

NAME = 'Ada Example'
KNOWLEDGE = f'/agents/engineering/knowledge/{CONN}'
TENETS_PATH = f'/agents/engineering/tenets/{CONN}'
#: The knowledge routes' world (test_agents_engineering_knowledge.py's fixture).
knowledge = _knowledge_world


def _names(monkeypatch: pytest.MonkeyPatch, known: dict[str, str], *, fails: bool = False) -> None:
    def lookup(sub: str) -> str | None:
        if fails:
            raise ClientError({'Error': {'Code': 'InternalErrorException', 'Message': 'down'}}, 'ListUsers')
        return known.get(sub)
    monkeypatch.setattr(person_names, '_resolver', PersonNames(lookup))


def _decide_both(lambda_context: Any, world: World) -> tuple[dict[str, Any], dict[str, Any]]:
    _draft_pack(world)
    world.tenets.draft('default', CONN, TENETS, author=AGENT, run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB')
    approved = _call(lambda_context, 'POST', f'{KNOWLEDGE}/=2E/versions/1/approve', body={})
    accepted = _call(lambda_context, 'POST', f'{TENETS_PATH}/versions/1/accept', body={'expected_accepted': 0})
    assert (approved[0], accepted[0]) == (200, 200)
    return approved[1], accepted[1]


def _every_answer(lambda_context: Any) -> list[dict[str, Any]]:
    """Each decided version as the routes answer it: the overviews' and the one-version reads'."""
    overview = _call(lambda_context, 'GET', KNOWLEDGE)[1]
    one = _call(lambda_context, 'GET', f'{KNOWLEDGE}/=2E/versions/1')[1]
    listed = _call(lambda_context, 'GET', TENETS_PATH)[1]
    tenets = _call(lambda_context, 'GET', f'{TENETS_PATH}/versions/1')[1]
    return [overview['packages'][0]['versions'][0], one['version'], listed['versions'][0], tenets['version']]


def test_who_decided_is_named_in_every_answer(lambda_context: Any, knowledge: World,
                                              monkeypatch: pytest.MonkeyPatch) -> None:
    _names(monkeypatch, {'admin-sub': NAME})
    approved, accepted = _decide_both(lambda_context, knowledge)
    assert (approved['version']['approved_by'], approved['version']['approved_by_name']) == ('admin-sub', NAME)
    assert (accepted['version']['decided_by'], accepted['version']['decided_by_name']) == ('admin-sub', NAME)
    pack, one, listed, tenets = _every_answer(lambda_context)
    assert [pack['approved_by_name'], one['approved_by_name'], listed['decided_by_name'], tenets['decided_by_name']] \
        == [NAME] * 4


def test_an_undecided_version_names_nobody(lambda_context: Any, knowledge: World,
                                           monkeypatch: pytest.MonkeyPatch) -> None:
    _names(monkeypatch, {'admin-sub': NAME})
    _draft_pack(knowledge)
    knowledge.tenets.draft('default', CONN, TENETS, author=AGENT, run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB')
    pack, one, listed, tenets = _every_answer(lambda_context)
    assert [pack['approved_by_name'], one['approved_by_name'], listed['decided_by_name'], tenets['decided_by_name']] \
        == [None] * 4


def test_who_rejected_a_pack_version_is_named_in_the_reject_answer_and_every_read(
        lambda_context: Any, knowledge: World, monkeypatch: pytest.MonkeyPatch) -> None:
    # (voc-eval's 17:34 gap: the reject answer and the reads name the rejecter, as they name an approver)
    _names(monkeypatch, {'admin-sub': NAME})
    _draft_pack(knowledge)
    status, rejected = _call(lambda_context, 'POST', f'{KNOWLEDGE}/=2E/versions/1/reject',
                             body={'reason': 'The conventions document misreads the indent rule.'})
    assert status == 200
    version = rejected['version']
    assert (version['rejected_by'], version.get('rejected_by_name')) == ('admin-sub', NAME)
    one = _call(lambda_context, 'GET', f'{KNOWLEDGE}/=2E/versions/1')[1]['version']
    listed = _call(lambda_context, 'GET', KNOWLEDGE)[1]['packages'][0]['versions'][0]
    assert (one.get('rejected_by_name'), listed.get('rejected_by_name')) == (NAME, NAME)


class Broken(PersonNames):
    """A resolver that fails in a way no look-up error covers (an odd answer, a bug)."""

    def names(self, subs: Any) -> dict[str, str]:
        del subs
        raise RuntimeError('an odd answer')


@pytest.mark.parametrize('fails', ['no', 'aws', 'other'],
                         ids=['an unknown or erased person', 'a failed look-up', 'anything else failing'])
def test_no_name_leaves_the_sub_and_the_answer_stands(lambda_context: Any, knowledge: World,
                                                      monkeypatch: pytest.MonkeyPatch, fails: str) -> None:
    _names(monkeypatch, {}, fails=fails == 'aws')
    if fails == 'other':
        monkeypatch.setattr(person_names, '_resolver', Broken(lambda _sub: None))
    _decide_both(lambda_context, knowledge)
    for answer in _every_answer(lambda_context):
        key = 'approved_by' if 'approved_by' in answer else 'decided_by'
        assert (answer[key], answer[f'{key}_name']) == ('admin-sub', None)


def test_the_stores_keep_the_sub_alone(lambda_context: Any, knowledge: World, monkeypatch: pytest.MonkeyPatch) -> None:
    _names(monkeypatch, {'admin-sub': NAME})
    _decide_both(lambda_context, knowledge)
    _every_answer(lambda_context)
    items = knowledge.client.scan(TableName=TABLE)['Items']
    assert items
    assert not [key for item in items for key in item if key.endswith('_name')]
    assert NAME not in repr(items)
