"""shared/voice_transcripts.py after the 8.00.00 review (documents-11): a passing fault keeps the interview for a
retry, never deletes it; an unreadable part raises instead of being dropped and deleted; every turn is redacted, the
persona's too; the session's model usage is logged once, at its close, whatever the retries."""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from shared import voice_sessions as voice
from shared import voice_transcripts as transcripts
from shared.test.test_voice_transcripts import (
    CONFIG,
    SID,
    _claim_again,
    _document,
    _finalize,
    _put,
    _session,
    stores,  # noqa: F401 - the fixture, used by name
)

THROTTLED = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow down'}},
                        'TransactWriteItems')
SLOW_DOWN = ClientError({'Error': {'Code': 'SlowDown', 'Message': 'Please reduce your request rate.'}}, 'GetObject')


def _scratch_keys(store: voice.Stores) -> list[str]:
    listed = store.s3.list_objects_v2(Bucket='raw', Prefix=voice.scratch_prefix(SID, workspace=None))
    return [one['Key'] for one in listed.get('Contents', [])]


def test_a_throttled_save_keeps_the_interview_for_a_retry(stores: voice.Stores) -> None:  # noqa: F811
    with patch.object(transcripts, 'create_counted_project_child', side_effect=THROTTLED), \
            pytest.raises(ClientError):
        _finalize(stores)

    assert _session(stores)['status'] == 'ended'
    assert len(_scratch_keys(stores)) == 3  # the evidence and both parts, kept
    _claim_again(stores)
    assert _finalize(stores)['document_id']
    assert _session(stores)['status'] == 'finalized'


def test_a_part_that_cannot_be_read_is_never_left_out_and_deleted(stores: voice.Stores) -> None:  # noqa: F811
    real_get = stores.s3.get_object
    second_part = voice.transcript_key(voice.scratch_prefix(SID, workspace=None), 2)

    def get_object(**kwargs: Any) -> Any:
        if kwargs['Key'] == second_part:
            raise SLOW_DOWN
        return real_get(**kwargs)

    with patch.object(stores.s3, 'get_object', side_effect=get_object), pytest.raises(ClientError):
        _finalize(stores)

    assert _session(stores)['status'] == 'ended'
    assert second_part in _scratch_keys(stores)


def test_a_persona_turn_that_repeats_the_persons_address_is_redacted(stores: voice.Stores) -> None:  # noqa: F811
    _put(stores.s3, voice.transcript_key(voice.scratch_prefix(SID, workspace=None), 2), {
        'session_id': SID, 'part': 2,
        'turns': [{'role': 'assistant', 'text': 'Sure, I will write to ada@example.com.', 'feedback_ids': []}]})

    content = str(_document(stores, _finalize(stores)['document_id'])['content'])

    assert 'ada@example.com' not in content


def test_the_usage_is_logged_once_across_a_retry(stores: voice.Stores) -> None:  # noqa: F811
    with patch.object(transcripts, 'create_counted_project_child', side_effect=THROTTLED), \
            patch.object(transcripts.usage_meter, 'log_stream_usage') as first, pytest.raises(ClientError):
        transcripts.finalize(stores, CONFIG, workspace=None, summarize=lambda _prompt, _system: '')
    first.assert_not_called()

    _claim_again(stores)
    assert _finalize(stores)['usage'].call_count == 1
