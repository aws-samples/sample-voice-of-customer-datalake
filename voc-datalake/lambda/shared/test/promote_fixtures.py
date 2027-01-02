"""A board promote with its collaborators stubbed, for the suites that test one step of it
(shared/feature_requests_promote.py ``promote``)."""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import ExitStack
from typing import Any
from unittest.mock import MagicMock, patch

from shared import feature_requests_promote as promote_module


def promote_with(stubs: Mapping[str, Any], tables: tuple[Any, Any] = (None, None)) -> dict[str, Any]:
    """Request ``fr_1`` promoted into ``proj_1`` by ``sub-ada``, the deployment's, on ``tables`` (requests,
    participants): the requests list found, each member added, the link and the request's update written, no list
    read back, then each of ``stubs`` (a collaborator's name: its stand-in) over those; the promote's answer."""
    defaults: dict[str, Any] = {
        '_requests_list': MagicMock(return_value={'list_id': 'lst_0123456789abcdef'}),
        'add_member': MagicMock(return_value=True),
        'link_while_project_stands': MagicMock(return_value=True),
        'update_request': MagicMock(return_value={'request_id': 'fr_1'}),
        'get_list': MagicMock(return_value=None),
    }
    with ExitStack() as stack:
        for name, stand_in in {**defaults, **stubs}.items():
            stack.enter_context(patch.object(promote_module, name, stand_in))
        return promote_module.promote(*tables, {'request_id': 'fr_1'}, {}, 'proj_1', {}, 'sub-ada', workspace=None)
