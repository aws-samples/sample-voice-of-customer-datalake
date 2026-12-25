"""shared/'s spelling of the partitions the assistant stream reads directly ((B) slice 1, 7.233.00).

The stream (lambda/stream, TypeScript) cannot import shared/, so it spells search_feedback's day and by-id partitions
and get_source_run's run partition itself (lambda/stream/src/lib/workspace-keys.ts). Both suites read the same cases,
``voc-datalake/schemas/stream-read-keys-cases.json``: this one holds shared/'s builders to them, the stream's
workspace-keys.test.ts its own, so neither side can change a key alone.
"""
from __future__ import annotations

import json

import pytest

from shared.feedback_partitions import date_partition, feedback_id_partition
from shared.run_rows import source_run_partition
from shared.test.repo_paths import repo_root
from shared.ws_repo import WorkspaceScope

_CASES = json.loads((repo_root() / 'schemas' / 'stream-read-keys-cases.json').read_text(encoding='utf-8'))['cases']


def test_the_cases_cover_both_scopes():
    assert sorted(case['workspace'] is None for case in _CASES) == [False, True]


@pytest.mark.parametrize('case', _CASES, ids=lambda case: case['workspace'] or 'deployment')
def test_the_stream_reads_the_partitions_shared_builds(case):
    workspace = WorkspaceScope(case['workspace']) if case['workspace'] is not None else None
    built = (date_partition(workspace, case['day']), feedback_id_partition(workspace, case['feedback_id']),
             source_run_partition(workspace, case['source']))
    assert built == (case['date_partition'], case['feedback_id_partition'], case['source_run_partition'])
