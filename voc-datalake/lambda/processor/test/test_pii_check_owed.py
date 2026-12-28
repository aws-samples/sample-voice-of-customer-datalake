"""(8.00.00, G121) A live record whose name and address check Comprehend owed it (``pii_check: pending``, set by the
source policy): the processor reads it again before enriching it, stores it marked only when the model fails again,
queues its recheck first, and the recheck applies the stricter texts in place, its Silver version kept first, the
change stamped and the mark removed. On moto, through the real ``record_handler`` (shared/pii_check.py)."""
from __future__ import annotations

import json
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any
from unittest.mock import MagicMock, Mock, patch

import pytest

from processor import handler
from processor.test.test_csv_updates import deliver, items, world
from shared import pii_redaction
from shared.pii_check import PII_RECHECK
from shared.source_profiles import SourceSettings
from shared.test.pii_fixtures import comprehend_client as comprehend
from shared.test.silver_fixtures import kept_versions

BUCKET = 'test-raw-data'
QUEUE = 'https://sqs.us-east-1.amazonaws.com/000000000000/voc-processing-queue'


@pytest.fixture(autouse=True)
def _env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('RAW_DATA_BUCKET', BUCKET)
    monkeypatch.setenv('PII_COMPREHEND', '1')


def message(**extra: Any) -> dict[str, Any]:
    """A redacted form submission whose entity pass failed at the API (the source policy marked it)."""
    return {
        'id': 'sub-1', 'source_platform': 'feedback_form', 'source_channel': 'form', 'language': 'en',
        'text': 'Jane Doe here: the app crashes, mail [EMAIL]', 'created_at': '2026-01-15T00:00:00Z',
        'pii_policy_applied': 'redact', 'pii_check': 'pending', **extra,
    }


def _sent(sqs: MagicMock) -> list[dict[str, Any]]:
    return [{'body': json.loads(call.kwargs['MessageBody']), 'delay': call.kwargs['DelaySeconds']}
            for call in sqs.send_message.call_args_list]


def _queue(sqs: MagicMock) -> Any:
    return patch.multiple(handler, PROCESSING_QUEUE_URL=QUEUE, get_sqs_client=Mock(return_value=sqs))


@contextmanager
def _checked(sqs: MagicMock, *, fails: bool) -> Generator[Any]:
    """The processor on moto, its queue ``sqs``, Comprehend's entity pass failing (``fails``) or not; yields the
    feedback table."""
    with world() as (feedback, _llm), _queue(sqs), \
            patch.object(pii_redaction, '_comprehend', return_value=comprehend(fails=fails)):
        yield feedback


def test_a_check_that_passes_now_stores_the_stricter_text_unmarked_and_queues_nothing() -> None:
    sqs = MagicMock()
    with _checked(sqs, fails=False) as feedback:
        deliver(message())
        (item,) = items(feedback)
    assert item['original_text'] == '[NAME] here: the app crashes, mail [EMAIL]'
    assert 'pii_check' not in item
    assert _sent(sqs) == []


def test_a_check_that_fails_again_stores_the_item_marked_and_queues_its_recheck() -> None:
    sqs = MagicMock()
    with _checked(sqs, fails=True) as feedback:
        deliver(message())
        (item,) = items(feedback)
    assert (item['original_text'], item['pii_check']) == ('Jane Doe here: the app crashes, mail [EMAIL]', 'pending')
    assert _sent(sqs) == [{'body': {PII_RECHECK: {'source': 'feedback_form', 'feedback_id': item['feedback_id'],
                                                  'attempt': 0}}, 'delay': 900}]


def test_a_failed_send_stores_nothing_so_the_record_is_retried() -> None:
    sqs = MagicMock()
    sqs.send_message.side_effect = RuntimeError('queue down')
    with _checked(sqs, fails=True) as feedback:
        with pytest.raises(RuntimeError):
            deliver(message())
        assert items(feedback) == []


