"""A voice session's citation calls counted to its workspace (8.00.00, review finding stream-04;
shared/voice_citation_usage.py): the row's ``citation_usage`` read as untrusted, one ``Converse`` usage line per model
under the job's attribution, and the tokens added to the workspace's day."""
from __future__ import annotations

from decimal import Decimal
from typing import Any
from unittest.mock import patch

import pytest

from shared import usage_meter, voice_citation_usage
from shared import workspace_token_cap as cap

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
SONNET = 'global.anthropic.claude-sonnet-5-5'


def _entry(model_id: object = SONNET, **counts: object) -> dict[str, object]:
    return {'model_id': model_id, 'calls': Decimal(2), 'input_tokens': Decimal(4800), 'output_tokens': Decimal(60),
            'cache_read_tokens': Decimal(10), 'cache_write_tokens': Decimal(0), **counts}


@pytest.fixture(autouse=True)
def _no_attribution():
    usage_meter.reset()
    yield
    usage_meter.reset()


def _logged(row: dict[str, Any]) -> tuple[list[dict[str, Any]], list[int]]:
    """The usage lines' fields and the tokens added to the day while ``row`` is logged."""
    with patch.object(usage_meter, 'logger') as log, patch.object(cap, 'count_stream_tokens') as counted:
        voice_citation_usage.log_citation_usage(row)
    return ([call.kwargs['extra'] for call in log.info.call_args_list],
            [call.args[0] for call in counted.call_args_list])


def test_the_lockstep_fields_are_the_relay_s():
    assert voice_citation_usage.CITATION_FIELDS == (
        'model_id', 'calls', 'input_tokens', 'output_tokens', 'cache_read_tokens', 'cache_write_tokens')


def test_each_model_s_tokens_are_one_converse_line_of_the_session_s_workspace_and_count_to_its_day():
    usage_meter.attribute(WS)
    lines, counted = _logged({'citation_usage': [_entry()]})
    assert lines == [{
        'workspace_id': WS, 'model_id': SONNET, 'operation': 'Converse', 'service_tier': 'default',
        'input_tokens': 4800, 'output_tokens': 60, 'cache_read_tokens': 10, 'cache_write_tokens': 0}]
    assert counted == [4870]


def test_a_row_without_citations_logs_and_counts_nothing():
    assert _logged({'tokens': {'speech_in': Decimal(1)}}) == ([], [])
    assert _logged({'citation_usage': 'not a list'}) == ([], [])
    assert _logged({'citation_usage': [_entry(input_tokens=0, output_tokens=0, cache_read_tokens=0)]}) == ([], [])


def test_a_malformed_entry_is_skipped_and_a_malformed_count_is_zero():
    row = {'citation_usage': ['text', _entry(model_id='bad id with spaces'), _entry(model_id=7),
                              _entry(input_tokens=Decimal(-5), output_tokens='60', cache_read_tokens=True)]}
    assert voice_citation_usage.citation_entries(row) == [(SONNET, {
        'input_tokens': 0, 'output_tokens': 0, 'cache_read_tokens': 0, 'cache_write_tokens': 0})]


def test_at_most_max_models_entries_are_read():
    row = {'citation_usage': [_entry(model_id=f'model-{n}') for n in range(voice_citation_usage.MAX_MODELS + 2)]}
    assert [model for model, _ in voice_citation_usage.citation_entries(row)] == [
        f'model-{n}' for n in range(voice_citation_usage.MAX_MODELS)]


def test_the_day_row_of_the_workspace_gets_the_tokens_when_the_cap_is_on(monkeypatch):
    monkeypatch.setenv(cap.CAP_ENV, '1000000')
    monkeypatch.setenv(cap.TABLE_ENV, 'voc-aggregates')
    usage_meter.attribute(WS)
    with patch.object(cap, 'add_tokens') as added, patch.object(usage_meter, 'logger'):
        voice_citation_usage.log_citation_usage({'citation_usage': [_entry()]})
    settings, scope, tokens, _now = added.call_args.args
    assert (settings.daily_tokens, scope.ws, tokens) == (1_000_000, WS, 4870)
