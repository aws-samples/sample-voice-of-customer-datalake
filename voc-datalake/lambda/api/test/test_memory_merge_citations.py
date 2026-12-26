"""A merged memory is indexed by every review its memories were (8.00.00, W7b item 6; api/memory_handler.py
``_index_merged``, shared/review_citations.py), on moto: so an erasure reaches it, and a review an erasure has marked is
taken out of it as it is made."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws

from api import memory_handler
from shared import review_citations as citations
from shared.review_quotes import ERASED_TEXT, quote_grams
from shared.test.moto_tables import create_pk_sk_table

REVIEW = 'The checkout page froze twice and I lost my whole basket of groceries'


@pytest.fixture
def tables() -> Iterator[dict[str, Any]]:
    with mock_aws():
        made = {'memory': create_pk_sk_table('test-merge-memory'), 'aggregates': create_pk_sk_table('test-merge-agg')}
        with patch.object(memory_handler, 'get_memory_table', return_value=made['memory']), \
                patch.object(memory_handler, 'get_aggregates_table', return_value=made['aggregates']):
            yield made


def _merged(tables: dict[str, Any], statement: str) -> dict[str, Any]:
    item = {'pk': 'MEM#company', 'sk': 'MEM#mem_m', 'memory_id': 'mem_m', 'statement': statement}
    tables['memory'].put_item(Item=item)
    return item


def test_a_merged_memory_is_indexed_by_its_memories_reviews(tables):
    memory_handler._index_merged(_merged(tables, 'Checkout freezes'), [
        {'cited_feedback_ids': {'f1', 'f2'}}, {'cited_feedback_ids': {'f2'}}, {}])
    merged = tables['memory'].get_item(Key={'pk': 'MEM#company', 'sk': 'MEM#mem_m'})['Item']
    assert (merged['cited_feedback_ids'], bool(merged['citations_indexed'])) == ({'f1', 'f2'}, True)
    assert [citations.artifact_of(row) for row in citations.citations(
        tables['aggregates'], citations.MEMORIES, 'f1', scope=None)] == [{'pk': 'MEM#company', 'sk': 'MEM#mem_m'}]


def test_a_review_erased_before_the_merge_is_taken_out_of_it(tables):
    citations.put_erased(tables['aggregates'], 'f1', {'job_id': 'er_00000000bbbb', 'mode': 'erase'},
                         quote_grams('f1', [REVIEW]), scope=None)
    merged = memory_handler._index_merged(_merged(tables, f'Said: {REVIEW}'), [{'cited_feedback_ids': {'f1'}}])
    assert (merged['statement'], merged['erased_evidence']['job_id']) == (f'Said: {ERASED_TEXT}', 'er_00000000bbbb')
