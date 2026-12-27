"""(8.00.00, G246) The run's pull request names its pull request report in the web app: the broker's own line, below the
pr-author's description (engineering/run_pages.py), the report's address the run's page with ``?report=pr``; the
agent's text never names the web app, and a line it writes in the broker's form is the broker's to write."""
from __future__ import annotations

import re
from dataclasses import replace

import pytest
from botocore.exceptions import ClientError

from engineering import run_pages
from engineering.connectors.broker import MERGE_IS_HUMAN, Broker
from engineering.connectors.identity import Caller
from engineering.connectors.test.fakes import BRANCH, RUN, TREE, FakeHost, FakeLedger, connector
from engineering.connectors.write_policy import WriteRefused
from engineering.run_pages import APP_NAMED, RunPages, pr_body

APP = RunPages('https://app.example.invalid')
REPORT = f'https://app.example.invalid/agents/engineering/{RUN}?report=pr'
LINE = ("The run's pull request report (built when the run ends, for people signed in to app.example.invalid): "
        f'{REPORT}')
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
PR_AUTHOR = Caller(role='pr-author', run_id=RUN, agent_index=1)


def _broker(pages: RunPages | None = APP) -> tuple[Broker, FakeHost]:
    host = FakeHost()
    return Broker(replace(connector(host=host, ledger=FakeLedger({(RUN, TREE)})), run_pages=pages)), host


def _sent(host: FakeHost) -> str:
    """The body of the host's last pull request open or update."""
    call = host.calls[-1]
    assert call[0] == 'open_or_update_draft_pr'
    return str(call[5])


def test_the_pull_request_names_the_runs_report_below_the_pr_authors_description() -> None:
    broker, host = _broker()
    broker.open_or_update_draft_pr(PR_AUTHOR, BRANCH, 'Fix the refund total', 'fb_0123abcd')
    assert _sent(host) == f'fb_0123abcd\n\nFixes #42\n\n{LINE}\n\n---\n{MERGE_IS_HUMAN}'


def test_without_the_web_app_named_the_pull_request_names_no_report() -> None:
    broker, host = _broker(None)
    broker.open_or_update_draft_pr(PR_AUTHOR, BRANCH, 'Fix the refund total', 'fb_0123abcd')
    assert _sent(host) == f'fb_0123abcd\n\nFixes #42\n\n---\n{MERGE_IS_HUMAN}'


def test_an_update_that_carries_the_line_back_names_the_report_once() -> None:
    broker, host = _broker()
    broker.open_or_update_draft_pr(PR_AUTHOR, BRANCH, 'Fix the refund total', f'fb_0123abcd\n\n{LINE}\n\nMore.',
                                   attempt=2)
    assert (_sent(host).count(REPORT), _sent(host).startswith('fb_0123abcd\n\nMore.\n\nFixes #42\n\n')) == (1, True)


def test_a_line_the_agent_writes_in_the_brokers_form_is_dropped_for_the_brokers_own() -> None:
    forged = "The run's pull request report: https://reports.example.org/fake"
    assert pr_body(APP, RUN, f'Body.\n\n{forged}') == f'Body.\n\n{LINE}'


@pytest.mark.parametrize('body', ['See https://app.example.invalid/agents/runs for more.',
                                  'Open APP.example.invalid/workspace/acme/agents to compare.'],
                         ids=['with-a-scheme', 'without-one-any-case'])
def test_an_agents_text_that_names_the_web_app_is_refused_and_nothing_is_opened(body: str) -> None:
    broker, host = _broker()
    with pytest.raises(WriteRefused, match=re.escape(APP_NAMED)):
        broker.open_or_update_draft_pr(PR_AUTHOR, BRANCH, 'Fix the refund total', body)
    assert [call for call in host.calls if call[0] == 'open_or_update_draft_pr'] == []


def test_a_workspaces_run_is_addressed_under_the_workspaces_slug(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_pages, 'SLUG', lambda ws: 'acme' if ws == WS else None)
    assert APP.pr_report(RUN, WS) == f'https://app.example.invalid/workspace/acme/agents/engineering/{RUN}?report=pr'
    assert APP.pr_report(RUN, 'default') == REPORT


@pytest.mark.parametrize(('pages', 'run_id', 'scope', 'slug'), [
    (RunPages('http://app.example.invalid'), RUN, 'default', 'acme'),
    (RunPages('https://app.example.invalid/sub'), RUN, 'default', 'acme'),
    (RunPages(''), RUN, 'default', 'acme'),
    (APP, 'run-1', 'default', 'acme'),
    (APP, f'{RUN}/../x', 'default', 'acme'),
    (APP, RUN, 'not a scope', 'acme'),
    (APP, RUN, WS, None),
    (APP, RUN, WS, 'Not A Slug'),
], ids=['not-https', 'a-path', 'none', 'not-a-ulid', 'a-traversal', 'another-scope', 'no-slug', 'a-bad-slug'])
def test_no_address_is_guessed(monkeypatch: pytest.MonkeyPatch, pages: RunPages, run_id: str, scope: str,
                               slug: str | None) -> None:
    monkeypatch.setattr(run_pages, 'SLUG', lambda _ws: slug)
    assert pages.pr_report(run_id, scope) is None


def test_a_slug_that_cannot_be_read_leaves_the_line_out_never_holds_the_pull_request(
        monkeypatch: pytest.MonkeyPatch) -> None:
    def unread(_ws: str) -> str | None:
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'no'}}, 'GetItem')

    monkeypatch.setattr(run_pages, 'SLUG', unread)
    monkeypatch.setattr(run_pages, 'current_scope', lambda: WS)
    assert pr_body(APP, RUN, 'Body.') == 'Body.'


def test_a_body_with_no_line_dropped_is_kept_as_written() -> None:
    written = 'Body.\n\n\n\n```\ncode\n\n\n\nmore\n```'
    assert pr_body(APP, RUN, written) == f'{written}\n\n{LINE}'
