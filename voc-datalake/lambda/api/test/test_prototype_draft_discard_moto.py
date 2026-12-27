"""A prototype draft's Discard deletes its object and records the delete (8.00.00; docs/prototype-builder.md, part 2;
TENETS.md D5: a workspace artifact's delete is real and recorded).

Through the real handler against moto (the drafts' world of test_prototype_drafts_moto.py), by both routes that
discard: the draft DELETE (the MCP tool's) and the job DELETE the page uses on a draft job. Before 8.00.00 both deleted
the job row only and the draft's HTML stayed in the bucket until the project's delete.
"""
from unittest.mock import patch

import pytest
from test_prototype_drafts_moto import BUCKET, DRAFT_ID, EDITOR, PROJECT, World, _two_versions, world

from shared.prototypes import prototype_draft_s3_key

__all__ = ['world']  # the drafts' world this file's cases run in

DRAFT_KEY = prototype_draft_s3_key(PROJECT, DRAFT_ID, workspace=None)


def _delete_records(world: World) -> list[dict]:
    return [row for row in world.projects.scan()['Items'] if row['pk'] == 'AUDIT#delete']


def _discard_paths(document_id: str) -> dict[str, str]:
    return {'draft': f'/projects/{PROJECT}/prototypes/{document_id}/drafts/{DRAFT_ID}',
            'job': f'/projects/{PROJECT}/jobs/{DRAFT_ID}'}


@pytest.mark.parametrize('route', ['draft', 'job'])
def test_a_discard_deletes_every_version_of_the_drafts_object_and_records_the_delete(world, route):
    _, v2 = _two_versions(world)
    world.draft(v2)
    assert DRAFT_KEY in world.object_keys()

    assert world.call(EDITOR, 'DELETE', _discard_paths(v2['document_id'])[route]) == (200, {'success': True})

    assert DRAFT_KEY not in world.object_keys()
    assert world.s3.list_object_versions(Bucket=BUCKET, Prefix=DRAFT_KEY).get('Versions', []) == []
    assert world.jobs.scan()['Items'] == []
    [record] = _delete_records(world)
    assert (record['kind'], record['sk'], record['target'], record['actor']) == (
        'prototype_draft', f'prototype_draft#{PROJECT}#{DRAFT_ID}', {'project_id': PROJECT, 'draft_id': DRAFT_ID},
        {'sub': EDITOR['sub'], 'kind': 'user'})
    # The saved versions' objects stay.
    assert all(world.html(doc['document_id']) for doc in world.prototype_rows())


def test_a_discard_asked_again_writes_one_record(world):
    _, v2 = _two_versions(world)
    world.draft(v2)
    path = _discard_paths(v2['document_id'])['job']

    assert world.call(EDITOR, 'DELETE', path) == (200, {'success': True})
    world.draft(v2)  # the row back, as a retry after a lost answer finds it (its object put again too)
    assert world.call(EDITOR, 'DELETE', path) == (200, {'success': True})

    assert len(_delete_records(world)) == 1
    assert DRAFT_KEY not in world.object_keys()


def test_the_job_delete_of_a_job_that_is_no_draft_deletes_no_object_and_records_nothing(world):
    _, v2 = _two_versions(world)
    world.draft(v2)
    world.jobs.put_item(Item={'pk': f'PROJECT#{PROJECT}', 'sk': 'JOB#job_00000000000000bb',
                              'job_id': 'job_00000000000000bb', 'job_type': 'build_prototype', 'status': 'completed'})

    assert world.call(EDITOR, 'DELETE', f'/projects/{PROJECT}/jobs/job_00000000000000bb') == (200, {'success': True})

    assert DRAFT_KEY in world.object_keys()
    assert _delete_records(world) == []


def test_a_discard_whose_record_cannot_be_written_deletes_nothing(world):
    from shared import prototype_draft_discard

    _, v2 = _two_versions(world)
    world.draft(v2)

    with patch.object(prototype_draft_discard, 'record_delete_once', side_effect=RuntimeError('audit down')):
        status, _ = world.call(EDITOR, 'DELETE', _discard_paths(v2['document_id'])['draft'])

    assert status == 500
    assert DRAFT_KEY in world.object_keys()
    assert [row['job_id'] for row in world.jobs.scan()['Items']] == [DRAFT_ID]
