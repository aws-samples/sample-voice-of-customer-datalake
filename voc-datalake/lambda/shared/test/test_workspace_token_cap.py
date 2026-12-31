"""The optional daily token cap per workspace (8.00.00, G34, shared/workspace_token_cap.py), on real bedrock-runtime
clients made by shared/model_config.py ``scope_bedrock_client`` (botocore's Stubber answers the model) and moto's
DynamoDB (the day row's conditions and ADD really evaluated).

Off without its env; with it, a workspace's call reads its day, is refused before Bedrock at the cap (a 429
``workspace_token_cap`` that shared/converse.py never retries) and adds its tokens after it; the deployment's own
and unattributed calls are never read, counted or refused; a failed read or write never fails a call.
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import pytest
from botocore.stub import Stubber
from moto import mock_aws

from shared import aws, converse, usage_meter
from shared import workspace_token_cap as cap
from shared.model_config import scope_bedrock_client
from shared.test.clock import held_now
from shared.test.moto_tables import create_pk_sk_table, item_at
from shared.ws_repo import WorkspaceScope, token_day_pk

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
MODEL = 'global.anthropic.claude-sonnet-5-5'
CDK_ROOT = Path(__file__).resolve().parents[3]
RESPONSE = {'output': {'message': {'role': 'assistant', 'content': [{'text': 'A fictional answer'}]}},
            'stopReason': 'end_turn', 'usage': {'inputTokens': 1200, 'outputTokens': 340, 'totalTokens': 1540},
            'metrics': {'latencyMs': 90}}


@pytest.fixture(autouse=True)
def fresh_invocation() -> Iterator[None]:
    usage_meter.reset()
    yield
    usage_meter.reset()


@pytest.fixture
def table(monkeypatch) -> Iterator[Any]:
    with mock_aws():
        monkeypatch.setenv('AWS_DEFAULT_REGION', 'us-east-1')
        monkeypatch.setattr(aws, '_dynamodb_resource', None)
        monkeypatch.setenv(cap.CAP_ENV, '2000')
        monkeypatch.setenv(cap.TABLE_ENV, 'voc-aggregates')
        yield create_pk_sk_table('voc-aggregates')


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv('BEDROCK_INFERENCE_SCOPE', raising=False)
    return scope_bedrock_client(boto3.client('bedrock-runtime', region_name='us-east-1'))


def _converse(client: Any, stub: Stubber) -> dict:
    stub.add_response('converse', RESPONSE)
    return client.converse(modelId=MODEL, messages=[{'role': 'user', 'content': [{'text': 'A fictional question'}]}])


def _today() -> str:
    return datetime.now(UTC).strftime('%Y-%m-%d')


def _day(table: Any) -> dict:
    return item_at(table, token_day_pk(WorkspaceScope(WS)), _today())


def _used(table: Any, tokens: int) -> None:
    table.put_item(Item={'pk': token_day_pk(WorkspaceScope(WS)), 'sk': _today(), 'tokens': tokens})


class TestAWorkspaceCall:
    def test_under_its_cap_it_runs_and_adds_every_token_it_processed_kept_three_days(self, table, client):
        usage_meter.attribute(WS)
        with held_now() as now, Stubber(client) as stub:
            _converse(client, stub)
            _converse(client, stub)
        row = _day(table)
        assert row['tokens'] == 2 * 1540
        assert int(row['ttl']) == int((now + timedelta(days=cap.TTL_DAYS)).timestamp())

    def test_at_its_cap_it_is_refused_before_bedrock_with_a_429_in_the_cap_s_words(self, table, client):
        _used(table, 2000)
        usage_meter.attribute(WS)
        with Stubber(client) as stub, pytest.raises(cap.WorkspaceTokenCapReached) as refused:
            _converse(client, stub)
        with pytest.raises(AssertionError, match='1 responses remaining'):
            stub.assert_no_pending_responses()   # (the model was never asked: its answer is still queued)
        assert (refused.value.status_code, refused.value.code, str(refused.value)) == (429, 'workspace_token_cap',
                                                                                        cap.CAP_MESSAGE)
        assert _day(table)['tokens'] == 2000

    def test_a_call_that_takes_it_over_the_cap_finishes_and_the_next_is_refused(self, table, client):
        _used(table, 1999)
        usage_meter.attribute(WS)
        with Stubber(client) as stub:
            _converse(client, stub)
            with pytest.raises(cap.WorkspaceTokenCapReached):
                _converse(client, stub)
        assert _day(table)['tokens'] == 1999 + 1540

    def test_a_streamed_call_at_its_cap_is_refused_too_and_a_stream_s_tokens_count(self, table, client):
        """8.00.00 review (workspace-05): ConverseStream (the Product tab's extract) is held by the cap as Converse is,
        and its caller's count of the stream's tokens adds to the day."""
        usage_meter.attribute(WS)
        cap.count_stream_tokens(700)
        assert _day(table)['tokens'] == 700
        _used(table, 2000)
        with pytest.raises(cap.WorkspaceTokenCapReached):
            client.converse_stream(modelId=MODEL,
                                   messages=[{'role': 'user', 'content': [{'text': 'A fictional question'}]}])

    def test_a_stream_counted_with_no_workspace_writes_nothing(self, table):
        usage_meter.attribute(None)
        cap.count_stream_tokens(700)
        assert table.scan()['Items'] == []


class TestAWorkspaceStream:
    """(8.00.00 review, cdk-iam-09) the product extract's ConverseStream is refused at the cap like a Converse, and its
    reader adds its tokens (they come in its last event, after the call)."""

    def _stream(self, client: Any) -> Any:
        return client.converse_stream(modelId=MODEL, messages=[{'role': 'user', 'content': [{'text': 'A question'}]}])

    def test_at_its_cap_a_stream_is_refused_before_bedrock(self, table, client):
        _used(table, 2000)
        usage_meter.attribute(WS)
        with Stubber(client) as stub:
            stub.add_response('converse_stream', {})   # (queued, so the stubber's own order check lets the call on)
            with pytest.raises(cap.WorkspaceTokenCapReached):
                self._stream(client)
        with pytest.raises(AssertionError, match='1 responses remaining'):
            stub.assert_no_pending_responses()   # (the model was never asked)
        assert _day(table)['tokens'] == 2000

    def test_under_its_cap_a_stream_goes_on_to_bedrock(self, table, client):
        _used(table, 1999)
        usage_meter.attribute(WS)
        with Stubber(client) as stub:
            stub.add_response('converse_stream', {})
            self._stream(client)
            stub.assert_no_pending_responses()   # (the model was asked)

    def test_its_tokens_are_added_by_its_reader(self, table):
        usage_meter.attribute(WS)
        cap.count_stream_tokens(1600)
        cap.count_stream_tokens(400)
        assert _day(table)['tokens'] == 2000

    @pytest.mark.usefixtures('table')
    def test_the_deployment_s_stream_is_never_counted(self):
        usage_meter.attribute(None)
        with patch.object(cap, 'token_day_view', side_effect=AssertionError('read')) as resource:
            cap.count_stream_tokens(1600)
        resource.assert_not_called()


class TestNeverCapped:
    @pytest.mark.parametrize('attribution', [None, usage_meter.UNATTRIBUTED], ids=['deployment', 'unattributed'])
    def test_the_deployment_s_and_an_unattributed_call_read_and_write_nothing(self, table, client, attribution):
        if attribution is None:
            usage_meter.attribute(None)
        with patch.object(cap, 'token_day_view', side_effect=AssertionError('read')) as resource, \
                Stubber(client) as stub:
            _converse(client, stub)
        resource.assert_not_called()
        assert table.scan()['Items'] == []

    @pytest.mark.usefixtures('table')
    def test_without_the_env_nothing_is_read_or_written(self, client, monkeypatch):
        monkeypatch.delenv(cap.CAP_ENV)
        usage_meter.attribute(WS)
        with patch.object(cap, 'token_day_view', side_effect=AssertionError('read')) as resource, \
                Stubber(client) as stub:
            _converse(client, stub)
        resource.assert_not_called()

    @pytest.mark.parametrize('raw', ['', '0', '-5', 'many', '1e6'])
    def test_a_value_that_is_not_a_positive_whole_number_is_off(self, monkeypatch, raw):
        monkeypatch.setenv(cap.CAP_ENV, raw)
        monkeypatch.setenv(cap.TABLE_ENV, 'voc-aggregates')
        assert cap.cap_settings() is None


class TestNeverFailsACall:
    @pytest.mark.usefixtures('table')
    def test_a_failed_read_and_write_are_logged_and_the_call_goes_on(self, client):
        usage_meter.attribute(WS)
        broken = MagicMock()
        broken.get_item.side_effect = RuntimeError('boom')
        broken.update_item.side_effect = RuntimeError('boom')
        with patch.object(cap, '_table', return_value=broken), patch.object(cap, 'logger') as log, \
                Stubber(client) as stub:
            assert _converse(client, stub)['usage']['outputTokens'] == 340
        assert [call.kwargs['extra']['step'] for call in log.warning.call_args_list] == ['read', 'write']
        assert all(call.args == (cap.UNREADABLE_LINE,) for call in log.warning.call_args_list)
        assert 'boom' not in str(log.warning.call_args_list)


def test_converse_hands_the_refusal_on_at_once_never_retrying_it():
    calls: list[int] = []

    def refused() -> str:
        calls.append(1)
        raise cap.WorkspaceTokenCapReached

    with patch.object(converse.time, 'sleep') as sleep, pytest.raises(cap.WorkspaceTokenCapReached):
        converse.bedrock_call_with_retry(refused, max_retries=5, step_name='test')
    assert (len(calls), sleep.call_count) == (1, 0)


def test_a_call_s_tokens_are_its_line_s_four_counts_and_none_for_a_failed_or_unreadable_one():
    ok = SimpleNamespace(status_code=200)
    usage = {'usage': {'inputTokens': 10, 'outputTokens': 5, 'cacheReadInputTokens': 3, 'cacheWriteInputTokens': 2}}
    assert usage_meter.call_tokens('Converse', ok, usage) == 20
    assert usage_meter.call_tokens('Converse', SimpleNamespace(status_code=500), usage) == 0
    assert usage_meter.call_tokens('Converse', ok, {'usage': {}}) == 0
    assert usage_meter.call_tokens('ConverseStream', ok, usage) == 0


def _ts_constant(path: str, name: str) -> str:
    """A TypeScript string constant's value, its literals joined (``'a' + "b"``)."""
    source = (CDK_ROOT / path).read_text(encoding='utf-8')
    match = re.search(rf'{name} = (.+?);\n', source, re.DOTALL)
    assert match is not None, name
    return ''.join(a or b for a, b in re.findall(r'"([^"]*)"|\'([^\']*)\'', match.group(1)))


def test_the_stream_the_spa_and_the_cdk_say_the_same():
    stream = 'lambda/stream/src/lib/workspace-token-cap.ts'
    assert [_ts_constant(stream, name) for name in ('CAP_ENV', 'TABLE_ENV', 'WORKSPACE_TOKEN_CAP_MESSAGE',
                                                    'TOKENS_ATTRIBUTE')] \
        == [cap.CAP_ENV, cap.TABLE_ENV, cap.CAP_MESSAGE, cap.TOKENS_ATTRIBUTE]
    assert _ts_constant('lambda/stream/src/assistant/contract.ts', 'WORKSPACE_TOKEN_CAP_CODE') == cap.CAP_CODE
    cdk = 'lib/utils/workspace-token-cap.ts'
    assert [_ts_constant(cdk, 'WORKSPACE_DAILY_TOKENS_ENV'), _ts_constant(cdk, 'WORKSPACE_TOKENS_TABLE_ENV')] \
        == [cap.CAP_ENV, cap.TABLE_ENV]
