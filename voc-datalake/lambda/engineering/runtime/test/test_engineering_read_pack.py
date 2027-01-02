"""The understander reads the packs the board lets it (item 4, the Mac's b- check of 7.229.00: the tenets agent found
no pack to read).

``read_pack`` (harness/knowledge_tools.py) reads a package's approved pack through the board's ``knowledge`` op, or
with no package lists the packages ``knowledge_packages`` names; the understander's opening lists them when the board
does (the Tenets draft task), and nothing otherwise. The board decides what a task may read
(board/test/test_tenets_knowledge.py); the harness asks, never widens.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from engineering.runtime.harness.board_client import BoardKnowledge, BoardRefused
from engineering.runtime.harness.converse_loop import opening
from engineering.runtime.harness.tools import role_specs
from engineering.runtime.test.harness_fakes import world


class Knowledge:
    """The board's knowledge reads for the session's task: ``listed`` (None: the board refuses the listing, a 403),
    each package's text; the calls asked."""

    def __init__(self, listed: list[str] | None, packs: dict[str, str], status: int = 403) -> None:
        self.listed, self.packs, self.status = listed, packs, status
        self.asked: list[tuple[str, str]] = []

    def packages(self, *, run_id: str, task_id: str) -> list[str]:
        del run_id
        self.asked.append(('packages', task_id))
        if self.listed is None:
            raise BoardRefused(self.status, 'only the Tenets flow\'s draft task lists the repository\'s packages')
        return self.listed

    def read(self, *, run_id: str, task_id: str, package: str) -> list[str]:
        del run_id, task_id
        self.asked.append(('read', package))
        if package not in self.packs:
            raise BoardRefused(403, 'knowledge is read only for the paths of one\'s own task, or the root')
        return [self.packs[package]]


def _understander(tmp_path: Path, knowledge: Knowledge, role: str = 'understander') -> Any:
    w = world(tmp_path, role=role)
    w.session.context.knowledge = knowledge
    return w


def test_a_tenets_understanders_opening_lists_the_packages_it_reads(tmp_path: Path) -> None:
    told = opening(_understander(tmp_path, Knowledge(['calculator', 'tests'], {})).session)
    assert 'read each with read_pack' in told
    assert 'calculator\ntests' in told


@pytest.mark.parametrize(('role', 'listed'), [('understander', None), ('fixer', ['calculator'])],
                         ids=['a-task-the-board-refuses', 'another-role'])
def test_any_other_opening_lists_none(tmp_path: Path, role: str, listed: list[str] | None) -> None:
    # (another role is told nothing even where a board would list packages: the opening is the understander's)
    knowledge = Knowledge(listed, {})
    w = _understander(tmp_path, knowledge, role=role)
    assert 'read_pack' not in opening(w.session)
    if role != 'understander':
        assert knowledge.asked == []


def test_read_pack_reads_a_packages_approved_pack_fenced_as_data(tmp_path: Path) -> None:
    w = _understander(tmp_path, Knowledge(['calculator'], {'calculator': 'Operations live in ops.py.'}))
    answer = w.session.tools.call('read_pack', {'package': 'calculator'})
    assert not answer.error
    assert 'Operations live in ops.py.' in answer.text
    assert w.session.context.fence in answer.text   # (the harness's own fence around the store's)


def test_read_pack_with_no_package_lists_the_packages(tmp_path: Path) -> None:
    w = _understander(tmp_path, Knowledge(['', 'calculator'], {}))
    answer = w.session.tools.call('read_pack', {})
    assert not answer.error
    assert '.\ncalculator' in answer.text   # (the root as ".")


def test_a_refused_read_is_said_and_never_widened(tmp_path: Path) -> None:
    knowledge = Knowledge(None, {})
    w = _understander(tmp_path, knowledge)
    refused = w.session.tools.call('read_pack', {'package': 'calculator'})
    assert refused.error
    assert 'the board refused' in refused.text
    assert w.session.tools.call('read_pack', {}).error
    assert ('read', 'calculator') in knowledge.asked


def test_a_boards_failure_is_raised_not_read_as_a_refusal(tmp_path: Path) -> None:
    # (a 5xx is raised, as for every board tool: the supervisor continues the session; never "you may not")
    w = _understander(tmp_path, Knowledge(None, {}, status=503))
    assert 'read_pack' not in opening(w.session)   # (the opening leaves the list out)
    with pytest.raises(BoardRefused):
        w.session.tools.call('read_pack', {})


@pytest.mark.parametrize(('given', 'asked'), [('.', ''), ('/', ''), ('/calculator/', 'calculator'),
                                              ('calculator', 'calculator')],
                         ids=['the-root', 'a-slash', 'slashes-round-it', 'plain'])
def test_read_pack_reads_the_package_it_is_given(tmp_path: Path, given: str, asked: str) -> None:
    knowledge = Knowledge([], {asked: 'a pack'})
    w = _understander(tmp_path, knowledge)
    assert not w.session.tools.call('read_pack', {'package': given}).error
    assert knowledge.asked == [('read', asked)]


def test_the_opening_lists_nothing_when_the_skill_offers_no_read_pack(tmp_path: Path) -> None:
    # (review round 1: an understander skill without read_pack, a v5 still served, is never sent to it, nor asks)
    knowledge = Knowledge(['calculator'], {})
    w = _understander(tmp_path, knowledge)
    w.session.tools.specs = tuple(spec for spec in w.session.tools.specs if spec.name != 'read_pack')
    assert 'read_pack' not in opening(w.session)
    assert knowledge.asked == []


def test_an_unreachable_board_at_the_opening_leaves_the_list_out(tmp_path: Path) -> None:
    class Unreachable(Knowledge):
        def packages(self, *, run_id: str, task_id: str) -> list[str]:
            del run_id, task_id
            raise TimeoutError('the board did not answer')
    w = _understander(tmp_path, Unreachable([], {}))
    assert 'read_pack' not in opening(w.session)


def test_only_the_understander_has_read_pack() -> None:
    assert [role for role in ('understander', 'mapper', 'coordinator', 'fixer')
            if any(spec.name == 'read_pack' for spec in role_specs(role))] == ['understander']


class Transport:
    def __init__(self) -> None:
        self.posted: list[dict[str, Any]] = []

    def post(self, body: dict[str, Any]) -> dict[str, Any]:
        self.posted.append(body)
        return {'packages': ['calculator', 7, 'tests']}


def test_the_board_client_lists_the_packages_of_its_own_task_only() -> None:
    transport = Transport()
    knowledge = BoardKnowledge(transport, 'run-1', 'task-1')
    assert knowledge.packages(run_id='run-1', task_id='task-1') == ['calculator', 'tests']
    assert transport.posted == [{'op': 'knowledge_packages', 'task_id': 'task-1'}]
    with pytest.raises(ValueError, match='its own task only'):
        knowledge.packages(run_id='run-1', task_id='task-2')
