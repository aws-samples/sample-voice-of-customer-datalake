"""M3's freeze and the memory recall (M3-2, 7.551.00): ``POST /memory/retrieve`` is a read the freeze lets through,
but it marks what it returns used (``touch_used``, a write). While the freeze stands, or cannot be read, a recall of
the deployment's memories marks nothing, so the recall goes on and the deployment's rows stay as M3 copied them; a
workspace's recall marks its own as before, but in the workspace the cut-over's mark names, where it marks nothing
too. After the move (a mark, no freeze; the route split, 7.566.00) a recall naming no workspace marks nothing used:
the deployment's memories moved into default."""
from __future__ import annotations

from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError
from cross_workspace_worlds import ADA, ADA_MEMBER_ONLY, WS_A, memory_world

import memory_handler
from shared import memory_store as store
from shared.test import freeze_fixtures
from shared.ws_repo import WorkspaceScope

WS = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
freeze = freeze_fixtures.freeze


@pytest.mark.parametrize(('answer', 'marks'), [
    (False, True), (True, False), (ClientError({'Error': {'Code': 'AccessDeniedException'}}, 'GetItem'), False),
], ids=['not-frozen', 'frozen', 'unreadable'])
def test_the_deployments_recall_marks_its_memories_used_only_without_the_freeze(freeze, answer, marks):
    freeze(answer)
    assert memory_handler._may_mark_used(None) is marks


def test_a_recalls_failed_read_says_so_and_refuses_no_write(freeze):
    """Its own log line and reason: the recall goes on, it only marks nothing used."""
    freeze(ClientError({'Error': {'Code': 'AccessDeniedException'}}, 'GetItem'))
    with patch('shared.logging.logger') as logger, patch('shared.logging.metrics') as metrics:
        assert memory_handler._may_mark_used(None) is False
    logger.warning.assert_called_once_with(
        "The migration's freeze could not be read: the recall marks nothing used",
        extra={'error_type': 'ClientError', 'reason': 'recall'})
    metrics.add_metric.assert_called_once_with(name='DeploymentFreezeUnreadable', unit='Count', value=1)


@pytest.mark.parametrize(('frozen', 'mark', 'marks'), [
    (False, WS.ws, True), (True, None, True), (True, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', True), (True, WS.ws, False),
    (True, ClientError({'Error': {'Code': 'AccessDeniedException'}}, 'GetItem'), False),
], ids=['not-frozen', 'frozen-no-mark', 'another-marked', 'marked', 'mark-unreadable'])
def test_a_workspaces_recall_marks_its_own_unless_the_cut_overs_mark_names_it(freeze, frozen, mark, marks):
    """The touch is a write in the workspace: in the one the cut-over's mark names (or while the mark cannot be
    read) the recall goes on and marks nothing, as the deployment's does under the freeze."""
    freeze(frozen, mark=mark)
    assert memory_handler._may_mark_used(WS) is marks


@pytest.mark.parametrize(('frozen', 'mark', 'header', 'touch'), [
    (False, None, None, True),            # no freeze: the deployment's recall marks what it returns
    (True, None, None, False),            # frozen: the deployment's marks nothing
    (True, WS_A, WS_A, False),            # frozen, its workspace marked: nothing
    (True, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', WS_A, True),   # frozen, another marked: its own workspace's are marked
    # the route split (7.566.00): moved (a mark, no freeze), the deployment's memories moved into default, so a
    # recall naming no workspace marks nothing used; a workspace's goes on marking its own
    (False, WS_A, None, False),
    (False, WS_A, WS_A, True),
], ids=['deployment-not-frozen', 'deployment-frozen', 'workspace-marked', 'workspace-another-marked',
        'deployment-moved', 'workspace-after-the-move'])
def test_the_routes_recall_asks_with_the_requests_workspace(lambda_context, freeze, frozen, mark, header, touch):
    """The handler's wiring: ``POST /memory/retrieve`` hands ``store.retrieve`` the touch the freeze
    and the mark allow for the request's own workspace (the header's), never a fixed one."""
    with memory_world(lambda_context) as world, patch.object(store, 'retrieve', return_value=[]) as retrieve:
        freeze(frozen, mark=mark)
        assert world.call('POST', '/memory/retrieve', ws=header, caller=ADA_MEMBER_ONLY if header else ADA,
                          body={'query': 'refunds'}) == (200, {'items': []})
    assert retrieve.call_args.kwargs['touch'] is touch
    assert (retrieve.call_args.kwargs['workspace'] is None) is (header is None)


@pytest.mark.parametrize('touch', [True, False])
def test_retrieve_touches_what_it_returns_only_when_asked(touch):
    row = {'pk': 'MEMORY#COMPANY', 'sk': 'MEM#m1', 'status': 'active', 'statement': 'x', '_vector': [1.0, 0.0],
           'kind': 'fact'}
    with patch.object(store, 'embed_text', return_value=[1.0, 0.0]), \
            patch.object(store, 'load_pool', return_value=[row]), \
            patch.object(store.policy, 'score_memory', return_value=1.0), \
            patch.object(store, 'touch_used') as touched:
        found = store.retrieve(object(), 'q', caller_sub=None, include_personal=False, k=5, workspace=None,
                               touch=touch)
    assert found == [row]
    assert touched.called is touch
