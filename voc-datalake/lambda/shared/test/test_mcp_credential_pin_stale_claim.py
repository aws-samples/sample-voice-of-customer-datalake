"""shared/mcp_workspace_pin.py ``require_pin`` on a stale claim (7.268.00's review): a claim that names another
workspace where the project is not (its ``META`` gone) is the pin's one 404, never ``PIN_ELSEWHERE``. The other
workspace's own check refusing it (NotFoundError) means the maker cannot view it there, so nothing tells them a project
exists elsewhere. In a file of its own so test_mcp_credential_pin.py's accepted cases keep their digests; its fixtures
and helpers are reused from there.
"""
from __future__ import annotations

import pytest

from shared import mcp_workspace_pin as pin
from shared.exceptions import NotFoundError
from shared.project_access import Caller
from shared.test.test_mcp_credential_pin import (  # noqa: F401  (fixtures are used by name)
    MAKER,
    MISSING,
    A,
    B,
    _claim,
    _context,
    flipped,
    member_of_b,
    table,
)


@pytest.mark.usefixtures('flipped')
def test_a_stale_claim_naming_another_workspace_is_the_pins_one_404_not_pin_elsewhere(request):
    # The imported fixtures by name (a parameter would shadow the import).
    projects = request.getfixturevalue('table')
    asked = request.getfixturevalue('member_of_b')
    # MISSING's claim names B, the maker is an editor of B, but no META of it is in B (the claim outlived it).
    projects.put_item(Item=_claim(MISSING, B))
    with pytest.raises(NotFoundError) as raised:
        pin.require_pin(projects, MISSING, Caller(subject=MAKER), _context(A), public_error='Failed to create the token')
    assert (str(raised.value), raised.value.code) == ('Project not found', pin.PIN_NOT_FOUND_CODE)
    # B's own check ran (its membership was asked), and it found nothing there.
    assert asked == [(B.ws, MAKER)]
