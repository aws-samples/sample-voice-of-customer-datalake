"""(7.603.00, precondition (f)) M3's verify of default's members (scripts/workspaces/migration_verify.py
``verify_members``): default's ``MEMBER#`` rows, read through the M2 store's real ``records`` on moto, are exactly the
deployment's groups' members to be, each with its groups' role; a member missing, one more, or a role that differs
refuses by count, never a sub; the hold renewed before each page."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from types import ModuleType
from typing import Any, Final

import pytest

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, copy_deployment, loaded_script
from shared.test.repo_paths import repo_root
from shared.workspace_members import Account

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_verify.py'
ADA: Final = Account(sub='sub-ada', email='ada@example.com', name='Ada', created=False)
EVE: Final = Account(sub='sub-eve', email='eve@example.com', name='Eve', created=False)


@pytest.fixture(scope='module')
def verify() -> Iterator[ModuleType]:
    yield from loaded_script('migration_verify', _SCRIPT, (*LOADED_BY_MIGRATE_COPY, 'migration_verify',
                                                           'migration_routes'))


@pytest.fixture
def deployment(verify: ModuleType) -> Iterator[Any]:
    """Default with Ada an admin and Eve an editor, as M2's members step leaves them, and the groups saying the same."""
    for found in copy_deployment(verify.m2, ()):
        for account, role in ((ADA, 'admin'), (EVE, 'editor')):
            found.workspaces.put_item(Item={'pk': f'WS#{found.ws}', 'sk': f'MEMBER#{account.sub}', 'role': role,
                                            'email': account.email, 'name': account.name})
        found.store = dataclasses.replace(found.store, members=lambda: [(ADA, 'admin'), (EVE, 'editor')],
                                          neither_group=lambda: 0)
        yield found


def _verify(verify: ModuleType, deployment: Any, renew: Any = lambda: True) -> dict[str, Any]:
    return verify.verify_members(deployment.store, deployment.ws, renew)


def test_defaults_members_are_the_groups_members_with_their_roles(verify, deployment):
    assert _verify(verify, deployment) == {'status': 'ready', 'summary': {
        'members_verified': 2, 'members_admin': 1, 'members_editor': 1, 'accounts_in_neither_group': 0}}


def test_a_member_missing_one_more_or_a_role_that_differs_refuses_by_count_never_by_sub(verify, deployment):
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MEMBER#sub-eve'})
    answer = _verify(verify, deployment)
    assert answer == {'status': 'refused', 'reason': 'members_differ', 'missing': 1, 'extra': 0, 'role_differs': 0}
    deployment.workspaces.put_item(Item={'pk': f'WS#{deployment.ws}', 'sk': 'MEMBER#sub-eve', 'role': 'admin'})
    assert _verify(verify, deployment).get('role_differs') == 1
    deployment.workspaces.put_item(Item={'pk': f'WS#{deployment.ws}', 'sk': 'MEMBER#sub-left', 'role': 'editor'})
    answer = _verify(verify, deployment)
    assert (answer.get('extra'), answer.get('role_differs')) == (1, 1)
    assert 'sub-' not in str(answer)


def test_the_hold_is_renewed_before_each_page_and_a_lost_one_stops(verify, deployment):
    calls: list[int] = []
    assert _verify(verify, deployment, lambda: (calls.append(1), True)[1]).get('status') == 'ready'
    assert len(calls) == 2   # before the one page, and before the answer that there is none
    assert _verify(verify, deployment, lambda: False) == {'status': 'refused', 'reason': 'lock_lost'}
