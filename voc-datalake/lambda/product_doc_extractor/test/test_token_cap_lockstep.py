"""The extractor's stdlib mirror of the optional daily token cap per workspace must match shared/workspace_token_cap.py
(8.00.00, G34): the same variables, row, attributes and words, refusing a workspace's upload before its Converse call
once its day holds the cap, adding its tokens after it, never touching the deployment's.
"""
from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from product_doc_extractor import handler as extractor
from shared import workspace_token_cap as cap
from shared.ws_repo import WorkspaceScope, token_day_pk

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
RESPONSE = {'usage': {'inputTokens': 1200, 'outputTokens': 300, 'cacheReadInputTokens': 50}}


@pytest.fixture
def table(monkeypatch) -> MagicMock:
    fake = MagicMock()
    fake.get_item.return_value = {}
    monkeypatch.setattr(extractor, '_table', lambda _name: fake)
    monkeypatch.setenv(cap.CAP_ENV, '1000')
    monkeypatch.setenv(cap.TABLE_ENV, 'voc-aggregates')
    return fake


@pytest.mark.usefixtures('table')
def test_the_names_the_row_and_the_words_match():
    assert (extractor._CAP_ENV, extractor._CAP_TABLE_ENV, extractor._CAP_TOKENS_ATTRIBUTE, extractor._CAP_TTL_DAYS,
            extractor._CAP_MESSAGE) == (cap.CAP_ENV, cap.TABLE_ENV, cap.TOKENS_ATTRIBUTE, cap.TTL_DAYS, cap.CAP_MESSAGE)
    assert extractor._cap_of(WS) == (1000, 'voc-aggregates', cap.day_key(WorkspaceScope(WS), datetime.now(UTC)))


def test_a_workspace_upload_at_its_cap_is_refused_in_the_cap_s_words(table):
    table.get_item.return_value = {'Item': {'tokens': Decimal(1000)}}   # (as DynamoDB answers a number)
    with pytest.raises(extractor._ExtractionError, match="used today's AI tokens"):
        extractor._refuse_over_cap(WS)
    assert table.get_item.call_args.kwargs['Key']['pk'] == token_day_pk(WorkspaceScope(WS))


def test_under_its_cap_it_goes_on_and_its_tokens_are_added(table):
    table.get_item.return_value = {'Item': {'tokens': 999}}
    extractor._refuse_over_cap(WS)
    extractor._add_cap_tokens(WS, RESPONSE)
    update = table.update_item.call_args.kwargs
    assert (update['UpdateExpression'], update['ExpressionAttributeValues'][':tokens']) == (
        'ADD #tokens :tokens SET #ttl = if_not_exists(#ttl, :ttl)', 1550)


def test_the_deployment_s_uploads_and_a_cap_off_touch_nothing(table, monkeypatch):
    extractor._refuse_over_cap(None)
    extractor._add_cap_tokens(None, RESPONSE)
    monkeypatch.delenv(cap.CAP_ENV)
    extractor._refuse_over_cap(WS)
    extractor._add_cap_tokens(WS, RESPONSE)
    assert (table.get_item.call_count, table.update_item.call_count) == (0, 0)


def test_a_failed_read_or_write_never_fails_the_extraction(table):
    table.get_item.side_effect = RuntimeError('boom')
    table.update_item.side_effect = RuntimeError('boom')
    extractor._refuse_over_cap(WS)
    extractor._add_cap_tokens(WS, RESPONSE)
    assert table.update_item.call_count == 1
