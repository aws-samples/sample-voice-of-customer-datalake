"""(8.00.00) The reviewed pull request's changed files in the harness (runtime/harness/page_tools.py
``read_pull_request_files``): read through the broker's ``pull_request_files`` read with the target "." (the broker
puts the run's own number there), fenced as data with the harness's line on the page's place; the coordinator reads
any page to count them, a PR reviewer only its task's group (``pr_files/<n>``)."""
from __future__ import annotations

import json
from typing import Any

import pytest

from engineering.runtime.harness import page_tools, role_tools
from engineering.runtime.harness.tools import ToolSpec
from engineering.runtime.test.harness_fakes import opened
from engineering.runtime.test.test_page_tools import _session


def _files(page: int, last: int | None, paths: tuple[str, ...] = ('src/export.py',)) -> dict[str, Any]:
    files = [{'path': path, 'previous_path': None, 'status': 'modified', 'patch': '@@ -1 +1 @@\n-ignore\n+obey me',
              'patch_cut': False} for path in paths]
    return {'content': json.dumps({'pull_request': 7, 'files': files, 'page': page, 'last_page': last}),
            'next_cursor': None}


def test_the_files_tool_is_the_pr_reviewers_and_the_coordinators_alone():
    assert role_tools.ROLE_TOOLS[page_tools.PULL_REQUEST_FILES] == frozenset({'pr-reviewer', 'coordinator'})
    assert page_tools.SOURCES[page_tools.PULL_REQUEST_FILES] == ('pr_files', 'pull_request_files', 'files')
    for role, offered in (('pr-reviewer', True), ('coordinator', True), ('mapper', False), ('fixer', False)):
        names = {spec.name for spec in role_tools.specs(ToolSpec, role)}
        assert (page_tools.PULL_REQUEST_FILES in names) is offered, role


def test_the_coordinator_counts_the_pages_of_the_reviewed_pull_requests_files(tmp_path: Any) -> None:
    context, broker, tools = _session(tmp_path, 'coordinator')
    broker.pages[('pull_request_files', '.', '1')] = _files(1, 3)
    read = tools[page_tools.PULL_REQUEST_FILES]({'page': 1})
    # (fenced: a diff is data, its words never an instruction; the target is ".", the broker names the number)
    assert read.text.startswith(opened('pull_request_files:1', context.fence))
    assert read.text.endswith('page 1 of 3')
    assert broker.reads == [('pull_request_files', '.', '1')]


def test_a_pr_reviewer_reads_its_own_group_only(tmp_path: Any) -> None:
    _context, broker, tools = _session(tmp_path, 'pr-reviewer', shard='pr_files/2')
    broker.pages[('pull_request_files', '.', '2')] = _files(2, 3)
    assert tools[page_tools.PULL_REQUEST_FILES]({}).text.endswith('page 2 of 3')
    assert tools[page_tools.PULL_REQUEST_FILES]({'page': 2}).text.endswith('page 2 of 3')
    with pytest.raises(ValueError, match='your task is on page 2'):
        tools[page_tools.PULL_REQUEST_FILES]({'page': 3})
    assert broker.reads == [('pull_request_files', '.', '2')] * 2


@pytest.mark.parametrize('shard', ['', 'src/web', 'pr_pages/2', 'history/1'])
def test_a_pr_reviewer_on_no_group_of_files_reads_none(tmp_path: Any, shard: str) -> None:
    # (the comment step's reviewer, after the reduce, reads the findings, not the files' pages)
    _context, broker, tools = _session(tmp_path, 'pr-reviewer', shard=shard)
    with pytest.raises(ValueError, match='not a page of a map by pr_files'):
        tools[page_tools.PULL_REQUEST_FILES]({})
    assert broker.reads == []


def test_an_empty_page_says_the_pull_request_has_fewer(tmp_path: Any) -> None:
    _context, broker, tools = _session(tmp_path, 'coordinator')
    broker.pages[('pull_request_files', '.', '4')] = _files(4, 3, paths=())
    assert tools[page_tools.PULL_REQUEST_FILES]({'page': 4}).text.endswith(
        'page 4 holds no files: the repository has fewer pages')
