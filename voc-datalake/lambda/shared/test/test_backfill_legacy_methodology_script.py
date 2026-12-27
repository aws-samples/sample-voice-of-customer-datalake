"""``scripts/projects/backfill_legacy_methodology.py`` (8.00.00, G175): every research report, PR/FAQ, PRD and prototype
made before 6.04.00 (no methodology block) gets the legacy block, dry by default, idempotent, never over a block and
never on any other row. Against moto; the script is loaded by path (``scripts/`` is not a package)."""
import sys
from argparse import Namespace
from collections.abc import Iterator
from typing import Any, Final
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.methodology import legacy_block
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'projects' / 'backfill_legacy_methodology.py'
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
BLOCK: Final = {'step': 'prd', 'skipped': [], 'warnings': [], 'evidence': 4}
#: The legacy documents (no block), in both scopes, and the rows a run must never touch.
LEGACY: Final = [
    {'pk': 'PROJECT#p1', 'sk': 'PRD#d1', 'content': 'old prd'},
    {'pk': 'PROJECT#p1', 'sk': 'PRFAQ#d2', 'content': 'old prfaq'},
    {'pk': 'PROJECT#p1', 'sk': 'RESEARCH#r1', 'content': 'old research'},
    {'pk': f'WS#{WS}#PROJECT#p2', 'sk': 'PROTOTYPE#t1', 'content': 'old prototype'},
]
KEPT: Final = [
    {'pk': 'PROJECT#p1', 'sk': 'PRD#d3', 'methodology': BLOCK},
    {'pk': 'PROJECT#p1', 'sk': 'META', 'name': 'Atlas'},
    {'pk': 'PROJECT#p1', 'sk': 'PERSONA#pe1', 'name': 'Ada'},
    {'pk': 'PROJECT#p1', 'sk': 'DOC#c1', 'document_type': 'custom'},
    {'pk': 'PROJECT#p1#DOCUMENTS', 'sk': 'PRD#d1'},
    {'pk': 'DOCUMENT_VERSIONS#PROJECT#p1', 'sk': 'PRD#x'},
    {'pk': 'WS#bad#PROJECT#p3', 'sk': 'PRD#d9'},
]


@pytest.fixture(scope='module')
def script():
    module = load_module_from_path('backfill_legacy_methodology', _SCRIPT)
    try:
        yield module
    finally:
        sys.modules.pop(module.__name__, None)


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        projects = create_pk_sk_table('test-projects')
        for row in (*LEGACY, *KEPT):
            projects.put_item(Item=row)
        yield projects


def _rows(table: Any) -> dict[tuple[str, str], dict]:
    return {(row['pk'], row['sk']): row for row in table.scan()['Items']}


def _apply(operator: str = 'ops-role') -> Namespace:
    return Namespace(apply=True, operator=operator)


def test_the_dry_run_counts_the_legacy_documents_by_kind_and_writes_nothing(script, table):
    before = _rows(table)
    text = script.act(table, Namespace(apply=False, operator=None))
    assert text == ('4 documents without a methodology block (1 prd, 1 prfaq, 1 prototype, 1 research); dry run, '
                    'nothing written')
    assert _rows(table) == before


def test_apply_marks_each_legacy_document_and_only_adds_its_block(script, table):
    before = _rows(table)
    text = script.act(table, _apply())
    after = _rows(table)
    assert text.endswith('4 marked legacy, 0 left (a block there by then, or the row gone); run by ops-role')
    steps = {'PRD#d1': 'prd', 'PRFAQ#d2': 'prfaq', 'RESEARCH#r1': 'research', 'PROTOTYPE#t1': 'prototype'}
    for row in LEGACY:
        key = (row['pk'], row['sk'])
        assert after[key] == {**before[key], 'methodology': legacy_block(steps[row['sk']])}
        assert after[key]['methodology']['legacy'] is True
    for row in KEPT:
        assert after[(row['pk'], row['sk'])] == before[(row['pk'], row['sk'])]


def test_a_second_run_marks_none(script, table):
    script.act(table, _apply())
    once = _rows(table)
    assert script.act(table, _apply()).startswith('0 documents without a methodology block (none)')
    assert _rows(table) == once


def test_a_block_written_meanwhile_is_left_and_counted(script, table):
    found = script.find(table)
    table.update_item(Key={'pk': 'PROJECT#p1', 'sk': 'PRD#d1'}, UpdateExpression='SET methodology = :b',
                      ExpressionAttributeValues={':b': BLOCK})
    script.mark(table, found)
    assert (found.marked, found.left) == (3, 1)
    assert _rows(table)[('PROJECT#p1', 'PRD#d1')]['methodology'] == BLOCK


def test_any_other_write_error_stops_the_run(script, table):
    found = script.find(table)
    refused = ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'no'}}, 'UpdateItem')
    with patch.object(table, 'update_item', side_effect=refused), pytest.raises(ClientError):
        script.mark(table, found)


def test_apply_needs_an_operator_id(script):
    with pytest.raises(SystemExit):
        script.main(['--apply', '--operator', 'ada@example.com', '--projects-table', 'voc-projects'])
