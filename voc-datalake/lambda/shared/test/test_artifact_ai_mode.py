"""shared/artifact_ai_mode.py (8.00.00, G179): the way of working an AI-made artifact was asked in, for the leadership
view's With AI split."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from shared import artifact_ai_mode as am
from shared.ai_mode import MODES
from shared.ai_writing import KIND_AUTONOMOUS, KIND_INTERACTIVE


def _table(mode: str | None) -> MagicMock:
    table = MagicMock()
    table.get_item.return_value = {'Item': {'mode': mode}} if mode else {}
    return table


@pytest.mark.parametrize('mode', ['human_driven', 'ai_assisted', 'ai_driven'])
def test_a_person_s_request_records_their_stored_way_of_working(mode):
    assert am.requester_mode(_table(mode), 'sub-ada', KIND_INTERACTIVE) == mode


def test_a_person_with_no_saved_mode_records_the_default_ai_driven():
    assert am.requester_mode(_table(None), 'sub-ada', KIND_INTERACTIVE) == 'ai_driven'


def test_an_autonomous_request_is_ai_driven_without_a_read():
    table = _table('human_driven')
    assert am.requester_mode(table, 'agent:a1', KIND_AUTONOMOUS) == 'ai_driven'
    table.get_item.assert_not_called()


@pytest.mark.parametrize('subject', ['', 'agent:a1', 'mcp:t1'])
def test_no_person_records_none(subject):
    table = _table('ai_assisted')
    assert am.requester_mode(table, subject, KIND_INTERACTIVE) is None
    table.get_item.assert_not_called()


def test_a_failed_read_or_no_table_records_none_and_never_raises():
    table = MagicMock()
    table.get_item.side_effect = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    assert am.requester_mode(table, 'sub-ada', KIND_INTERACTIVE) is None
    assert am.requester_mode(None, 'sub-ada', KIND_INTERACTIVE) is None


def test_the_stamp_drops_a_client_sent_value_and_keeps_only_a_known_mode():
    config = {'ai_mode': 'ai_driven', 'title': 'T'}
    assert am.stamp_config(config, None) == {'title': 'T'}
    assert am.stamp_config(config, 'robot') == {'title': 'T'}
    assert am.stamp_config(config, 'ai_assisted') == {'title': 'T', 'ai_mode': 'ai_assisted'}


@pytest.mark.parametrize(('config', 'fields'), [
    ({'ai_mode': 'human_driven'}, {'ai_mode': 'human_driven'}), ({'ai_mode': 'robot'}, {}), ({}, {}), (None, {}),
    ('ai_driven', {}),
])
def test_an_artifact_copies_only_a_known_mode_from_its_config(config, fields):
    assert am.artifact_fields(config) == fields


def test_a_revision_records_its_own_mode_and_never_its_predecessor_s():
    assert am.revision_fields('ai_assisted') == {'ai_mode': 'ai_assisted'}
    assert am.revision_fields(None) == {}
    assert am.without_mode({'ai_mode': 'ai_driven', 'content': 'x'}) == {'content': 'x'}


@pytest.mark.parametrize(('row', 'bucket'), [
    ({'ai_mode': 'ai_assisted'}, 'ai_assisted'), ({}, 'unknown'), ({'ai_mode': 'robot'}, 'unknown'),
])
def test_the_split_bucket_of_a_row(row, bucket):
    assert am.split_of(row) == bucket


def test_the_split_is_the_dial_s_order_then_unknown():
    assert (*MODES, am.UNKNOWN) == ('human_driven', 'ai_assisted', 'ai_driven', 'unknown')
