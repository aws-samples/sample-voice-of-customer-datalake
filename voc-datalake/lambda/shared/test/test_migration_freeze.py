"""``shared/migration_freeze.py``: 3h-M3s-1, the migration's freeze row (docs/multi-workspace.md, "The scheduled
jobs"): one strongly consistent read of its key, its keys only; a failed read raises, never read as not frozen."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from shared.migration_freeze import FREEZE_KEY, FREEZE_PARTITION, FREEZE_READ_ATTRIBUTES, deployment_frozen
from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root


def _table(response: dict) -> MagicMock:
    table = MagicMock()
    table.get_item.return_value = response
    return table


def test_the_row_set_is_the_freeze_and_it_is_read_strongly_consistent_its_keys_only():
    table = _table({'Item': {'pk': 'MIGRATION#freeze', 'sk': 'freeze'}})
    assert deployment_frozen(table) is True
    table.get_item.assert_called_once_with(Key={'pk': 'MIGRATION#freeze', 'sk': 'freeze'}, ConsistentRead=True,
                                           ProjectionExpression='pk, sk')


@pytest.mark.parametrize('response', [{}, {'Item': {}}, {'Item': None}], ids=['no-row', 'empty', 'none'])
def test_no_row_is_not_frozen(response):
    assert deployment_frozen(_table(response)) is False


def test_a_failed_read_raises_never_read_as_not_frozen():
    table = MagicMock()
    table.get_item.side_effect = ClientError({'Error': {'Code': 'AccessDeniedException'}}, 'GetItem')
    with pytest.raises(ClientError):
        deployment_frozen(table)


def test_a_callers_change_to_the_key_never_reaches_the_module():
    table = _table({})
    deployment_frozen(table)
    table.get_item.call_args.kwargs['Key']['pk'] = 'WS#x'
    assert FREEZE_KEY == {'pk': 'MIGRATION#freeze', 'sk': 'freeze'}


@pytest.fixture(scope='module')
def families():
    yield from loaded_script('migration_families', repo_root() / 'scripts' / 'workspaces' / 'migration_families.py',
                             ('migration_families',))


def test_the_row_is_a_kept_control_row_to_m1s_families_so_m3s_recheck_under_it_passes(families):
    """M3 checks the preconditions again under its own freeze: an unplaced row there would refuse M3 by its own row."""
    form = families.classify('voc-workspaces', FREEZE_PARTITION, FREEZE_KEY['sk'])
    assert form is not None
    assert (form.family, form.kind, form.personal) == ('control', families.KEPT, False)
    # Exactly this row: no other partition, no other sort key under it.
    for pk, sk in (('MIGRATION#other', 'freeze'), (FREEZE_PARTITION, 'x'), (FREEZE_PARTITION, 'freeze#x')):
        other = families.classify('voc-workspaces', pk, sk)
        assert other is not None
        assert other.kind == families.UNPLACED, (pk, sk)


def test_the_key_is_a_control_plane_row_never_a_workspaces_and_lockstep_with_the_grant():
    """LOCKSTEP with lib/utils/workspace-resolution-grants.ts: the grant holds GetItem to this partition and these
    attributes, so a change here without the grant would be AccessDenied on every tick."""
    assert FREEZE_KEY['pk'] == FREEZE_PARTITION
    assert not FREEZE_PARTITION.startswith('WS#')
    grants = (repo_root() / 'lib' / 'utils' / 'workspace-resolution-grants.ts').read_text()
    assert f"MIGRATION_FREEZE_PARTITION = '{FREEZE_PARTITION}';" in grants
    names = ', '.join(f"'{name}'" for name in FREEZE_READ_ATTRIBUTES)
    assert f'MIGRATION_FREEZE_READ_ATTRIBUTES = [{names}] as const;' in grants
