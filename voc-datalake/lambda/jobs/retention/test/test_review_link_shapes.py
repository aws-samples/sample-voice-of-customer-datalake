"""voc-retention and the two stored shapes of a review link (8.00.00, G78; docs/document-review.md -> Storage).

A link made since 8.00.00 is keyed by its id's hash (``shk_…``); one made before keeps its id (``shr_…``) in its keys
until it expires (no migration). An erasure by email reaches both through the link registries, and no record it writes
names either id (only ``link_digest``, the same for both shapes).
"""
from __future__ import annotations

import json

import pytest

from jobs.retention.test.conftest import PROJECTS_TABLE
from jobs.retention.test.test_deployment_project_erasure import _deployment_records
from jobs.retention.test.test_project_erasure import (
    DEP_LIVE,
    REVIEWER,
    SERIES,
    STAMP,
    _erase_by_email,
    _row,
    _seed_deployment,
)
from shared.project_keys import deployment_link_registry_key, review_link_key
from shared.review_share_audience import link_digest, share_key_id

LEGACY = 'shr_' + '6' * 32


@pytest.fixture(autouse=True)
def projects_env(monkeypatch):
    monkeypatch.setenv('PROJECTS_TABLE', PROJECTS_TABLE)


def _legacy_link(aws) -> None:
    """A deployment link made before 8.00.00, admitting the reviewer: its row and its registry row keyed by its id."""
    aws['projects'].put_item(Item={**review_link_key(LEGACY, workspace=None), 'share_id': LEGACY,
                                   'project_id': DEP_LIVE, 'series_id': SERIES['series_id'], 'revoked': False,
                                   'expires_at_epoch': 4_000_000_000,
                                   'audience': {'mode': 'list', 'emails': [REVIEWER], 'domains': []}})
    aws['projects'].put_item(Item={**deployment_link_registry_key(LEGACY), 'project_id': DEP_LIVE,
                                   'series_id': SERIES['series_id'], 'created_at': STAMP})


def test_an_erasure_reaches_a_new_link_and_a_legacy_raw_keyed_one(aws, worker_context):
    links = _seed_deployment(aws)
    _legacy_link(aws)

    _erase_by_email(aws, worker_context)

    assert all(share['share_id'].startswith('shk_') for share in links.values())
    for share_id in [*(share['share_id'] for share in links.values()), LEGACY]:
        assert REVIEWER not in json.dumps(_row(aws, review_link_key(share_id, workspace=None))['audience'])


def test_no_record_names_either_id_only_the_same_digest_for_both_shapes(aws, worker_context):
    links = _seed_deployment(aws)
    _legacy_link(aws)

    _erase_by_email(aws, worker_context)

    text = json.dumps(list(_deployment_records(aws).values()), default=str)
    assert LEGACY not in text
    assert link_digest(LEGACY) in text   # the record's key names the link by its digest (project_people.py)
    assert not any(share['share_id'] in text for share in links.values())
    assert link_digest(LEGACY) == link_digest(share_key_id(LEGACY))
