"""The pending-enrichment registry's keys and the outage rules (8.01.00, G177; shared/enrichment_pending.py,
shared/enrichment_outage.py)."""
from __future__ import annotations

import pytest
from botocore.exceptions import ClientError, ReadTimeoutError

from shared.converse import BedrockThrottlingError
from shared.enrichment_outage import (
    EnrichmentOutage,
    last_receive,
    outage_cause,
    outages_raised,
    receive_count,
)
from shared.enrichment_pending import is_pending, pending_cause, registry_key, registry_row
from shared.model_pick import NoModelAvailable
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
ITEM = {'pk': 'SOURCE#Acme', 'sk': 'FEEDBACK#f1', 'feedback_id': 'f1', 'source_platform': 'webscraper',
        'date': '2026-11-20', 'original_text': 'secret text', 'enrichment': 'pending',
        'llm_metadata': {'error': 'ThrottlingException'}}


def _client_error(code: str) -> ClientError:
    return ClientError({'Error': {'Code': code, 'Message': code}}, 'Converse')


def _after_retries(cause: BaseException | None) -> BedrockThrottlingError:
    error = BedrockThrottlingError('throttled')
    error.__cause__ = cause
    return error


def test_the_deployment_s_row_is_in_enrich_pending():
    assert registry_key(None, 'f1') == {'pk': 'ENRICH_PENDING', 'sk': 'FEEDBACK#f1'}


def test_a_workspace_s_row_is_in_its_own_partition():
    assert registry_key(WorkspaceScope(WS), 'f1') == {'pk': f'WS#{WS}#ENRICH_PENDING', 'sk': 'FEEDBACK#f1'}


def test_a_row_needs_the_feedback_id():
    with pytest.raises(ValueError, match='feedback id'):
        registry_key(None, '')


def test_the_row_holds_the_item_s_key_and_cause_and_no_text():
    row = registry_row(None, ITEM, pending_cause(ITEM), '2026-11-20T00:00:00+00:00')
    assert row == {'pk': 'ENRICH_PENDING', 'sk': 'FEEDBACK#f1', 'item_pk': 'SOURCE#Acme', 'item_sk': 'FEEDBACK#f1',
                   'feedback_id': 'f1', 'source_platform': 'webscraper', 'date': '2026-11-20',
                   'cause': 'ThrottlingException', 'pending_at': '2026-11-20T00:00:00+00:00'}


def test_an_unknown_cause_is_recorded_as_unknown():
    assert registry_row(None, ITEM, 'oops', 'now')['cause'] == 'unknown'
    assert pending_cause({'llm_metadata': {'error': 'Traceback ...'}}) == 'unknown'


@pytest.mark.parametrize(('item', 'pending'), [(ITEM, True), ({**ITEM, 'enrichment': None}, False), ({}, False)])
def test_is_pending(item, pending):
    assert is_pending(item) is pending


@pytest.mark.parametrize(('error', 'cause'), [
    (_after_retries(_client_error('ThrottlingException')), 'ThrottlingException'),
    (_after_retries(_client_error('ServiceUnavailableException')), 'ServiceUnavailableException'),
    (_client_error('ThrottlingException'), 'ThrottlingException'),
    (_client_error('ModelNotReadyException'), 'ModelNotReadyException'),
    (EnrichmentOutage('ModelNotReadyException'), 'ModelNotReadyException'),
    (EnrichmentOutage('ReadTimeout'), 'ReadTimeout'),
    (ReadTimeoutError(endpoint_url='https://bedrock-runtime'), 'ReadTimeout'),
    (NoModelAvailable(), 'NoModelAvailable'),
])
def test_an_outage_names_its_cause(error, cause):
    assert outage_cause(error) == cause


@pytest.mark.parametrize('error', [
    _client_error('ValidationException'), _client_error('AccessDeniedException'),
    _after_retries(_client_error('ModelStreamErrorException')), _after_retries(None), RuntimeError('boom'),
])
def test_any_other_failure_is_no_outage(error):
    assert outage_cause(error) is None


@pytest.mark.parametrize(('raised', 'cause'), [
    (ReadTimeoutError(endpoint_url='https://bedrock-runtime'), 'ReadTimeout'),
    (_client_error('ModelNotReadyException'), 'ModelNotReadyException'),
])
def test_the_model_call_raises_a_not_ready_model_and_a_read_timeout_as_a_throttle(raised, cause):
    def call(**_kwargs: object) -> str:
        raise raised
    with pytest.raises(EnrichmentOutage) as caught:
        outages_raised(call)(prompt='p')
    assert (isinstance(caught.value, BedrockThrottlingError), caught.value.cause, caught.value.__cause__) == (
        True, cause, raised)


def test_the_model_call_passes_every_other_answer_and_error_on():
    assert outages_raised(lambda **kwargs: kwargs['prompt'])(prompt='answer') == 'answer'
    denied = _client_error('AccessDeniedException')

    def call(**_kwargs: object) -> str:
        raise denied
    with pytest.raises(ClientError) as caught:
        outages_raised(call)(prompt='p')
    assert caught.value is denied


@pytest.mark.parametrize(('attributes', 'count'), [
    ({'ApproximateReceiveCount': '3'}, 3), ({'ApproximateReceiveCount': 'x'}, 0), ({}, 0), (None, 0)])
def test_receive_count(attributes, count):
    assert receive_count(attributes) == count


@pytest.mark.parametrize(('count', 'maximum', 'last'), [(3, 3, True), (4, 3, True), (2, 3, False), (9, 0, False)])
def test_last_receive(count, maximum, last):
    assert last_receive(count, maximum) is last
