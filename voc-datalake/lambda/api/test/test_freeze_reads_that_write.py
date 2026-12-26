"""M3's freeze and the GETs that write as a side effect (M3-2, 7.551.00; shared/deployment_freeze.py
``read_may_write``): each answers its read as before and skips only its write while the freeze refuses it
(``refusal``), as the memory recall's ``touch`` does (a 503 would break the page's read). One case per route, each
the write it makes:

* GET /settings/design-system: a landed pending logo is shown and not promoted (settings_handler ``_current_logo_key``);
* GET /settings/my-briefing: the email status SNS reports is shown and not saved (briefing_subscription
  ``get_preferences``);
* GET /agents/plans and /agents/plans/<id>: a stale approved plan is shown as it is, its expiry not written
  (plans_store ``expire_if_stale(..., while_reading=True)``; the conductor's own call always expires it:
  agents/test/test_plan_decide_stale.py);
* GET /agents (an admin, the deployment's listing): the default agents are not seeded, and not memoised as seeded
  (agent_seed ``_ensure``);
* GET /feature-requests/boards, /feature-requests (no ``board``), /feature-requests/search and
  /feature-requests/insights (no ``board``), on a scope with no board: the Sales board is not seeded, and the board
  listing answers with none (shared/feature_boards_access.py ``BoardScope._seed``, found at the carry onto 7.543.00;
  /feature-requests with no ``board`` answers 404 until the seed).

Without the freeze each writes as before; a workspace's design system and boards write unless they are default's.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from shared import agent_seed, briefing_subscription, feature_boards_access, plans_store
from shared.briefing_prefs import EMAIL_CONFIRMED, EMAIL_PENDING
from shared.engagement_identity import POOL_APP, BoardViewer
from shared.project_access import Caller
from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import GUARDED
from shared.ws_repo import WorkspaceScope

freeze = freeze_fixtures.freeze
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
NOW = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)


#: The scopes a GET that writes is read in, and whether its write goes on: the deployment's and default's (the guard's
#: workspace) under the freeze skip it, another workspace's goes on, and without the freeze all go on as before. Each
#: test writes its own parametrize mark over these cases, its ids literal (the feature gate reads a test's own mark;
#: the cases are one list, as two literal copies are a jscpd clone).
WHERE_WRITES_GO_ON = [
    (True, None, False),
    (True, GUARDED, False),
    (True, OTHER, True),
    (False, None, True),
]


# ── GET /settings/design-system ──────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize(('frozen', 'workspace', 'writes'), WHERE_WRITES_GO_ON,
                         ids=['deployment-frozen', 'default-frozen', 'other-frozen', 'not-frozen'])
def test_the_design_systems_landed_logo_is_shown_and_promoted_only_where_writes_go_on(freeze, frozen, workspace,
                                                                                      writes):
    promoted = writes
    import settings_handler
    freeze(frozen)
    scope = None if workspace is None else WorkspaceScope(workspace)
    view = MagicMock()
    with patch.object(settings_handler, 'RAW_DATA_BUCKET', 'raw'), \
            patch.object(settings_handler.company_context, 'get_design_system_row',
                         return_value={settings_handler.LOGO_KEY_ATTR: 'old',
                                       settings_handler.LOGO_PENDING_KEY_ATTR: 'new'}), \
            patch.object(settings_handler.company_logo, 'uploaded_logo_key', side_effect=lambda key, _ws: key), \
            patch.object(settings_handler, '_uploaded', return_value=True), \
            patch.object(settings_handler, 'table_view', return_value=view):
        shown = settings_handler._current_logo_key(MagicMock(), scope)
    assert shown == 'new'
    assert view.update_item.called is promoted


# ── GET /settings/my-briefing ────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize(('frozen', 'saved'), [(True, False), (False, True)], ids=['frozen', 'not-frozen'])
def test_the_briefs_confirmed_email_is_shown_and_saved_only_without_the_freeze(freeze, frozen, saved):
    freeze(frozen)
    table = MagicMock()
    table.get_item.return_value = {'Item': {'pk': 'p', 'sk': 's', 'subscription_arn': 'arn:aws:sns:x',
                                            'email_status': EMAIL_PENDING, 'enabled': True, 'email': True}}
    with patch.object(briefing_subscription, 'confirmation_status', return_value=EMAIL_CONFIRMED):
        view = briefing_subscription.get_preferences(table, 'sub-ada', workspace=None)
    assert view['email_status'] == EMAIL_CONFIRMED
    assert table.put_item.called is saved


# ── GET /agents/plans, /agents/plans/<id> ────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize(('frozen', 'expired'), [(True, False), (False, True)], ids=['frozen', 'not-frozen'])
def test_a_stale_approved_plan_is_expired_only_without_the_freeze(freeze, frozen, expired):
    freeze(frozen)
    meta = {'plan_id': 'pl_1', 'status': plans_store.PLAN_APPROVED,
            'created_at': (NOW - plans_store.START_TTL - timedelta(minutes=1)).isoformat()}
    ended = {**meta, 'status': plans_store.PLAN_EXPIRED}
    with patch.object(plans_store, '_end_plan', return_value=ended) as end, \
            patch.object(plans_store, 'close_open_steps') as close:
        shown = plans_store.expire_if_stale(MagicMock(), meta, now=NOW, while_reading=True)
    assert shown == (ended if expired else meta)
    assert (end.called, close.called) == (expired, expired)


# ── GET /agents (an admin's deployment listing) ──────────────────────────────────────────────────────────────────

def _claimed(ensure: Any, monkeypatch: pytest.MonkeyPatch) -> tuple[bool, Any]:
    """``ensure``'s run (``agent_seed.ensure_default_agent`` or ``ensure_engineering_agents``) by an admin, its marker
    unset and its claim stood in (refused): whether it got as far as claiming, and what it answered."""
    monkeypatch.setattr(agent_seed, '_settled', set())
    caller = Caller(subject='sub-ada', username='ada', is_admin=True)
    with patch.object(agent_seed, '_settled_marker', return_value=False), \
            patch.object(agent_seed, '_claim', return_value=False) as claim:
        answer = ensure(MagicMock(name='agents'), caller, list)
    return claim.called, answer


@pytest.mark.parametrize(('frozen', 'claimed'), [(True, False), (False, True)], ids=['frozen', 'not-frozen'])
def test_the_default_agents_are_seeded_only_without_the_freeze_and_never_memoised_under_it(freeze, frozen, claimed,
                                                                                           monkeypatch):
    freeze(frozen)
    called, answer = _claimed(
        lambda table, caller, categories: agent_seed.ensure_default_agent(table, caller, categories, workspace=None),
        monkeypatch)
    assert answer is None
    assert called is claimed
    assert agent_seed._settled == set()   # neither path settled it: a listing after the freeze seeds


@pytest.mark.parametrize('frozen', [True, False], ids=['frozen', 'not-frozen'])
def test_the_engineering_agents_are_seeded_only_without_the_freeze(freeze, frozen, monkeypatch):
    freeze(frozen)
    called, _answer = _claimed(
        lambda table, caller, categories: agent_seed.ensure_engineering_agents(table, caller, categories,
                                                                               workspace=None),
        monkeypatch)
    assert called is not frozen


# ── GET /feature-requests/boards and the other board reads that seed ───────────────────────────────────────────────

@pytest.mark.parametrize(('frozen', 'workspace', 'writes'), WHERE_WRITES_GO_ON,
                         ids=['deployment-frozen', 'default-frozen', 'other-frozen', 'not-frozen'])
def test_a_scope_with_no_board_is_seeded_only_where_writes_go_on_and_the_read_answers(freeze, frozen, workspace,
                                                                                     writes):
    seeded = writes
    freeze(frozen)
    viewer = MagicMock(spec=BoardViewer, pool=POOL_APP, is_admin=False)
    scope = feature_boards_access.BoardScope(viewer, MagicMock(name='boards'), MagicMock, list,
                                             None if workspace is None else WorkspaceScope(workspace))
    board = {'board_id': 'brd_sales'}
    with patch.object(feature_boards_access, 'list_boards', return_value=[]), \
            patch.object(feature_boards_access, 'seed_if_empty', return_value=[board]) as seed, \
            patch.object(feature_boards_access, 'board_access', return_value='member'):
        listed = scope.boards()
    assert seed.called is seeded
    assert listed == ([board] if seeded else [])   # the read answers either way: no board while the seed waits
