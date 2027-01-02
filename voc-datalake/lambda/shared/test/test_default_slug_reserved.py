"""The slug ``default`` reserved (7.110.00, docs/multi-workspace.md "The migration into `default`", slice M0b).

No create may take ``default`` from now on: it is kept for the workspace a migrated deployment's data moves into. A
workspace that already holds it (made before this release) keeps working: its slug is still an address a workspace
may have, so its links and its flows that carry the slug go on as before. One case per test.
"""
import pytest

from engineering.connectors import github_apps
from shared.exceptions import ValidationError
from shared.member_notice import workspace_link
from shared.platform_workspaces import parse_new_workspace
from shared.workspace_ids import is_workspace_slug


def test_a_create_with_the_slug_default_is_refused_as_reserved():
    with pytest.raises(ValidationError, match=r'^slug "default" is reserved: choose another$'):
        parse_new_workspace({'name': 'Default', 'slug': 'default'})


def test_a_slug_that_only_starts_with_default_may_still_be_created():
    assert parse_new_workspace({'name': 'Defaults', 'slug': 'default-team'}).slug == 'default-team'


def test_an_existing_workspace_with_the_slug_default_still_has_an_address():
    assert is_workspace_slug('default')


def test_the_member_notice_of_an_existing_default_workspace_links_to_it():
    assert workspace_link('https://voc.example.com/', 'default') == 'https://voc.example.com/workspace/default/'


def test_a_github_app_flow_started_in_an_existing_default_workspace_keeps_its_slug():
    assert github_apps.parse_workspace('default') == 'default'
