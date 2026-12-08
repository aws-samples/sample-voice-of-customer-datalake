"""The memory extractor reads a session owner's category restriction in the session's own workspace (7.456.00,
the owner's 2026-12-07 choice (a)): a workspace's conversation is restricted by that workspace's
``WS#{ws}#CATEGORY_ACCESS`` row only, never the deployment's. Through the real handler in the memory world."""
import json

import pytest

from api.test.moto_helpers import pk_sk_table
from memory.extractor import handler as extractor
from shared.category_access import access_key
from shared.test.memory_fixtures import model_reply
from shared.ws_repo import WorkspaceScope

OWNER = 'sub-owner'
A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
MESSAGES = [{'role': 'user', 'content': 'Our customers abandon checkout when shipping is shown late'},
            {'role': 'assistant', 'content': 'Noted.'}]
REPLY = model_reply([{'statement': 'Customers abandon checkout when shipping cost is shown late', 'kind': 'customer',
                      'scope': 'company', 'confidence': 0.9, 'retention': 'decay'}])


@pytest.fixture
def workspace_a(world, monkeypatch):
    """Workspace A, active, its owner an editor there; the session's conversation kept in A."""
    table = pk_sk_table('workspaces')
    table.put_item(Item={'pk': f'WS#{A.ws}', 'sk': 'META', 'status': 'active', 'name': 'Alpha'})
    table.put_item(Item={'pk': f'WS#{A.ws}', 'sk': f'MEMBER#{OWNER}', 'role': 'editor'})
    monkeypatch.setattr(extractor, 'get_workspaces_table', lambda: table)
    world.conversations.put_item(Item={
        'pk': f'WS#{A.ws}#USER#{OWNER}', 'sk': 'CONV#conv1', 'conversation_id': 'conv1', 'kind': 'assistant',
        'messages_json': json.dumps(MESSAGES), 'message_count': len(MESSAGES), 'updated_at': '2026-12-07T10:00:00'})
    return table


def _restricted_in_a(world, monkeypatch, worker_context) -> bool:
    """Extract A's session conv1 and return the ``restricted`` its learning was given."""
    seen: list[bool] = []
    real = extractor.extract_and_write

    def spy(text, source, now):
        seen.append(source.restricted)
        return real(text, source, now)

    monkeypatch.setattr(extractor, 'extract_and_write', spy)
    world.converse.return_value = REPLY
    message = {'kind': 'session', 'session_id': 'conv1', 'owner_sub': OWNER, 'workspace_id': A.ws}
    event = {'Records': [{'messageId': 'm0', 'receiptHandle': 'r', 'body': json.dumps(message), 'attributes': {},
                          'messageAttributes': {}, 'md5OfBody': '', 'eventSource': 'aws:sqs',
                          'eventSourceARN': 'arn:aws:sqs:us-east-1:123456789012:q', 'awsRegion': 'us-east-1'}]}
    assert extractor.lambda_handler(event, worker_context) == {'batchItemFailures': []}
    [restricted] = seen
    return restricted


@pytest.mark.usefixtures('workspace_a')
def test_the_deployments_restriction_does_not_restrict_a_workspaces_session(world, monkeypatch, worker_context):
    world.aggregates.put_item(Item={**access_key(OWNER), 'categories': ['billing']})
    assert _restricted_in_a(world, monkeypatch, worker_context) is False


@pytest.mark.usefixtures('workspace_a')
def test_the_workspaces_own_restriction_restricts_its_session(world, monkeypatch, worker_context):
    world.aggregates.put_item(Item={**access_key(OWNER, workspace=A), 'categories': ['billing']})
    assert _restricted_in_a(world, monkeypatch, worker_context) is True
