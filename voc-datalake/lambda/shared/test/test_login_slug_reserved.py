"""The slug ``login`` reserved (8.00.00, docs/feature-requests.md "Workspace boards").

``/board/login/…`` is always the board pool's sign-in (frontend/src/pages/Board/boardHost.ts ``boardPlace``), so a
workspace slugged ``login`` would have no public board page: no create may take it. A workspace that already holds it
(made before this release) keeps its slug, so its address still works (its boards' missing share link is pinned in
lambda/api/test/test_feature_boards_public_workspace.py). One case per test.
"""
import pytest

from shared.exceptions import ValidationError
from shared.feature_boards_store import RESERVED_SLUGS
from shared.platform_workspaces import parse_new_workspace
from shared.workspace_ids import BOARD_SIGN_IN_SLUG, RESERVED_WORKSPACE_SLUGS, is_workspace_slug


def test_a_create_with_the_slug_login_is_refused_as_reserved():
    with pytest.raises(ValidationError, match=r'^slug "login" is reserved: choose another$'):
        parse_new_workspace({'name': 'Login', 'slug': 'login'})


def test_a_slug_that_only_starts_with_login_may_still_be_created():
    assert parse_new_workspace({'name': 'Login team', 'slug': 'login-team'}).slug == 'login-team'


def test_an_existing_workspace_with_the_slug_login_still_has_an_address():
    assert is_workspace_slug('login')


def test_no_workspace_create_takes_the_board_sign_in_slug():
    assert BOARD_SIGN_IN_SLUG in RESERVED_WORKSPACE_SLUGS


def test_no_board_takes_the_board_sign_in_slug_either():
    assert BOARD_SIGN_IN_SLUG in RESERVED_SLUGS