def test_the_recheck_applies_the_stricter_text_in_place_with_its_version_and_stamp() -> None:
    sqs = MagicMock()
    with world() as (feedback, _llm), _queue(sqs):
        with patch.object(pii_redaction, '_comprehend', return_value=comprehend(fails=True)):
            deliver(message())
        (recheck,) = _sent(sqs)
        with patch.object(pii_redaction, '_comprehend', return_value=comprehend(fails=False)):
            outcome = deliver(recheck['body'])
        (item,) = items(feedback)
        versions = kept_versions(BUCKET)
    assert outcome['status'] == 'pii_check_passed'
    assert item['original_text'] == '[NAME] here: the app crashes, mail [EMAIL]'
    assert 'pii_check' not in item
    assert (item['change_reason'], item['updated_by']) == ('pii_check', {'sub': 'system', 'kind': 'system'})
    (version,) = versions
    assert (version['reason'], version['item']['pii_check']) == ('pii_check', 'pending')
    assert 'original_text' in version['changed_fields']
    # (8.00.00, the owner's decision) The version kept first holds the stricter text too, and records the change.
    assert version['item']['original_text'] == '[NAME] here: the app crashes, mail [EMAIL]'
    assert 'Jane Doe' not in json.dumps(version)
    assert 'original_text' in version['redacted']['fields']
    assert version['redacted']['stamp'] == {name: item[name] for name in ('updated_by', 'updated_at', 'change_reason')}


def test_a_recheck_that_fails_again_queues_the_next_try() -> None:
    sqs = MagicMock()
    with _checked(sqs, fails=True) as feedback:
        deliver(message())
        (recheck,) = _sent(sqs)
        assert deliver(recheck['body'])['status'] == 'pii_check_retry'
        (item,) = items(feedback)
    assert item['pii_check'] == 'pending'
    assert [sent['body'][PII_RECHECK]['attempt'] for sent in _sent(sqs)] == [0, 1]


def test_an_allow_message_is_never_read_again_whatever_it_carries() -> None:
    sqs = MagicMock()
    with world() as (feedback, _llm), _queue(sqs), \
            patch.object(pii_redaction, '_comprehend', return_value=comprehend(fails=False)) as model:
        deliver(message(pii_policy_applied='allow', text='Jane Doe here: the app crashes'))
        (item,) = items(feedback)
    assert (item['original_text'], 'pii_check' in item) == ('Jane Doe here: the app crashes', False)
    model.assert_not_called()


@pytest.mark.parametrize('body', [{PII_RECHECK: 'x'}, {PII_RECHECK: {'source': 'feedback_form'}}])
def test_a_malformed_recheck_is_rejected(body: dict[str, Any]) -> None:
    with world(), pytest.raises(handler.MessageRejectedError):
        deliver(body)


GERMAN = 'Max Mustermann wartet seit Tagen auf die Lieferung'


@pytest.fixture
def opted_in() -> None:
    """(8.00.00, G122) The forms source redacts and opted in to the model's pass (``pii_llm``)."""
    profile = {'id': 'feedback_form', 'label': 'Forms', 'pii': 'redact', 'pii_llm': True}
    handler._settings_cache['sources'] = (float('inf'), SourceSettings([profile], None))


@pytest.mark.usefixtures('opted_in')
def test_an_opted_in_sources_german_message_is_read_by_the_model_before_it_is_enriched() -> None:
    sqs = MagicMock()
    answer = json.dumps({'names': ['Max Mustermann'], 'addresses': []})
    with world() as (feedback, llm), _queue(sqs), patch('shared.converse.converse', return_value=answer) as model:
        deliver(message(language='de', text=GERMAN, pii_check=None))
        (item,) = items(feedback)
    assert (item['original_text'], 'pii_check' in item) == ('[NAME] wartet seit Tagen auf die Lieferung', False)
    assert model.call_args.kwargs['surface'] == 'enrichment'
    assert 'Max Mustermann' not in json.dumps([call.args for call in llm.call_args_list], default=str)
    assert _sent(sqs) == []


@pytest.mark.usefixtures('opted_in')
def test_a_failed_model_pass_stores_the_item_marked_and_queues_its_recheck() -> None:
    sqs = MagicMock()
    with world() as (feedback, _llm), _queue(sqs), patch('shared.converse.converse', side_effect=RuntimeError('x')):
        deliver(message(language='de', text=GERMAN, pii_check=None))
        (item,) = items(feedback)
    assert (item['original_text'], item['pii_check']) == (GERMAN, 'pending')
    assert [sent['body'][PII_RECHECK]['attempt'] for sent in _sent(sqs)] == [0]


def test_a_source_that_did_not_opt_in_never_calls_the_model() -> None:
    with world() as (feedback, _llm), _queue(MagicMock()), patch('shared.converse.converse') as model:
        deliver(message(language='de', text=GERMAN, pii_check=None))
        (item,) = items(feedback)
    assert item['original_text'] == GERMAN
    model.assert_not_called()
