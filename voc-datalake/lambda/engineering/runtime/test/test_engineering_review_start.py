"""(8.00.00) A review run's start (runtime/review_start.py): voc-engineering-start reads the pull request the Agents
API names through the broker's ``head`` before anything is written, refuses one that is not an open pull request of
the repository, starts the run on its head commit and records it on META's ``review``, which the board's claim and the
broker read back (``board/api.py`` ``_run_facts``, ``connectors/records.py``)."""
from __future__ import annotations

import io
import json
import urllib.error
from dataclasses import replace
from email.message import Message
from typing import Any

import boto3
import pytest

from engineering.board.api import _run_facts
from engineering.learning import reactions_broker
from engineering.runtime import handler
from engineering.runtime.harness import main as harness_main
from engineering.runtime.harness.board_client import run_facts
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.runs import StartReadFailed, meta_key
from engineering.runtime.test.broker_stub import Answer
from engineering.runtime.test.conftest import TABLE
from engineering.runtime.test.harness_fakes import world

RUN = '01JD3R4NZXQ7Y2W8K4M6P9T0RV'
DEFAULT_HEAD = 'c0ffee' + '0' * 34
HEAD = '3f786850e387550fdab836ed7e6dc881de23001b'
START = {'action': 'start_run', 'run_id': RUN, 'max_tasks': 5, 'flow': 'wf_0123456789ab', 'connection': 'shop',
         'repo': 'example-org/shop', 'default_branch': 'main', 'host': 'github', 'pull_request': 7, 'commit': '',
         'actor': 'owner-sub', 'goal': 'Review the export paging'}


class Broker:
    """The broker's function URL: ``head`` answered with the pull request in ``state`` (None: no such pull request),
    or a refusal ``status``."""

    def __init__(self, state: str | None = 'open', status: int = 200, reason: str = '') -> None:
        self.state, self.status, self.reason, self.sent = state, status, reason, []

    def open(self, request: Any, timeout: float) -> Any:
        del timeout
        self.sent.append(json.loads(request.data))
        if self.status != 200:
            body = io.BytesIO(json.dumps({'error': self.reason}).encode())
            raise urllib.error.HTTPError(request.full_url, self.status, 'refused', Message(), body)
        number = self.sent[-1]['args'].get('pull_request')
        found = None if self.state is None else {'number': number, 'state': self.state, 'head_commit': HEAD,
                                                 'base': 'main'}
        return Answer(json.dumps({'result': {'commit': DEFAULT_HEAD, 'issue': None, 'pull_request': found}}).encode())


@pytest.fixture
def broker(wired: Any, monkeypatch: pytest.MonkeyPatch) -> Broker:
    assert wired is not None
    fake = Broker()
    monkeypatch.setattr(reactions_broker, '_OPENER', fake)
    monkeypatch.setattr(handler, '_hand_on_launch', lambda *_handed: None)
    return fake


def _meta() -> dict[str, Any] | None:
    return boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE).get_item(Key=meta_key(RUN)).get('Item')


def _start(**change: Any) -> dict[str, Any]:
    return handler.start_handler({**START, **change}, None)


def test_a_review_run_starts_on_its_open_pull_requests_head_and_records_it(broker: Broker) -> None:
    assert _start() == {'run_id': RUN, 'status': 'active'}
    assert broker.sent == [{'operation': 'head', 'args': {'connection': 'shop', 'repository': 'example-org/shop',
                                                          'branch': 'main', 'pull_request': 7}}]
    meta = _meta()
    assert meta is not None
    # (the pull request's head, never the default branch's: the review reads the change as it is)
    assert meta['commit'] == HEAD
    assert meta['review'] == {'host': 'github', 'number': 7, 'url': 'https://github.com/example-org/shop/pull/7',
                              'commit': HEAD, 'base': 'main'}
    # The board's claim names it to the run's agents (the PR reviewer's comment), from META alone.
    low_level = boto3.client('dynamodb', region_name='us-east-1').get_item(
        TableName=TABLE, Key={'pk': {'S': meta['pk']}, 'sk': {'S': 'META'}}).get('Item')
    assert low_level is not None
    assert _run_facts(low_level)['review'] == 7


@pytest.mark.parametrize(('fake', 'refusal', 'kind'), [
    (Broker(state='merged'), 'pull request #7 of example-org/shop is merged: only an open one is reviewed',
     RuntimeRefused),
    (Broker(state='closed'), 'is closed: only an open one is reviewed', RuntimeRefused),
    (Broker(state=None), '#7 is not a pull request of example-org/shop', RuntimeRefused),
    (Broker(status=409, reason="The connection's default branch is not on the repository"),
     'the repository refused the start', RuntimeRefused),
    (Broker(status=503, reason='no repository connection is configured'), 'the pull request could not be read',
     StartReadFailed),
])
def test_a_pull_request_the_host_does_not_bear_out_is_refused_before_anything_is_written(
        broker: Broker, monkeypatch: pytest.MonkeyPatch, fake: Broker, refusal: str, kind: type) -> None:
    assert broker is not None
    monkeypatch.setattr(reactions_broker, '_OPENER', fake)
    with pytest.raises(kind, match=refusal):
        _start()
    assert _meta() is None


def test_a_review_start_names_no_commit(broker: Broker) -> None:
    with pytest.raises(RuntimeRefused, match='names no commit'):
        _start(commit=HEAD)
    assert (broker.sent, _meta()) == ([], None)


@pytest.mark.usefixtures('broker')
def test_a_review_on_another_repositorys_address_is_refused_before_anything_is_written() -> None:
    # (runs.start checks the review again: a host it cannot address it on is no review)
    with pytest.raises(RuntimeRefused, match='a review is a pull request of the run'):
        _start(host='bitbucket')
    assert _meta() is None


def test_the_reviewed_pull_request_reaches_the_brief_and_the_tool_server_never_a_models_guess(tmp_path: Any) -> None:
    # (the board's claim answer and a checkpoint's saved brief: a number from 1 alone)
    assert (run_facts({'review': 7}), run_facts({'review': 0}), run_facts({'review': True}),
            run_facts({'review': '7'})) == ({'review': 7}, {}, {}, {})
    # (handed to a CLI's or Kiro's tool server the same way, which reads no brief)
    w = world(tmp_path, role='pr-reviewer')
    w.session.context.brief = replace(w.session.context.brief, review=7)
    assert harness_main.REVIEW_ENV in harness_main.TOOL_ENV
    assert harness_main._tool_environment({harness_main.REVIEW_ENV: '9'}, w.session.context)[
        harness_main.REVIEW_ENV] == '7'
    (tmp_path / 'none').mkdir()
    unreviewed = world(tmp_path / 'none', role='pr-reviewer')
    assert harness_main.REVIEW_ENV not in harness_main._tool_environment({harness_main.REVIEW_ENV: '9'},
                                                                          unreviewed.session.context)
    assert [harness_main._handed_number(raw) for raw in ('7', '07', '0', '', None, '7a', '\N{SUPERSCRIPT TWO}')] == [
        7, 0, 0, 0, 0, 0, 0]
