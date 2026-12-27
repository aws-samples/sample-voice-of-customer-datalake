"""The run's records the write rules read (8.00.00, G147): its pull request is the one its agents may comment on,
and the reviews behind its feedback ids are kept as their sentences' hashes, which every write is compared with.

Before: a run's record named no pull request (``pull_request_number`` was never read), so no comment on it was
accepted, and named no review (``cited_reviews`` was always empty), so a write quoting a cited review went through."""
from __future__ import annotations

from typing import Any

import pytest

from engineering.connectors.broker import Broker, NotPermitted
from engineering.connectors.identity import Caller
from engineering.connectors.records import cited_review_hashes
from engineering.connectors.test.fakes import REPOSITORY, RUN, FakeHost, FakeRuns, FakeWrites, connector, record
from engineering.connectors.write_policy import WriteRefused, check_commit_message, check_text
from engineering.run_links import PullRequestLink
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.runs import RunOrigin
from shared.engineering_agent_runs import Feedback, feedback_of
from shared.review_sentences import review_hashes

QUOTE = 'Checkout froze on the last step and charged my card twice for one order.'
HASHES = tuple(review_hashes(QUOTE))
REVIEWER = Caller('pr-reviewer', RUN, 5)


def _broker(host: FakeHost | None = None, writes: FakeWrites | None = None, **run: Any) -> Broker:
    return Broker(connector(host=host, runs=FakeRuns({RUN: record(cited_reviews=(), **run)}), writes=writes))


class TestTheWriteRules:
    def test_a_quote_of_a_cited_review_is_refused_by_its_hashes_alone(self):
        with pytest.raises(WriteRefused, match='quotes a customer review'):
            check_text(f'As reported: "{QUOTE.lower()}"', (), prose=True, review_hashes=HASHES)
        with pytest.raises(WriteRefused, match='quotes a customer review'):
            check_commit_message(f'Fix the checkout\n\n{QUOTE}', (), ('bot@example.com',), review_hashes=HASHES)
        check_text('Checkout charged twice on retry (fb_0123abcd).', (), prose=True, review_hashes=HASHES)

    def test_a_comment_quoting_one_is_refused_by_the_broker(self):
        host = FakeHost()
        broker = _broker(host, cited_review_hashes=HASHES)
        with pytest.raises(WriteRefused):
            broker.post_comment(REVIEWER, 'pull_request', 7, f'The customer says: {QUOTE}')
        assert host.writes() == []


class TestThePullRequestTarget:
    def test_the_runs_recorded_pull_request_is_the_one_its_agents_comment_on(self):
        writes = FakeWrites()
        writes.pull_requests[RUN] = PullRequestLink('github', 11, f'https://github.com/{REPOSITORY}/pull/11',
                                                    f'voc-agent/{RUN}', 'main')
        host = FakeHost()
        broker = _broker(host, writes, pull_request_number=None)
        assert broker.post_comment(REVIEWER, 'pull_request', 11, 'One nit on the rounding.')
        assert host.writes() == ['post_comment']
        with pytest.raises(NotPermitted):
            broker.post_comment(REVIEWER, 'pull_request', 12, 'Not the run\'s.')

    def test_a_run_with_no_pull_request_yet_takes_no_comment_on_one(self):
        with pytest.raises(NotPermitted):
            _broker(pull_request_number=None).post_comment(REVIEWER, 'pull_request', 11, 'Too early.')


def _low_level(feedback: dict[str, Any]) -> dict[str, Any]:
    """META's ``feedback`` as the broker's low-level client reads it."""
    def value(item: Any) -> dict[str, Any]:
        if isinstance(item, str):
            return {'S': item}
        if isinstance(item, list):
            return {'L': [value(one) for one in item]}
        return {'M': {key: value(one) for key, one in item.items()}}
    return {'feedback': value(feedback)}


class TestTheRunsRecord:
    def test_the_hashes_of_the_ids_it_still_cites_each_once(self):
        meta = _low_level({'ids': ['fb_a', 'fb_b'], 'review_hashes': {
            'fb_a': list(HASHES), 'fb_b': [*HASHES, 'not a hash'], 'fb_erased': ['3:' + 'f' * 32]}})
        assert cited_review_hashes(meta) == HASHES

    @pytest.mark.parametrize('meta', [{}, {'feedback': {'NULL': True}}, _low_level({'ids': ['fb_a']})])
    def test_a_run_without_them_has_none(self, meta):
        assert cited_review_hashes(meta) == ()


class TestTheRunStart:
    def test_a_trigger_keeps_each_reviews_hashes_never_its_text(self):
        feedback = feedback_of([{'feedback_id': 'fb_a', 'category': 'checkout', 'original_text': QUOTE},
                                {'feedback_id': 'fb_b', 'category': 'checkout'}], 2)
        item = feedback.item()
        assert item['review_hashes'] == {'fb_a': list(HASHES)}
        assert QUOTE not in str(item)
        assert Feedback(ids=('fb_b',), count=1).item() == {'ids': ['fb_b'], 'count': 1, 'category': None}

    def test_the_run_keeps_them_on_meta(self):
        origin = RunOrigin.of({'feedback': {'ids': ['fb_a'], 'count': 1, 'category': None,
                                            'review_hashes': {'fb_a': list(HASHES)}}})
        assert origin.feedback == {'ids': ['fb_a'], 'count': 1, 'category': None, 'review_hashes': {'fb_a': list(HASHES)}}

    @pytest.mark.parametrize('hashes', [
        {'fb_other': list(HASHES)},            # (an id the run does not cite)
        {'fb_a': [QUOTE]},                     # (text, never a hash)
        {'fb_a': []},
        ['not', 'a', 'map'],
    ])
    def test_anything_else_is_refused(self, hashes):
        with pytest.raises(RuntimeRefused):
            RunOrigin.of({'feedback': {'ids': ['fb_a'], 'count': 1, 'category': None, 'review_hashes': hashes}})
