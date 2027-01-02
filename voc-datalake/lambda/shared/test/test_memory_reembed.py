"""shared/memory_reembed.py (8.00.00, G101): a memory whose statement an erasure redacted is embedded again by the
memory extractor, so recall finds it with its new words (moto: the memory world's table, queue and embedder)."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest

from shared import memory_reembed as reembed
from shared import memory_store as store
from shared import review_copies
from shared.review_quotes import QuoteGrams, quote_grams
from shared.test.memory_fixtures import candidate, fake_vector, memory_world
from shared.ws_repo import WorkspaceScope

NOW: Final = datetime(2026, 12, 27, 9, 0, tzinfo=UTC)
FEEDBACK_ID: Final = 'fb_erased_1'
QUOTE: Final = 'the refund page loops forever after checkout'
WS: Final = 'ws_01JZ0000000000000000000000'


@pytest.fixture
def world(monkeypatch):
    with memory_world(monkeypatch) as w:
        monkeypatch.setenv(reembed.QUEUE_ENV, w.queue_url)
        with patch.object(reembed, 'get_sqs_client', return_value=w.sqs):
            yield w


@pytest.fixture
def embedded() -> Iterator[MagicMock]:
    """The extractor's embedder (the memory world's fake vectors)."""
    with patch.object(reembed, 'embed_text', side_effect=fake_vector) as embed:
        yield embed


def _memory(world: Any) -> dict[str, Any]:
    store.write_automated(world.memory, [candidate(f'Customers want faster refunds: "{QUOTE}"')], now=NOW)
    return next(row for row in world.memories() if 'refunds' in str(row['statement']))


def _row(world: Any, row: dict[str, Any]) -> dict[str, Any]:
    return world.memory.get_item(Key={'pk': row['pk'], 'sk': row['sk']}, ConsistentRead=True)['Item']


def _redact_with(world: Any, row: dict[str, Any], feedback_id: str, quote: str) -> object:
    """The memory ``row`` redacted of review ``feedback_id``'s ``quote``: what ``redact_memory`` answered."""
    review = QuoteGrams.of(feedback_id, quote_grams(feedback_id, [quote]))
    return review_copies.redact_memory(world.memory, {'pk': row['pk'], 'sk': row['sk']}, review,
                                       lambda _previous, removed: {'count': removed}, scope=None)


def _redact(world: Any, row: dict[str, Any]) -> None:
    assert _redact_with(world, row, FEEDBACK_ID, QUOTE)


class TestTheErasureQueuesIt:
    def test_a_redaction_that_took_words_out_queues_the_memory_s_re_embedding(self, world):
        row = _memory(world)
        _redact(world, row)
        stored = _row(world, row)
        assert (QUOTE in stored['statement'], 'embedding' in stored) == (False, False)
        assert world.queued() == [{'kind': reembed.KIND_REEMBED, 'pk': row['pk'], 'sk': row['sk']}]

    def test_a_redaction_that_took_nothing_out_queues_nothing(self, world):
        row = _memory(world)
        _redact_with(world, row, 'fb_other', 'words that are nowhere in the memory at all')
        assert 'embedding' in _row(world, row)
        assert world.queued() == []

    def test_a_queue_that_fails_never_fails_the_redaction(self, world, monkeypatch):
        monkeypatch.delenv(reembed.QUEUE_ENV)
        row = _memory(world)
        _redact(world, row)
        assert QUOTE not in _row(world, row)['statement']

    def test_a_workspace_memory_s_message_names_its_workspace(self):
        scope = WorkspaceScope(WS)
        key = {'pk': f'WS#{WS}#MEM#company', 'sk': 'MEM#m1'}
        assert reembed.reembed_message(key, workspace=scope)['workspace_id'] == WS


class TestTheExtractorEmbedsIt:
    def test_the_redacted_memory_is_embedded_again_and_recalled(self, world, embedded):
        row = _memory(world)
        _redact(world, row)
        [message] = world.queued()

        assert reembed.process(message, world.memory, workspace=None) == 'embedded'

        stored = _row(world, row)
        # The store keeps a vector as float32 (memory_store.encode_embedding): the same vector, as stored.
        assert store.decode_embedding(stored.get('embedding')) == store.decode_embedding(
            store.encode_embedding(fake_vector(stored['statement'])))
        embedded.assert_called_once_with(stored['statement'])
        store.clear_pool_cache()
        # A query in the memory's own words (the fake embedder counts shared words; the placeholder adds three).
        recalled = store.retrieve(world.memory, 'do customers want faster refunds', caller_sub='sub-user',
                                  include_personal=False, k=8, now=NOW + timedelta(days=1), workspace=None)
        assert [one['statement'] for one in recalled] == [stored['statement']]

    def test_a_memory_embedded_meanwhile_or_gone_is_left(self, world, embedded):
        row = _memory(world)
        message = {'kind': reembed.KIND_REEMBED, 'pk': row['pk'], 'sk': row['sk']}
        assert reembed.process(message, world.memory, workspace=None) == 'skipped'  # still has its embedding
        world.memory.delete_item(Key={'pk': row['pk'], 'sk': row['sk']})
        assert reembed.process(message, world.memory, workspace=None) == 'skipped'
        embedded.assert_not_called()

    @pytest.mark.parametrize('message', [
        {'pk': 'MEM#company', 'sk': 'PROFILE'},
        {'pk': 'SETTINGS#brand', 'sk': 'MEM#m1'},
        {'pk': 1, 'sk': 'MEM#m1'},
        # A workspace's memory named without its workspace, and the deployment's named inside one.
        {'pk': f'WS#{WS}#MEM#company', 'sk': 'MEM#m1'},
    ])
    def test_a_message_naming_no_memory_of_its_scope_is_dropped(self, world, message):
        assert reembed.process({'kind': reembed.KIND_REEMBED, **message}, world.memory, workspace=None) == 'dropped'

    def test_the_deployment_s_memory_named_inside_a_workspace_is_dropped(self, world):
        message = {'kind': reembed.KIND_REEMBED, 'pk': 'MEM#company', 'sk': 'MEM#m1'}
        assert reembed.process(message, world.memory, workspace=WorkspaceScope(WS)) == 'dropped'
