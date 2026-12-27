"""voc-workspace-delete and the quarantine (8.00.00, G210; TENETS.md D5): a deleted workspace's quarantined messages
(``ws/{ws}/quarantine/``, shared/quarantine.py) go with every other object under its ``ws/{ws}/``, every version and
delete marker; another workspace's and the deployment's (``quarantine/``) stay, on moto."""
from __future__ import annotations

from typing import Final

from jobs.workspace_delete.test.conftest import BUCKET, OTHER, WS, run_to_the_end, seed_requested_delete

MESSAGE: Final = 'quarantine/web/2026/01/01/f1/0123456789abcdef.json'


def _versions(world, prefix: str) -> int:
    page = world.s3.list_object_versions(Bucket=BUCKET, Prefix=prefix)
    return len(page.get('Versions') or []) + len(page.get('DeleteMarkers') or [])


def test_the_deleted_workspaces_quarantine_goes_whole_and_no_other_place_is_touched(world):
    event = seed_requested_delete(world)
    places = {'deleted': f'ws/{WS}/{MESSAGE}', 'other': f'ws/{OTHER}/{MESSAGE}', 'deployment': MESSAGE}
    for key in places.values():
        for body in (b'{"v": 1}', b'{"v": 2}'):
            world.s3.put_object(Bucket=BUCKET, Key=key, Body=body)
    world.s3.delete_object(Bucket=BUCKET, Key=places['deleted'])  # (a delete marker over two versions)

    assert run_to_the_end(world, event)[-1]['status'] == 'completed'

    assert _versions(world, f'ws/{WS}/quarantine/') == 0
    assert (_versions(world, places['other']), _versions(world, places['deployment'])) == (2, 2)
