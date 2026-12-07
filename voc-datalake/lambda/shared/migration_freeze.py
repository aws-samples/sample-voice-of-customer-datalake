"""The migration's freeze (docs/multi-workspace.md, "The cut-over mark", step 1, and "The scheduled jobs").

M3 freezes the deployment before its cut-over: it takes the migration lock and writes one row in voc-workspaces,
``MIGRATION#freeze`` / ``freeze``, which it removes when default opens to writes or a rollback lifts the freeze.
While the row is there, every scheduled job of the deployment's scope skips **the deployment's branch**, never a
workspace's: the schedules are shared, one rule per job or plugin that fans out to the deployment and to each
workspace, and after the mark the deployment has no branch at all (default runs as one of the workspaces).

Only M3 writes the row: scripts/workspaces/migrate_cutover.py's freeze (7.431.00), which runs only as part of the
whole cut-over, under one hold of the migration lock (its command line refuses ``freeze --apply`` until that one
process is built), and ``unfreeze``, which lifts M3's own row before any mark. Until a cut-over runs, nothing sets
it, and no job skips anything in production. A reader holds GetItem on this one key, its keys only (lib/utils/workspace-resolution-grants.ts
``grantMigrationFreezeRead``, LOCKSTEP with ``FREEZE_READ_ATTRIBUTES``).
"""
from __future__ import annotations

from typing import Any, Final

#: The freeze row's partition in voc-workspaces (a control-plane row, never a workspace's ``WS#…``).
FREEZE_PARTITION: Final = 'MIGRATION#freeze'
FREEZE_KEY: Final = {'pk': FREEZE_PARTITION, 'sk': 'freeze'}
#: What a reader reads of the row: its keys alone (its presence is the freeze).
FREEZE_READ_ATTRIBUTES: Final = ('pk', 'sk')


def deployment_frozen(workspaces: Any) -> bool:
    """Whether M3's freeze row is set: one strongly consistent GetItem of its key, its keys only. A failed read raises
    (never read as not frozen: a job that cannot tell skips nothing silently, it fails and is retried)."""
    response = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,
                                   ProjectionExpression=', '.join(FREEZE_READ_ATTRIBUTES))
    return bool(response.get('Item'))
