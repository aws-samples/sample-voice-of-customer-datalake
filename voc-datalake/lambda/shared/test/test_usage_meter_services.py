"""(8.00.00) The calls shared/usage_meter.py meters beside Converse and InvokeModel's tokens, each counted to the
workspace it is made for, so the daily cost rollup counts it there (docs/multi-workspace.md, "Cost per workspace"):

- an image (``log_image_usage``): shared/avatar.py's avatar and shared/image_model_status.py's test;
- a Comprehend or Translate call (``meter_service_client``): what the service bills it by (``billed_quantity``):
  Translate the characters sent, Comprehend its units (100 characters each, 3 at least per text).

Each is priced (shared/model_prices.py: an image per image, the services per billed unit).
"""
from __future__ import annotations

import io
from collections.abc import Iterator
from decimal import Decimal
from unittest.mock import MagicMock, patch

import boto3
import pytest
from botocore.stub import Stubber

from shared import usage_meter
from shared.model_prices import estimated_usd
from shared.usage_meter import attribute, billed_quantity, log_image_usage, meter_service_client

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
IMAGE_MODEL = 'stability.sd3-5-large-v1:0'
TEXT = 'A fictional review of the Harbor Lane store'
NO_TOKENS = {'output_tokens': 0, 'cache_read_tokens': 0, 'cache_write_tokens': 0}


@pytest.fixture
def log() -> Iterator[MagicMock]:
    with patch.object(usage_meter, 'logger') as logger:
        yield logger


def _lines(log: MagicMock) -> list[dict]:
    return [call.kwargs['extra'] for call in log.info.call_args_list if call.args == (usage_meter.USAGE_LINE,)]


def test_an_image_is_one_call_of_its_model_with_no_token_counted_to_its_workspace(log):
    attribute(WS)
    log_image_usage(IMAGE_MODEL)
    assert _lines(log) == [{'workspace_id': WS, 'model_id': IMAGE_MODEL, 'operation': 'InvokeModel',
                            'service_tier': 'default', 'input_tokens': 0, **NO_TOKENS}]
    assert tuple(_lines(log)[0]) == usage_meter.USAGE_FIELDS


def _comprehend():
    return meter_service_client(boto3.client('comprehend', region_name='us-east-1'))


def test_a_comprehend_call_counts_the_units_it_is_billed(log):
    attribute(WS)
    client = _comprehend()
    with Stubber(client) as stub:
        stub.add_response('detect_sentiment', {'Sentiment': 'POSITIVE'})
        client.detect_sentiment(Text=TEXT, LanguageCode='en')
    # (43 characters: one unit of 100, billed at the 3-unit minimum)
    assert _lines(log) == [{'workspace_id': WS, 'model_id': 'aws.comprehend', 'operation': 'DetectSentiment',
                            'service_tier': 'default', 'input_tokens': 3, **NO_TOKENS}]


def test_a_batch_counts_every_text_as_a_request(log):
    client = _comprehend()
    with Stubber(client) as stub:
        stub.add_response('batch_detect_sentiment', {'ResultList': [], 'ErrorList': []})
        client.batch_detect_sentiment(TextList=[TEXT, 'x' * 550], LanguageCode='en')
    [line] = _lines(log)
    assert (line['operation'], line['input_tokens']) == ('BatchDetectSentiment', 3 + 6)


@pytest.mark.parametrize(('lengths', 'units'), [([], 0), ([0], 3), ([300], 3), ([301], 4), ([550], 6), ([1000, 1], 13)])
def test_comprehend_bills_units_of_100_characters_with_3_at_least_per_text(lengths, units):
    assert billed_quantity('comprehend', lengths) == units


def test_translate_bills_the_characters():
    assert billed_quantity('translate', [550, 1]) == 551


def test_a_translate_call_counts_the_characters_it_sent(log):
    attribute(None)
    client = meter_service_client(boto3.client('translate', region_name='us-east-1'))
    with Stubber(client) as stub:
        stub.add_response('translate_text',
                          {'TranslatedText': 'x', 'SourceLanguageCode': 'es', 'TargetLanguageCode': 'en'})
        client.translate_text(Text=TEXT, SourceLanguageCode='auto', TargetLanguageCode='en')
    [line] = _lines(log)
    assert (line['workspace_id'], line['model_id'], line['input_tokens']) == ('DEPLOYMENT', 'aws.translate', len(TEXT))


def test_a_failed_call_is_not_counted(log):
    client = _comprehend()
    with Stubber(client) as stub:
        stub.add_client_error('detect_sentiment', 'ThrottlingException')
        with pytest.raises(client.exceptions.ClientError):
            client.detect_sentiment(Text=TEXT, LanguageCode='en')
    assert _lines(log) == []


def test_metering_a_client_twice_counts_once_and_another_service_is_left_alone(log):
    client = meter_service_client(_comprehend())
    with Stubber(client) as stub:
        stub.add_response('detect_dominant_language', {'Languages': []})
        client.detect_dominant_language(Text=TEXT)
    assert len(_lines(log)) == 1
    other = boto3.client('sqs', region_name='us-east-1')
    assert meter_service_client(other) is other


def test_each_of_them_has_a_recorded_price():
    """One SD3.5 Large image, 1,000 Comprehend units and 1,000 characters translated (shared/model_prices.py)."""
    counts = {'calls': 1, 'input_tokens': 1000}
    assert [estimated_usd(model, 'default', counts) for model in ('aws.comprehend', 'aws.translate', IMAGE_MODEL)] == [
        Decimal('0.1'), Decimal('0.015'), Decimal('0.08')]


def test_the_avatar_s_image_is_counted_once_bedrock_answered():
    from shared import avatar

    runtime = MagicMock()
    runtime.invoke_model.return_value = {'body': io.BytesIO(b'{"images": ["x"]}')}
    model = {'model_id': IMAGE_MODEL, 'region': 'us-west-2', 'aspect_ratio': '1:1', 'output_format': 'png'}
    with patch.object(avatar, 'get_image_model_client', return_value=runtime), \
            patch.object(avatar, 'log_image_usage') as counted:
        avatar._invoke_image_model(model, 'a prompt', 'persona-1')
    counted.assert_called_once_with(IMAGE_MODEL)


def test_the_image_model_test_s_image_is_counted_too():
    from shared import image_model_status

    runtime = MagicMock()
    runtime.invoke_model.return_value = {'body': io.BytesIO(b'{"images": ["x"]}')}
    with patch.object(image_model_status, '_client', return_value=runtime), \
            patch.object(image_model_status, 'log_image_usage') as counted:
        assert image_model_status._invoke_probe(IMAGE_MODEL, 'us-west-2', 'png') == ('available', None)
    counted.assert_called_once_with(IMAGE_MODEL)
