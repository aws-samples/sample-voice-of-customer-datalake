"""Two runs that learn one site at once (shared/web_review_methods.py ``save_learned``; docs/web-reviews.md → Learning
which method works), against moto, whose conditional put is DynamoDB's.

Before 8.00.00 each run put its whole record: of two at once the last write won and the other run's step outcomes
were lost. Now each run reads the stored record strongly consistent, adds its steps, and puts it only while the
record is still the one it read; a run that lost the race reads and merges again."""
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any, Final

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.ingest_tables import DeploymentTable
from shared.test.moto_tables import create_pk_sk_table
from shared.web_review_methods import (
    REVISION_FIELD,
    SAVE_ATTEMPTS,
    Attempt,
    read_record,
    record_key,
    save_learned,
)
from shared.ws_repo import WorkspaceScope, ws_table

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
SCOPE: Final = WorkspaceScope(WS)
DOMAIN: Final = 'g2.com'
NOW: Final = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)


def at(minutes: int) -> str:
    return (NOW + timedelta(minutes=minutes)).isoformat()


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('test-aggregates')


class RaceOnFirstRead:
    """A view whose first read answers what was stored, then lets *other* save before the caller writes: the
    interleaving of two runs ending at once."""

    def __init__(self, view: Any, other: Any) -> None:
        self._view, self._other, self.reads = view, other, 0

    def get_item(self, key: Any, **kwargs: Any) -> dict:
        answer = self._view.get_item(key, **kwargs)
        self.reads += 1
        if self.reads == 1:
            self._other()
        return answer

    def put_item(self, item: Any, **kwargs: Any) -> dict:
        return self._view.put_item(item, **kwargs)


def test_two_runs_at_once_keep_both_runs_steps(table):
    view = ws_table(SCOPE, table)
    save_learned(view, SCOPE, DOMAIN, [Attempt('browser', 'readable', 5)], at(0))

    def other_run() -> None:  # another run ends meanwhile: the browser blocked now, Bedrock web search read it
        save_learned(view, SCOPE, DOMAIN, [Attempt('browser', 'blocked:Cloudflare'),
                                           Attempt('bedrock_web_search', 'readable', 7)], at(2))

    racing = RaceOnFirstRead(view, other_run)
    save_learned(racing, SCOPE, DOMAIN, [Attempt('agentcore_web_search', 'no_reviews')], at(1))

    stored = read_record(view, SCOPE, DOMAIN)
    assert stored is not None
    assert racing.reads == 2  # lost the race once, read again
    assert set(stored.steps) == {'browser', 'bedrock_web_search', 'agentcore_web_search'}
    assert (stored.steps['browser'].successes, stored.steps['browser'].failures) == (1, 1)
    assert stored.steps['agentcore_web_search'].last_outcome == 'no_reviews'
    # The other run learned later than this one's time: its best stays.
    assert (stored.best_method, stored.learned_at) == ('bedrock_web_search', at(2))
    assert table.get_item(Key=record_key(SCOPE, DOMAIN))['Item'][REVISION_FIELD] == 3


def test_a_record_saved_before_8_00_takes_its_first_revision(table):
    """A stored record with no ``revision`` (an earlier release's put) is merged and saved once, with revision 1."""
    table.put_item(Item={**record_key(None, DOMAIN), 'best_method': 'browser', 'learned_at': at(0), 'updated_at': at(0),
                         'methods': {'browser': {'last_outcome': 'readable', 'last_at': at(0), 'successes': 2,
                                                 'failures': 0, 'last_reviews': 3}}})
    view = DeploymentTable(table)
    saved = save_learned(view, None, DOMAIN, [Attempt('browser', 'readable', 4)], at(5))
    assert saved is not None
    assert saved.steps['browser'].successes == 3
    assert table.get_item(Key=record_key(None, DOMAIN))['Item'][REVISION_FIELD] == 1


def test_a_run_that_keeps_losing_gives_up_with_the_failed_condition(table):
    """``SAVE_ATTEMPTS`` reads and merges, then the last failed condition is raised (the ingestor logs it and goes
    on): never a put that drops what the other run saved."""
    view = ws_table(SCOPE, table)
    save_learned(view, SCOPE, DOMAIN, [Attempt('browser', 'readable', 5)], at(0))
    stale = view.get_item(record_key(SCOPE, DOMAIN))

    class AlwaysStale:
        def __init__(self) -> None:
            self.puts = 0

        def get_item(self, _key: Any, **_kwargs: Any) -> dict:
            return stale  # always the first record: some other run always saved since

        def put_item(self, item: Any, **kwargs: Any) -> dict:
            self.puts += 1
            save_learned(view, SCOPE, DOMAIN, [Attempt('browser', 'readable', 1)], at(self.puts))
            return view.put_item(item, **kwargs)

    losing = AlwaysStale()
    with pytest.raises(ClientError) as raised:
        save_learned(losing, SCOPE, DOMAIN, [Attempt('bedrock_web_search', 'readable', 2)], at(9))
    assert raised.value.response.get('Error', {}).get('Code') == 'ConditionalCheckFailedException'
    assert losing.puts == SAVE_ATTEMPTS
