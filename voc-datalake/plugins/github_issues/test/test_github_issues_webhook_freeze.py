"""M3's freeze on the github_issues webhook (M3-2, 7.551.00): a verified delivery to the deployment's route answers
the retryable 503 ``deployment_moving`` and queues nothing; an unsigned one is still the bad signature's 401, so the
freeze tells an unauthenticated sender nothing. GitHub does not redeliver a failed delivery by itself: the operator
redelivers that window's deliveries once writes open (docs/multi-workspace.md, "The public intake during the
freeze")."""
from unittest.mock import MagicMock

import pytest
from test_github_issues_webhook import call, delivery, github_webhook, issues_payload

from shared import deployment_freeze
from shared.deployment_freeze import FreezeCache


@pytest.fixture
def frozen(monkeypatch):
    monkeypatch.setattr(deployment_freeze, 'FREEZE', FreezeCache(lambda: True, read_mark=lambda: None,
                                                                 read_guard=lambda: 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DG'))


@pytest.mark.usefixtures('frozen')
def test_a_verified_deployment_delivery_is_refused_retryable_and_nothing_is_queued():
    with github_webhook() as (handler, sqs, s3, _audit):
        response = handler(delivery(issues_payload()), MagicMock())
    assert (response['statusCode'], response['headers']) == (503, {'Retry-After': '60'})
    sqs.send_message_batch.assert_not_called()
    s3.put_object.assert_not_called()


@pytest.mark.usefixtures('frozen')
def test_an_unsigned_delivery_is_still_the_bad_signatures_401():
    with github_webhook() as (handler, sqs, _s3, _audit):
        status, body = call(handler, delivery(issues_payload(), signature='sha256=' + '0' * 64))
    assert (status, body) == (401, {'error': 'Invalid signature'})
    sqs.send_message_batch.assert_not_called()
