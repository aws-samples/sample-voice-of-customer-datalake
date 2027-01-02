"""A project's prioritization row count (8.00.00, G232; shared/prioritization_row_counts.py, api/projects_handler.py)
against a real DynamoDB implementation, with other projects' rows on the board: the compose's bound and the default
row's delete fence read one count row, moved in the same transactions as the rows, never a walk of the board's whole
``ROW#`` keyspace (which past about 250 large rows a page failed every project's compose and delete at once)."""
from unittest.mock import patch

from moto import mock_aws
from moto_helpers import pk_sk_table
from test_projects_prioritization_row_lifecycle_moto import PARTITION, _call, _seeded_project

import projects_handler
from projects_handler import MAX_ROWS_PER_PROJECT


def _other_projects_rows(aggregates, count: int) -> None:
    """``count`` rows of other projects, each sorting before p1's, as a busy board holds."""
    for n in range(count):
        aggregates.put_item(Item={'pk': PARTITION, 'sk': f'ROW#a{n:04d}', 'row_id': f'a{n:04d}',
                                  'project_id': f'other{n % 7}', 'document_ids': ['x'], 'is_default': False})


def _count(aggregates) -> int | None:
    item = aggregates.get_item(Key={'pk': PARTITION, 'sk': 'ROWCOUNT#p1'}, ConsistentRead=True).get('Item')
    return None if item is None else int(item['rows'])


def _compose(aggregates, projects, lambda_context):
    return _call(aggregates, projects, lambda_context, 'POST', '/projects/prioritization/rows/compose',
                 {'project_id': 'p1', 'document_ids': ['d1']})


@mock_aws
def test_a_missing_count_is_computed_once_then_moved_by_each_compose(lambda_context):
    aggregates, projects = pk_sk_table('aggr'), _seeded_project(pk_sk_table('projects'))
    _other_projects_rows(aggregates, 30)
    aggregates.put_item(Item={'pk': PARTITION, 'sk': 'ROW#p1-old', 'row_id': 'p1-old', 'project_id': 'p1',
                              'document_ids': ['d1'], 'is_default': False})

    status, _ = _compose(aggregates, projects, lambda_context)
    assert status == 200
    assert _count(aggregates) == 2, "the stored row plus the new one, other projects' rows not counted"

    walk = patch.object(projects_handler, '_project_row_sort_keys', side_effect=AssertionError('walked the board'))
    with walk:
        status, _ = _compose(aggregates, projects, lambda_context)
    assert status == 200
    assert _count(aggregates) == 3


@mock_aws
def test_the_bound_is_the_count_not_the_boards_rows(lambda_context):
    """A stored count at the bound refuses, whatever the board holds; other projects' rows never spend it."""
    aggregates, projects = pk_sk_table('aggr'), _seeded_project(pk_sk_table('projects'))
    _other_projects_rows(aggregates, MAX_ROWS_PER_PROJECT + 5)
    aggregates.put_item(Item={'pk': PARTITION, 'sk': 'ROWCOUNT#p1', 'project_id': 'p1',
                              'rows': MAX_ROWS_PER_PROJECT - 1})

    first, _ = _compose(aggregates, projects, lambda_context)
    second, body = _compose(aggregates, projects, lambda_context)

    assert (first, second) == (200, 409)
    assert str(MAX_ROWS_PER_PROJECT) in body['error']
    assert _count(aggregates) == MAX_ROWS_PER_PROJECT


@mock_aws
def test_a_compose_racing_to_the_bound_is_refused_by_the_transaction(lambda_context):
    """The count read said one row under the bound; another compose took the last place before this one's
    transaction: its condition, not a prior read, refuses it, and no row is written."""
    aggregates, projects = pk_sk_table('aggr'), _seeded_project(pk_sk_table('projects'))
    aggregates.put_item(Item={'pk': PARTITION, 'sk': 'ROWCOUNT#p1', 'project_id': 'p1',
                              'rows': MAX_ROWS_PER_PROJECT - 1})
    real = projects_handler._project_row_count

    def read_then_race(table, project_id):
        seen = real(table, project_id)
        aggregates.update_item(Key={'pk': PARTITION, 'sk': 'ROWCOUNT#p1'}, UpdateExpression='SET #r = :full',
                               ExpressionAttributeNames={'#r': 'rows'},
                               ExpressionAttributeValues={':full': MAX_ROWS_PER_PROJECT})
        return seen

    with patch.object(projects_handler, '_project_row_count', side_effect=read_then_race):
        status, _ = _compose(aggregates, projects, lambda_context)

    assert status == 409
    assert not [item for item in aggregates.scan()['Items'] if str(item['sk']).startswith('ROW#')]


@mock_aws
def test_the_default_row_create_and_its_delete_move_the_count(lambda_context):
    aggregates, projects = pk_sk_table('aggr'), _seeded_project(pk_sk_table('projects'))
    _other_projects_rows(aggregates, 12)
    _, created = _call(aggregates, projects, lambda_context, 'POST', '/projects/prioritization/rows',
                       {'project_id': 'p1'})
    again, _ = _call(aggregates, projects, lambda_context, 'POST', '/projects/prioritization/rows',
                     {'project_id': 'p1'})
    assert again == 200
    assert _count(aggregates) == 1, 'an idempotent second ask counts nothing'

    default_row = created['row']['row_id']
    refused, body = _call(aggregates, projects, lambda_context, 'DELETE',
                          f'/projects/prioritization/rows/{default_row}')
    assert refused == 409
    assert 'only row' in body['error']

    _compose(aggregates, projects, lambda_context)
    allowed, _ = _call(aggregates, projects, lambda_context, 'DELETE',
                       f'/projects/prioritization/rows/{default_row}')
    assert allowed == 200
    assert _count(aggregates) == 1


@mock_aws
def test_a_composed_rows_delete_never_walks_the_board(lambda_context):
    """review 8.00.00 documents-03: a project with no stored count (prioritised before 8.00.00) deletes its composed
    rows without the board's walk, which fails on a board too large to walk; the next compose counts what is left."""
    aggregates, projects = pk_sk_table('aggr'), _seeded_project(pk_sk_table('projects'))
    for row_id in ('p1-a', 'p1-b'):
        aggregates.put_item(Item={'pk': PARTITION, 'sk': f'ROW#{row_id}', 'row_id': row_id, 'project_id': 'p1',
                                  'document_ids': ['d1'], 'is_default': False})

    with patch.object(projects_handler, '_project_row_sort_keys', side_effect=AssertionError('walked the board')):
        status, _ = _call(aggregates, projects, lambda_context, 'DELETE', '/projects/prioritization/rows/p1-a')
    assert status == 200
    assert _count(aggregates) is None

    _compose(aggregates, projects, lambda_context)
    assert _count(aggregates) == 2, 'the row left plus the new one'
