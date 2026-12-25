"""An avatar retries the image model's transient errors, with backoff and a bound (7.627.00, the owner's item 1).

botocore's `standard` mode retries throttling, the 5xx and ModelNotReadyException, not the model's own answers: a first
``ModelErrorException`` (its 424) left the persona with only its initial. Now such an answer is tried again after 2 s,
then 4 s, three tries in all; any other error, and the last try's, fails as before, with its reason. Each transient
code is sent at most three times in all, never retried by both the client and the avatar (7.628.00: up to 9 before).
"""
import base64
import json
from collections.abc import Iterator
from typing import Any, cast
from unittest.mock import MagicMock, patch

import pytest
from botocore.awsrequest import AWSResponse
from botocore.compat import HTTPHeaders
from botocore.exceptions import ClientError

from shared import avatar
from shared.avatar import generate_persona_avatar

PERSONA = {'persona_id': 'p1', 'name': 'Test Persona', 'identity': {'occupation': 'Engineer'}}


def model_error(code: str) -> ClientError:
    return ClientError({'Error': {'Code': code, 'Message': 'the model failed'}}, 'InvokeModel')


def image() -> dict:
    body = json.dumps({'images': [base64.b64encode(b'png').decode()]}).encode()
    return {'body': MagicMock(read=MagicMock(return_value=body))}


def generated(*answers) -> tuple[dict, MagicMock, list[float]]:
    """``generate_persona_avatar`` with the image model answering *answers* in turn (an exception raised, a dict
    returned): the result, the image model's mock and the waits between tries."""
    runtime, s3, waits = MagicMock(), MagicMock(), []
    runtime.invoke_model.side_effect = list(answers)
    with patch('shared.avatar.generate_avatar_prompt_with_llm', return_value='A portrait prompt'), \
            patch('shared.avatar.boto3') as boto3, patch('shared.aws.get_s3_client', return_value=s3), \
            patch.dict('shared.avatar._image_model_clients', clear=True), \
            patch.object(avatar, '_sleep', waits.append, create=True):
        boto3.client.side_effect = lambda service, **_kwargs: runtime if service == 'bedrock-runtime' else s3
        result = generate_persona_avatar(PERSONA, s3_bucket='test-bucket', workspace=None)
    return result, runtime, waits


def test_a_first_model_error_then_success_gives_an_avatar():
    result, runtime, waits = generated(model_error('ModelErrorException'), image())
    assert (result['avatar_url'] is not None, runtime.invoke_model.call_count, waits) == (True, 2, [2.0])


@pytest.mark.parametrize('code', ['ModelErrorException', 'ModelTimeoutException'])
def test_each_transient_error_is_tried_again(code):
    result, _runtime, _waits = generated(model_error(code), image())
    assert result['avatar_url'] is not None


def test_a_persistent_model_error_fails_after_three_tries_with_its_reason():
    result, runtime, waits = generated(*[model_error('ModelErrorException')] * 3)
    assert (result['avatar_url'], result['failure']['error_code'], runtime.invoke_model.call_count, waits) == (
        None, 'ModelErrorException', 3, [2.0, 4.0])


@pytest.mark.parametrize('code', ['AccessDeniedException', 'ValidationException', 'ResourceNotFoundException'])
def test_any_other_error_fails_at_once(code):
    result, runtime, waits = generated(model_error(code))
    assert (result['avatar_url'], runtime.invoke_model.call_count, waits) == (None, 1, [])


#: Each transient code with the HTTP status the image model answers it with.
STATUS = {'InternalServerException': 500, 'ModelErrorException': 424, 'ModelNotReadyException': 429,
          'ModelTimeoutException': 408, 'ServiceUnavailableException': 503, 'ThrottlingException': 429}


class _Raw:
    """An HTTP body as botocore reads it (``AWSResponse.content`` joins ``raw.stream()``)."""

    def __init__(self, body: bytes) -> None:
        self._body = body

    def stream(self, **_kwargs: Any) -> Iterator[bytes]:
        yield self._body


def sent_under(code: str) -> tuple[dict, int]:
    """``generate_persona_avatar`` on the real image-model client, its retries included, with every request answered
    *code* (no network: botocore's ``before-send``); the result and the requests sent."""
    sent: list[str] = []

    def answer(request: Any, **_kwargs: Any) -> AWSResponse:
        sent.append(request.url)
        headers = HTTPHeaders.from_dict({'x-amzn-ErrorType': code, 'Content-Type': 'application/json'})
        return AWSResponse(request.url, STATUS[code], headers, _Raw(b'{"message": "the model failed"}'))

    real = avatar.get_image_model_client

    def client(region: str) -> Any:
        made = real(region)
        made.meta.events.register('before-send.bedrock-runtime.InvokeModel', cast(Any, answer), unique_id='answer-test')
        return made

    with patch('shared.avatar.generate_avatar_prompt_with_llm', return_value='A portrait prompt'), \
            patch('shared.aws.get_s3_client', return_value=MagicMock()), \
            patch.object(avatar, 'get_image_model_client', client), patch.object(avatar, '_sleep'), \
            patch('botocore.endpoint.time.sleep'):
        result = generate_persona_avatar(PERSONA, s3_bucket='test-bucket', workspace=None)
    return result, len(sent)


@pytest.mark.parametrize('code', sorted(STATUS))
def test_a_transient_error_is_sent_at_most_three_times_in_all(code):
    result, sent = sent_under(code)
    assert (result['avatar_url'], result['failure']['error_code'], sent) == (None, code, 3)
