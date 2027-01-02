"""(7.610.00) The OAuth consent's freeze guard, what it logs and its write: a consent the freeze lets through logs and
counts no refusal, and a freeze that cannot be read is counted once, by the refusal alone; under the freeze the write
holds only while the grant is as the check read it, so one that M3's step 5 routes to the marked workspace in between
(or one stored after a check that found none) is left as it is, the consent answering the freeze's retryable 503,
counted. Through the real route, on moto, as test_freeze_consent_replace.py (whose tests hold the grant's read: none
with no freeze, one under it)."""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import test_freeze_consent_replace as consent_tests
from test_freeze_consent_replace import MARKED, MOVING, OTHER, _consent_in_other, _grant, _stored

from shared import deployment_freeze, mcp_oauth_store

oauth, freeze = consent_tests.oauth, consent_tests.freeze   # (the fixtures, by their names)


def _counted_consent(oauth: Any, target: Any, name: str, replacement: Any) -> tuple[int, dict[str, Any],
                                                                                 list[tuple[Any, Any]]]:
    """The consent in OTHER with ``target.name`` replaced by ``replacement`` for it: its status, its body and every
    refusal the freeze logged and counted (its metric and reason)."""
    counted: list[tuple[Any, Any]] = []

    def logged(message: str, **fields: Any) -> bool:
        del message
        counted.append((fields.get('metric'), fields.get('reason')))
        return True

    with patch.object(target, name, replacement), patch.object(deployment_freeze, '_logged_closed', logged):
        status, body = _consent_in_other(oauth)
    return status, body, counted


def _consent_with(oauth: Any, between: Any) -> tuple[int, dict[str, Any], list[tuple[Any, Any]]]:
    """The consent with ``between`` run right after the freeze's check read the grant (before the write)."""
    real = mcp_oauth_store.replaced_grant

    def then(table: Any, token_id: str) -> tuple[bool, str | None]:
        checked = real(table, token_id)
        between()
        return checked

    return _counted_consent(oauth, mcp_oauth_store, 'replaced_grant', then)


def _consent_as_the_freeze_turns_unreadable(oauth: Any, freeze: Any) -> tuple[int, list[tuple[Any, Any]], int]:
    """The consent while the freeze stands for the middleware (which lets it through: OTHER is not the marked
    workspace), its cached answer then expiring and the freeze row unreadable for the handler's own check: its status,
    every refusal the freeze logged and counted, and how many times the freeze row was read."""
    from shared import mcp_oauth_consent_routes as routes
    from shared.test.freeze_fixtures import Clock
    clock = Clock()
    reads = freeze(True, RuntimeError('the freeze row could not be read'), mark=MARKED, clock=clock)
    pinned = routes.require_pin

    def then_expired(*args: Any, **kwargs: Any) -> Any:   # (after the middleware, before the handler's check)
        clock.now += deployment_freeze.CACHE_SECONDS + 1
        return pinned(*args, **kwargs)

    status, _body, counted = _counted_consent(oauth, routes, 'require_pin', then_expired)
    return status, counted, reads.count


def test_a_consent_the_handler_lets_through_logs_and_counts_no_refusal(oauth, freeze):
    """(voc-lead's 17:57 (1)) A consent that replaces nothing goes through whatever the freeze's read: the handler's
    check logs and counts nothing for it (no "the deployment's write is refused" line, no
    ``DeploymentFreezeUnreadable``). Two reads of the freeze row: the middleware's (the freeze standing), then the
    handler's (unreadable), the window the check is judged in."""
    assert _consent_as_the_freeze_turns_unreadable(oauth, freeze) == (200, [], 2)


def test_an_unreadable_freeze_is_counted_once_for_the_consent_it_refuses(oauth, freeze):
    """(voc-lead's 17:57 (1)) A consent replacing a grant while the freeze cannot be read is refused (fail closed) and
    the unreadable freeze counted once, by the refusal's own read, never a second time by a pre-check."""
    _grant(oauth, OTHER)
    status, counted, _reads = _consent_as_the_freeze_turns_unreadable(oauth, freeze)
    unreadable = [entry for entry in counted if entry[0] == 'DeploymentFreezeUnreadable']
    assert (status, len(unreadable)) == (503, 1)


#: The lost race's refusal, as the freeze logs and counts it.
COUNTED = [('DeploymentWriteRefused', 'moved_since_the_check')]


def test_under_the_freeze_a_grant_routed_to_the_marked_workspace_after_the_check_is_never_replaced(oauth, freeze):
    """A grant the check read in another workspace, routed by M3's step 5 to the marked one before the write, is left
    as routed: the write's condition fails, the consent answering the retryable 503, counted."""
    freeze(True, mark=MARKED)
    _grant(oauth, OTHER)

    def routed() -> None:   # (M3's step 5, between)
        oauth.world.projects.put_item(Item={**(_stored(oauth) or {}), 'workspace': MARKED})

    answer = _consent_with(oauth, routed)

    assert answer == (503, MOVING, COUNTED)
    assert (_stored(oauth) or {}).get('workspace') == MARKED   # left as routed


def test_under_the_freeze_a_grant_created_after_a_check_that_found_none_is_never_replaced(oauth, freeze):
    """A consent whose check found no grant writes only while there is still none: one stored in between (another
    consent's, or one M3 routed to the marked workspace) is left as stored, the consent answering the retryable 503."""
    freeze(True, mark=MARKED)

    answer = _consent_with(oauth, lambda: _grant(oauth, MARKED))

    assert answer == (503, MOVING, COUNTED)
    assert (_stored(oauth) or {}).get('workspace') == MARKED
