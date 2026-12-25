"""``scripts/workspaces/migrate_copy.py forms``: 3h-M2f, the feedback forms and the prototypes' pins copied into
default (docs/multi-workspace.md, the row families' "Feedback forms" and "Prototype pins"): each form, its revisions
and funnel counters, the pin forms, the test responses and the pins, their ids as they are; the visit and draft rows,
which expire, left where they are. Against moto (DynamoDB and KMS)."""
from __future__ import annotations

from typing import Any

import pytest

from shared import prototype_pins
from shared.form_test_responses import test_responses_partition as tests_partition  # aliased: never collected
from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    copies_of,
    copy_deployment,
    loaded_script,
    rows_by_key,
)
from shared.test.repo_paths import repo_root
from shared.workspace_routing import lookup_key, route_public_id
from shared.ws_repo import WorkspaceScope

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_copy.py'
HOLDER = 'migration-m2-abc123'
READY = {'status': 'ready', 'checks': [{'name': 'families_placed', 'passed': True}]}
DOCUMENT = 'doc_1'
PIN_FORM = prototype_pins.pin_form_id(DOCUMENT)  # the deployment's id, the one a prototype row made before S7 names
FORMS = [
    {'pk': 'FEEDBACK_FORM', 'sk': 'FORM#f1', 'form_id': 'f1', 'name': 'Checkout survey', 'enabled': True},
    {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#f1#000001', 'form_id': 'f1', 'revision': 1},
    {'pk': 'FEEDBACK_FORM', 'sk': 'FORMFUNNEL#f1#2026-12-01', 'opened': 4, 'left:q1': 1},
    {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREPORT#f1#rep_1', 'form_id': 'f1', 'report_id': 'rep_1',
     'themes': [{'label': 'Speed', 'response_ids': ['r1']}]},  # a saved AI report: labels and ids, no respondent text
    {'pk': 'FEEDBACK_FORM', 'sk': f'FORM#{PIN_FORM}', 'form_id': PIN_FORM, 'form_type': 'prototype_pin',
     'project_id': 'proj_1', 'document_id': DOCUMENT},
    {'pk': 'FEEDBACK_FORM_TEST', 'sk': 'f1#2026-12-01T10:00:00+00:00#r1', 'answers': {'q1': 'fine'},
     'email': 'tester@example.com'},
]
PINS = [
    {'pk': f'PINS#{PIN_FORM}', 'sk': 'PIN#pin_20261201100000000000abc123', 'pin_id': 'pin_20261201100000000000abc123',
     'form_id': PIN_FORM, 'comment': 'This button is hard to find', 'status': 'open',
     'created_at': '2026-12-01T10:00:00+00:00', 'replies': [{'text': 'Moved it', 'at': '2026-12-02T09:00:00+00:00'}]},
]
LEFT_ALONE = [
    {'pk': 'FEEDBACK_FORM', 'sk': 'FORMSESSION#f1#s1', 'question': 'q1', 'ttl': 1_900_000_000},  # a visit's dedupe row
    {'pk': 'FEEDBACK_FORM', 'sk': 'FORMDRAFT#sub-1#2026120110', 'count': 2, 'ttl': 1_900_000_000},  # AI drafts' counter
    {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREPORTRATE#sub-1#2026120110', 'count': 1, 'ttl': 1_900_000_000},  # AI reports'
    {'pk': 'FEEDBACK_FORM_TEST', 'sk': 'FORMDRAFT#sub-1#f1', 'answers': {}, 'ttl': 1_900_000_000},  # a draft
    {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#FEEDBACK_FORM', 'sk': 'FORM#f9', 'form_id': 'f9'},  # a workspace's form
    {'pk': 'SETTINGS#brand', 'sk': 'config', 'name': 'Brand'},  # another step's family
]


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_copy', _SCRIPT, (*LOADED_BY_MIGRATE_COPY, 'migration_copy'))


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    """The forms step, M1 ready, as the operator runs it."""
    return script.STEP_RUNS['forms'](store, lambda: READY, apply=apply, holder=HOLDER, now=script.m1.utc_now)


@pytest.fixture
def deployment(script):
    """The deployment holding the forms, the pins and the rows the step leaves alone."""
    yield from copy_deployment(script, (*FORMS, *PINS, *LEFT_ALONE))


def test_the_step_walks_voc_aggregates_for_the_forms_and_the_pins(script):
    assert script.COPY_STEPS['forms'] == ('voc-aggregates', ('feedback_forms', 'prototype_pins'))


def test_a_dry_run_counts_each_family_and_writes_nothing(script, deployment):
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report.get('outcome'), report.get('families')) == (
        'ready', 'would_copy', {'feedback_forms': len(FORMS), 'prototype_pins': len(PINS)})
    assert copies_of(deployment) == {}


def test_every_form_row_and_pin_is_copied_under_defaults_keys_as_it_is(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report.get('outcome')) == ('ready', 'copied')
    assert {name: counts['copied'] for name, counts in report['families'].items()} == {
        'feedback_forms': len(FORMS), 'prototype_pins': len(PINS)}
    copies, ws = copies_of(deployment), deployment.ws
    assert set(copies) == {(f'WS#{ws}#{row["pk"]}', row['sk']) for row in (*FORMS, *PINS)}
    for row in (*FORMS, *PINS):  # every attribute as it is: the pin's text and replies, the test response's address
        copied = copies[f'WS#{ws}#{row["pk"]}', row['sk']]
        assert {name: copied[name] for name in row if name != 'pk'} == {name: row[name] for name in row if name != 'pk'}
    assert ('FEEDBACK_FORM', 'FORM#f1') in rows_by_key(deployment.aggregates)  # nothing deleted


def test_the_visit_and_draft_rows_and_a_workspaces_form_are_never_copied(script, deployment):
    _run(script, deployment.store)
    copied_sort_keys = {sk for _pk, sk in copies_of(deployment)}
    left = {'FORMSESSION#f1#s1', 'FORMDRAFT#sub-1#2026120110', 'FORMREPORTRATE#sub-1#2026120110', 'FORMDRAFT#sub-1#f1',
            'FORM#f9'}
    assert left.isdisjoint(copied_sort_keys)


def test_defaults_code_finds_the_copied_pin_form_its_pins_and_test_responses(script, deployment):
    """The ids stay: a prototype row made before S7's store names no form, so default reads the deployment's id
    (``form_id_of``) and finds the form, its pins and its test responses under its own scope."""
    _run(script, deployment.store)
    scope = WorkspaceScope(deployment.ws)
    form_id = prototype_pins.form_id_of({'document_id': DOCUMENT})
    form = deployment.aggregates.get_item(Key={'pk': prototype_pins.pin_forms_pk(workspace=scope),
                                               'sk': f'FORM#{form_id}'}).get('Item')
    assert (form or {}).get('document_id') == DOCUMENT
    pins = prototype_pins.list_pins(deployment.aggregates, form_id, workspace=scope)
    assert [pin.get('pin_id') for pin in pins] == [PINS[0]['pin_id']]
    tests = deployment.aggregates.query(KeyConditionExpression='pk = :pk',
                                        ExpressionAttributeValues={':pk': tests_partition(scope)})['Items']
    assert [row['sk'] for row in tests] == [row['sk'] for row in FORMS if row['pk'] == 'FEEDBACK_FORM_TEST']


def test_the_step_routes_no_form_so_testers_pins_stay_the_deployments_until_m3(script, deployment):
    """The copy claims no lookup row: default is ``migrating`` until M3, and the public route refuses a form routed to
    a workspace that is not active (``route_public_id``'s ``Unroutable``, a 404), so a lookup written here would turn
    every tester's pin on a prototype into a refusal between M2 and M3. Until M3 routes the forms (the live links and
    forms M1 counts, "each to route at M3"), a pin on the copied form is the deployment's, as before."""
    _run(script, deployment.store)
    assert [route_public_id(deployment.workspaces, form) for form in (PIN_FORM, 'f1')] == [None, None]
    assert deployment.workspaces.get_item(Key=lookup_key(PIN_FORM)).get('Item') is None


def test_a_rerun_writes_nothing_and_finds_every_copy_already_there(script, deployment):
    _run(script, deployment.store)
    before = copies_of(deployment)
    again = _run(script, deployment.store)  # a finished walk: its checkpoint says done, nothing is read
    assert (again['status'], again.get('outcome')) == ('ready', 'copied')
    # A walk redone from the top (its checkpoint gone) meets each copy at its key: equal, counted as already there.
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-aggregates#forms'})
    redone = _run(script, deployment.store)
    assert {name: (counts['copied'], counts['already']) for name, counts in redone['families'].items()} == {
        'feedback_forms': (0, len(FORMS)), 'prototype_pins': (0, len(PINS))}
    assert copies_of(deployment) == before


def test_a_different_form_at_defaults_key_stops_the_step_and_keeps_it(script, deployment):
    theirs = {'pk': f'WS#{deployment.ws}#FEEDBACK_FORM', 'sk': 'FORM#f1', 'form_id': 'f1', 'name': 'Another form'}
    deployment.aggregates.put_item(Item=theirs)
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs',
                                                                              'feedback_forms')
    assert rows_by_key(deployment.aggregates)[theirs['pk'], 'FORM#f1'] == theirs  # never overwritten
