"""py_stored_attrs finds planted written-never-read attributes and stays quiet on read ones."""
from __future__ import annotations

import pytest
from audit_common import CDK_DIR
from py_stored_attrs import expression_reads, findings, main

from conftest import TreeMaker

STORE = '''
import json
from boto3.dynamodb.conditions import Attr

def save(table, run, logger):
    table.put_item(Item={'pk': 'RUN', 'sk': run.id, 'status': run.status, 'orphan_field': 1,
                         'served_field': 2, 'search_blob': run.text.lower()})
    logger.info('saved', extra={'log_only_field': 1})
    table.put_item(Item=_row(run))
    _write(table, Change({'approved_at_x': 'now'}))
    table.update_item(Key={'pk': 'RUN'}, UpdateExpression='SET finished_mark = :t, counter = counter + :one',
                      ConditionExpression='attribute_exists(pk) AND window_key = :w')
    lambda_client.invoke(Payload=json.dumps({'payload_field': 1}))
    return {'response_field': True}

def _row(run):
    return {'pk': 'X', 'built_field': 1}

def _write(table, change):
    table.update_item(**change.kwargs())

def view(item):
    return {'status': item.get('status'), 'counter': item['counter']}

def search(table, q):
    return table.scan(FilterExpression=Attr('search_blob').contains(q))
'''
SPA = "export const Schema = z.object({ served_field: z.number() })\n"


@pytest.fixture
def result(make_tree: TreeMaker) -> dict[str, str]:
    root = make_tree({'lambda/shared/runs_store.py': STORE, 'frontend/src/api/runsApi.ts': SPA,
                      'lambda/shared/test/test_runs_store.py': "assert item['orphan_field'] == 1\n"})
    found, _, _ = findings(root)
    return {f.key: f.kind for f in found}


def test_planted_unread_attributes_are_found(result: dict[str, str]) -> None:
    assert sorted(result) == [f'lambda/shared/runs_store.py::{name}' for name in (
        'approved_at_x', 'built_field', 'finished_mark', 'orphan_field')]   # a TEST reading orphan_field does not count


def test_read_attributes_and_non_item_dicts_stay_quiet(result: dict[str, str]) -> None:
    for quiet in ('status', 'served_field', 'search_blob', 'counter', 'window_key', 'log_only_field',
                  'payload_field', 'response_field'):
        assert not [k for k in result if k.endswith(f'::{quiet}')], quiet


HELPER_STORE = '''
def transact_rows(table, entries):
    table.meta.client.transact_write_items(TransactItems=entries)

def save(table, run):
    snapshot = {'pk': 'RUN', 'sk': run.id, 'snapshot_only': 1}
    transaction = [{'Put': {'TableName': 'runs', 'Item': snapshot}}]
    transaction.append({'Put': {'TableName': 'runs', 'Item': _row(run)}})
    allocation = _allocation(run)
    transaction.append({'Put': {'TableName': 'runs', 'Item': allocation}})
    transact_rows(table, transaction)

def _row(run):
    return {'pk': 'X', 'sk': run.id, 'appended_only': 1}

def _allocation(run):
    return {'pk': 'A', 'sk': run.id, 'bound_only': 1}

def handler(event):
    return run_with(event, lambda scope: _body(scope))

def run_with(event, body):
    transact_rows(event, body(None))

def _body(scope):
    return {'status': 'success', 'response_only': 1}
'''


def test_a_write_through_a_helper_follows_its_variables_and_builders(make_tree: TreeMaker) -> None:
    root = make_tree({'lambda/shared/runs_store.py': HELPER_STORE})
    found, _, _ = findings(root)
    assert sorted(f.key for f in found) == [f'lambda/shared/runs_store.py::{name}' for name in (
        'appended_only', 'bound_only', 'snapshot_only')]   # never the handler's response (response_only)


def test_a_json_string_handed_to_a_write_helper_is_one_attribute_not_its_keys(make_tree: TreeMaker) -> None:
    """``save_row(t, {'caps': json.dumps({...})})``: the item stores ``caps``; the JSON's keys are no attributes."""
    store = ("import json\n\ndef save_row(t, row):\n    t.put_item(Item=row)\n\n"
             "def save(t):\n    save_row(t, {'pk': 'R', 'caps': json.dumps({'inner_key': 1})})\n")
    root = make_tree({'lambda/shared/runs_store.py': store})
    found, _, _ = findings(root)
    assert [f.key for f in found] == ['lambda/shared/runs_store.py::caps']


def test_a_helper_named_as_a_dict_method_does_not_make_dict_update_a_write(make_tree: TreeMaker) -> None:
    """A store's ``update`` method that writes: ``facts.update({...})`` elsewhere is still a plain dict."""
    store = ("class Jobs:\n    def update(self, key, **kwargs):\n        return self.table.update_item(Key=key, **kwargs)\n\n"
             "def card(facts):\n    facts.update({'card_only': 1})\n    return facts\n")
    root = make_tree({'lambda/shared/jobs_store.py': store})
    found, _, _ = findings(root)
    assert [f.key for f in found] == []


def test_a_getters_field_argument_is_a_read(make_tree: TreeMaker) -> None:
    """``string_attr(row, 'taken_by')`` reads the attribute as ``row.get('taken_by')`` would; a logger's text does not."""
    store = ("def take(t, row, logger):\n    t.put_item(Item={'pk': 'R', 'taken_by': 1, 'logged_only': 2})\n"
             "    logger.info('x', 'logged_only')\n    return string_attr(row, 'taken_by')\n")
    root = make_tree({'lambda/shared/runs_store.py': store})
    found, _, _ = findings(root)
    assert [f.key for f in found] == ['lambda/shared/runs_store.py::logged_only']


def test_naming_an_attribute_in_the_export_classification_is_not_reading_it(make_tree: TreeMaker) -> None:
    """lambda/jobs/workspace_export/project_fields.py names every attribute it exports or excludes: not a read."""
    store = "def save(t):\n    t.put_item(Item={'pk': 'R', 'only_named': 1})\n"
    root = make_tree({'lambda/shared/runs_store.py': store,
                      'lambda/jobs/workspace_export/project_fields.py': "EXPORTED = frozenset({'only_named'})\n"})
    found, _, _ = findings(root)
    assert [f.key for f in found] == ['lambda/shared/runs_store.py::only_named']


def test_expression_reads_skip_the_attribute_being_set() -> None:
    assert expression_reads('SET a = if_not_exists(a, :z) + :one, b = c') == {'c'}
    assert expression_reads('attribute_exists(pk) AND #s = :s') == {'pk', 's'}
    assert expression_reads('plain text with no operator') == set()


def test_vacuity_guard_on_the_real_tree() -> None:
    assert main(['--cdk-dir', str(CDK_DIR)]) == 0
