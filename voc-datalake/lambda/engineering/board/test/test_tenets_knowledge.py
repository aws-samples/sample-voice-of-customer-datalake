"""The Tenets flow's draft task reads every package's approved pack (item 4, the Mac's b- check of 7.229.00: the
tenets agent found no pack to read; the flow said its task "carries" one, but no task does, and an understander had
no knowledge read; voc-lead's A at 23:52, with three limits).

The board's ``knowledge`` op answers the Tenets draft task (a step asserting ``tenets.recorded``) for any package its
run's connection has a pack of, and ``knowledge_packages`` lists them; every other task keeps today's rule (its own
paths, or the root). Approved versions only, fenced as the store fences them; the listing is capped and each widened
read bounded in bytes.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from moto import mock_aws

from engineering.board import api as board_api
from engineering.board.api import MAX_TENETS_PACK_BYTES, MAX_TENETS_PACKAGES
from engineering.board.test.table import RUN
from engineering.board.test.test_board_ops import call
from engineering.board.test.test_flow_ops import COORDINATOR, _board, board_on
from engineering.connectors.identity import Caller

UNDERSTANDER = Caller('understander', RUN, 2)
CONNECTION = 'repo-1'


@dataclass
class Pack:
    version: int
    text: str


class Packs:
    """The knowledge store: each connection's packages with a pack, and their approved packs (``none``: no version
    approved); the reads asked."""

    def __init__(self, by_connection: dict[str, dict[str, str | None]]) -> None:
        self.by_connection = by_connection
        self.reads: list[tuple[str, str]] = []

    def packages(self, _ws: str, connection: str) -> tuple[str, ...]:
        return tuple(sorted(self.by_connection.get(connection, {})))

    def for_agent(self, _ws: str, connection: str, package: str) -> Pack | None:
        self.reads.append((connection, package))
        text = self.by_connection.get(connection, {}).get(package)
        return None if text is None else Pack(4, text)


def _draft_task(template: str, packs: Packs, step: str = 'draft', role: str = 'understander') -> tuple[Any, str]:
    """A run of ``template``'s flow on the ``repo-1`` connection, its step's task posted, launched and claimed by the
    understander (agent 2): the board and the task's id."""
    board = board_on(_board(template).client, knowledge=packs)
    status, posted = call(board, COORDINATOR, op='post', role=role, flow_step=step, title='Draft the tenets',
                          spec={'instructions': 'Draft the tenets.'})
    assert status == 200, posted
    task_id = posted['task']['task_id']
    assert call(board, COORDINATOR, op='launch', task_id=task_id, role=role, language='python')[0] == 200
    assert call(board, Caller(role, RUN, 2), op='claim', task_id=task_id)[0] == 200
    return board, task_id


def _store() -> Packs:
    return Packs({CONNECTION: {'calculator': '<<DATA calculator>>', 'tests': '<<DATA tests>>', 'docs': None},
                  'repo-2': {'secrets': '<<DATA another connection>>'}})


def test_the_tenets_draft_task_reads_every_package_of_its_runs_connection() -> None:
    with mock_aws():
        packs = _store()
        board, task_id = _draft_task('tenets', packs)
        for package in ('calculator', 'tests'):
            assert call(board, UNDERSTANDER, op='knowledge', task_id=task_id, package=package) == (
                200, {'version': 4, 'text': f'<<DATA {package}>>'})
        # (a package with no approved version: none, as for any read)
        assert call(board, UNDERSTANDER, op='knowledge', task_id=task_id, package='docs') == (200, {'version': None})
        assert packs.reads == [(CONNECTION, 'calculator'), (CONNECTION, 'tests'), (CONNECTION, 'docs')]


def test_the_tenets_draft_task_lists_its_connections_packages() -> None:
    with mock_aws():
        board, task_id = _draft_task('tenets', _store())
        assert call(board, UNDERSTANDER, op='knowledge_packages', task_id=task_id) == (
            200, {'packages': ['calculator', 'docs', 'tests'], 'more': 0})


def test_a_tenets_task_never_reads_another_connections_package() -> None:
    with mock_aws():
        packs = _store()
        board, task_id = _draft_task('tenets', packs)
        status, body = call(board, UNDERSTANDER, op='knowledge', task_id=task_id, package='secrets')
        assert status == 403
        assert 'paths of one\'s own task' in body['error']
        assert packs.reads == []


def test_another_flows_task_keeps_its_own_paths_and_the_root() -> None:
    with mock_aws():
        packs = _store()
        board, task_id = _draft_task('issue-triage', packs, step='classify')
        assert call(board, UNDERSTANDER, op='knowledge', task_id=task_id, package='calculator')[0] == 403
        assert call(board, UNDERSTANDER, op='knowledge_packages', task_id=task_id)[0] == 403
        assert packs.reads == []
        # (and still reads what it read before: the root, review round 1)
        assert call(board, UNDERSTANDER, op='knowledge', task_id=task_id, package='')[0] == 200
        assert packs.reads == [(CONNECTION, '.')]


def test_the_listing_is_capped_and_says_how_many_it_left_out() -> None:
    with mock_aws():
        many: dict[str, str | None] = {f'pkg-{n:03}': f'<<DATA {n}>>' for n in range(MAX_TENETS_PACKAGES + 7)}
        board, task_id = _draft_task('tenets', Packs({CONNECTION: many}))
        status, body = call(board, UNDERSTANDER, op='knowledge_packages', task_id=task_id)
        assert (status, len(body['packages']), body['more']) == (200, MAX_TENETS_PACKAGES, 7)
        # (and a package past the cap is not read either: the listing is what the task may read)
        assert call(board, UNDERSTANDER, op='knowledge', task_id=task_id, package=f'pkg-{MAX_TENETS_PACKAGES + 3:03}')[
            0] == 403


@pytest.mark.parametrize(('size', 'status'), [(MAX_TENETS_PACK_BYTES, 200), (MAX_TENETS_PACK_BYTES + 1, 400)],
                         ids=['at-the-bound', 'one-byte-over'])
def test_a_widened_read_is_bounded_in_bytes_and_refused_whole(size: int, status: int) -> None:
    with mock_aws():
        big: dict[str, str | None] = {'big': 'x' * size}
        board, task_id = _draft_task('tenets', Packs({CONNECTION: big}))
        answered = call(board, UNDERSTANDER, op='knowledge', task_id=task_id, package='big')
        assert answered[0] == status
        if status != 200:
            assert 'text' not in answered[1]   # (refused whole, never cut)


def test_the_draft_is_known_by_its_steps_tenets_assertion(monkeypatch: pytest.MonkeyPatch) -> None:
    # (the rule itself: a step that asserts no tenets.recorded is not the draft, whatever its name)
    monkeypatch.setattr(board_api, 'TENETS_RECORDED', 'tenets.something-else')
    with mock_aws():
        board, task_id = _draft_task('tenets', _store())
        assert call(board, UNDERSTANDER, op='knowledge', task_id=task_id, package='calculator')[0] == 403
