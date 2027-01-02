"""The document-review suites' world (test_document_review_routes.py, test_review_link_hashing.py): the two user
pools, private project ``p1`` of ``OWNER`` on a moto voc-projects, and its PR/FAQ's first version."""
from __future__ import annotations

from collections.abc import Generator, Mapping
from contextlib import contextmanager
from typing import Any

import pytest
from moto import mock_aws

from shared.test.moto_tables import create_pk_sk_table

BOARD_POOL = 'us-east-1_boardpool'
APP_POOL = 'us-east-1_testpool'
OWNER = {'sub': 'owner-sub', 'email': 'owner@corp.example', 'name': 'Olive Owner'}
#: The PR/FAQ's first version (a series of one until a suite adds another).
FIRST_DRAFT = {'pk': 'PROJECT#p1', 'sk': 'PRFAQ#d1', 'document_id': 'd1', 'document_type': 'prfaq', 'version': 1,
               'title': 'Launch (v1)', 'base_title': 'Launch', 'content': 'First draft of the launch.',
               'created_at': '2026-10-01T00:00:00+00:00'}
SHARE = '/projects/p1/documents/d1/share'


@contextmanager
def review_projects(monkeypatch: pytest.MonkeyPatch, members: Mapping[str, Any]) -> Generator[Any]:
    """The pools named in the environment and, inside ``mock_aws``, voc-projects holding ``p1``'s META (private,
    ``OWNER``'s, ``members``) and ``FIRST_DRAFT``; yields the table."""
    monkeypatch.setenv('BOARD_USER_POOL_ID', BOARD_POOL)
    monkeypatch.setenv('APP_USER_POOL_ID', APP_POOL)
    with mock_aws():
        projects = create_pk_sk_table('projects')
        projects.put_item(Item={'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1', 'name': 'P',
                                'owner_sub': OWNER['sub'], 'visibility': 'private', 'members': dict(members)})
        projects.put_item(Item=FIRST_DRAFT)
        yield projects
