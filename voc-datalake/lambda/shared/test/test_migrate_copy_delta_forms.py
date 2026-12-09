"""M3's delta-gone step for ``feedback_forms`` (7.523.00): a form deleted in the
deployment since M2 (its ``FORM#`` row, revisions, funnel counters, saved reports and test responses: any
signed-in user may delete one there), or a test response deleted alone, has each copy deleted with its contentless
tombstone, as a conversation's. A pin form's row is how default's hard delete finds its ``PINS#{form}``
partition, and its delete leaves the pins: a gone pin form whose pins' copy still holds rows stops M3 by name
(``delta_gone_pins_kept``), nothing deleted, until ``prototype_pins`` is placed. Against moto (DynamoDB and KMS),
through the store's real wiring."""
from __future__ import annotations

import dataclasses
import json
from typing import Any, Final

import pytest

from shared.test.migrate_scripts import READY_DRY_RUN, copy_deployment, migrate_copy_script, rows_by_key

HOLDER: Final = 'migration-m3-frm123'
FREEZE: Final = '2026-12-09T17:30:00+00:00'
AT: Final = '2026-12-01T10:00:00+00:00'
TABLES: Final = ('voc-feedback', 'voc-participants', 'voc-memory', 'voc-conversations', 'voc-watermarks',
                 'voc-projects', 'voc-agents', 'voc-radar', 'voc-feature-requests')
FORM_ID: Final = 'fd_0123456789abcdef0123456789abcdef'
#: A form's rows as the forms store writes them (api/feedback_form_handler.py), and one of its test responses.
FORM_ROWS: Final = (
    {'pk': 'FEEDBACK_FORM', 'sk': f'FORM#{FORM_ID}'},
    {'pk': 'FEEDBACK_FORM', 'sk': f'FORMREV#{FORM_ID}#000002'},
    {'pk': 'FEEDBACK_FORM', 'sk': f'FORMFUNNEL#{FORM_ID}#2026-12-01'},
    {'pk': 'FEEDBACK_FORM', 'sk': f'FORMREPORT#{FORM_ID}#rep_1'},
)
TEST_RESPONSE: Final = {'pk': 'FEEDBACK_FORM_TEST', 'sk': f'{FORM_ID}#2026-12-01T10:00:00+00:00#resp_1'}
TEST_RESPONSE_TWO: Final = {'pk': 'FEEDBACK_FORM_TEST', 'sk': f'{FORM_ID}#2026-12-01T11:00:00+00:00#resp_2'}
PIN_FORM_ID: Final = 'pf_0123456789abcdef'
PIN_FORM: Final = {'pk': 'FEEDBACK_FORM', 'sk': f'FORM#{PIN_FORM_ID}'}
PIN: Final = {'pk': f'PINS#{PIN_FORM_ID}', 'sk': 'PIN#pin_20261201100000000000a1b2c3'}
CIRCUIT: Final = {'pk': 'CIRCUIT#webscraper', 'sk': 'TRIPPED'}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    """Default and every table the step walks, empty."""
    yield from copy_deployment(script, (), tables=dict.fromkeys(TABLES, ()))


def _with_copy(deployment: Any, key: dict[str, str]) -> tuple[str, str]:
    """``key``'s source in voc-aggregates and the migration's copy of it in default; the copy's key."""
    deployment.aggregates.put_item(Item={**key, 'text': 'source'})
    copy = (f"WS#{deployment.ws}#{key['pk']}", key['sk'])
    deployment.aggregates.put_item(Item={'pk': copy[0], 'sk': copy[1], 'text': 'source', 'migrated_from': dict(key),
                                         'migrated_at': AT})
    return copy


def _gone(deployment: Any, *keys: dict[str, str]) -> None:
    for key in keys:
        deployment.aggregates.delete_item(Key=key)


def _run(script, store: Any) -> dict[str, Any]:
    """M3's delta-gone step, applied, in this freeze's pass."""
    step = script.STEP_RUNS['delta-gone']
    frozen = dataclasses.replace(store, delta=FREEZE)
    return step(frozen, lambda: READY_DRY_RUN, holder=HOLDER, now=script.m1.utc_now, apply=True)


def _tombstones(deployment: Any) -> dict[str, dict[str, Any]]:
    return {str(sk): row for (pk, sk), row in rows_by_key(deployment.workspaces).items()
            if pk == f'WS#{deployment.ws}' and str(sk).startswith('MIGRATION#tombstone#feedback_forms#')}


def _copies(deployment: Any) -> set[tuple[str, str]]:
    return {key for key in rows_by_key(deployment.aggregates) if key[0].startswith(f'WS#{deployment.ws}#')}


def _the_form_alone_goes(script, deployment: Any, form: dict[str, str]) -> None:
    """``form``'s source gone: the run deletes its copy alone, with one tombstone."""
    copy = (f"WS#{deployment.ws}#{form['pk']}", form['sk'])
    _gone(deployment, form)
    report = _run(script, deployment.store)
    assert (report['status'], report['deleted'], copy in _copies(deployment)) == (
        'ready', {'feedback_forms': 1}, False)
    assert len(_tombstones(deployment)) == 1


def test_a_form_its_owner_deleted_since_m2_goes_from_default_each_copy_with_its_tombstone(script, deployment):
    """``DELETE /feedback-forms/{id}``: its revisions, funnel counters, saved reports and test responses, then its
    ``FORM#`` row. Each copy goes, each with one contentless tombstone naming no key."""
    copies = [_with_copy(deployment, key) for key in (*FORM_ROWS, TEST_RESPONSE)]
    _gone(deployment, *FORM_ROWS, TEST_RESPONSE)

    report = _run(script, deployment.store)

    assert (report['status'], report.get('outcome'), report['deleted']) == ('ready', 'applied',
                                                                             {'feedback_forms': 5})
    assert not set(copies) & _copies(deployment)
    tombstones = _tombstones(deployment)
    assert len(tombstones) == 5
    assert all(row['state'] == 'deleted' and set(row) == {'pk', 'sk', 'family', 'holder', 'release', 'at', 'reason',
                                                          'state'} for row in tombstones.values())
    assert FORM_ID not in json.dumps(list(tombstones.values()))
    assert FORM_ID not in ''.join(tombstones)


def test_a_test_response_deleted_alone_takes_only_its_own_copy(script, deployment):
    """The test responses' delete (or retention's erasure of a person's): the form and the other response stay."""
    kept = [_with_copy(deployment, key) for key in (*FORM_ROWS, TEST_RESPONSE_TWO)]
    gone = _with_copy(deployment, TEST_RESPONSE)
    _gone(deployment, TEST_RESPONSE)

    report = _run(script, deployment.store)

    assert (report['status'], report['deleted']) == ('ready', {'feedback_forms': 1})
    assert gone not in _copies(deployment)
    assert set(kept) <= _copies(deployment)


def test_a_gone_pin_form_whose_pins_copy_holds_rows_stops_m3_by_name_and_deletes_nothing(script, deployment):
    """The pin form's row is how default's hard delete finds its pins; its delete leaves them, so its copy stays and
    M3 stops by name, a breaker's copy that would expire beside it kept too."""
    form = _with_copy(deployment, PIN_FORM)
    pin = _with_copy(deployment, PIN)
    circuit = _with_copy(deployment, CIRCUIT)
    _gone(deployment, PIN_FORM, CIRCUIT)

    report = _run(script, deployment.store)

    assert (report['status'], report.get('reason'), report.get('gone')) == (
        'refused', 'delta_gone_pins_kept', {'circuits': 1, 'feedback_forms#pins_kept': 1})
    assert {form, pin, circuit} <= _copies(deployment)
    assert not _tombstones(deployment)
    assert PIN_FORM_ID not in json.dumps(report)


def test_a_gone_pin_form_with_no_pins_in_default_goes_with_its_tombstone(script, deployment):
    _with_copy(deployment, PIN_FORM)
    _the_form_alone_goes(script, deployment, PIN_FORM)


def test_pins_only_in_the_deployment_never_keep_a_pin_form_whose_pins_copy_is_empty(script, deployment):
    """The rule reads default's own pins partition, ``WS#{d}#PINS#{form}``: pins the deployment still holds, never
    copied into default, keep nothing there for the hard delete to lose, so the pin form's copy goes."""
    _with_copy(deployment, PIN_FORM)
    deployment.aggregates.put_item(Item={**PIN, 'text': 'source'})  # the deployment's pin, no copy in default
    _the_form_alone_goes(script, deployment, PIN_FORM)


def test_pins_copied_after_the_walk_judged_a_pin_form_stop_the_apply_before_its_delete(script, deployment):
    """The apply reads the pins again before the pin form's copy goes: pins copied into default between the judging
    walk (its checkpoint kept across runs) and the apply stop it by name, the copy and its pins kept."""
    form = _with_copy(deployment, PIN_FORM)
    _gone(deployment, PIN_FORM)
    store = deployment.store
    reads: list[str] = []

    def partition_empty(table: str, pk: str) -> bool:
        reads.append(pk)
        if len(reads) == 2:  # the apply's read: a pin copied meanwhile
            _with_copy(deployment, PIN)
        return store.partition_empty(table, pk)

    report = _run(script, dataclasses.replace(store, partition_empty=partition_empty))

    assert (report['status'], report.get('reason')) == ('refused', 'delta_gone_pins_kept')
    assert reads == [f'WS#{deployment.ws}#PINS#{PIN_FORM_ID}'] * 2
    assert form in _copies(deployment)
    assert not [row for row in _tombstones(deployment).values() if row['state'] == 'deleted']


def test_a_form_id_that_only_looks_like_a_pin_forms_is_a_plain_form(script, deployment):
    """Only a pin form's id (the hard delete's own rule, ``is_pin_form_id``) is a pin form: ``pf_x`` beside pins of
    the same name is a hand-made form, deleted as any other."""
    lookalike = {'pk': 'FEEDBACK_FORM', 'sk': 'FORM#pf_x'}
    _with_copy(deployment, lookalike)
    _with_copy(deployment, {'pk': 'PINS#pf_x', 'sk': 'PIN#pin_20261201100000000000a1b2c3'})
    _the_form_alone_goes(script, deployment, lookalike)


def test_the_forms_are_applied_and_the_pins_rule_is_named(script):
    assert 'feedback_forms' in script.GONE_APPLIED
    assert script.GONE_POLICY['feedback_forms'] == 'delete'
    assert script.gone_verdict({'feedback_forms#pins_kept': 1}) == {
        'reason': 'delta_gone_pins_kept', 'gone': {'feedback_forms#pins_kept': 1}}
    # a kept family's stop comes first, as it is the stronger one; an unplaced family's before both
    assert script.gone_verdict({'feedback_forms#pins_kept': 1, 'feedback': 1})['reason'] == 'delta_source_gone'
    assert script.gone_verdict({'feedback_forms#pins_kept': 1, 'board': 1})['reason'] == 'delta_gone_unplaced'
    # before a family whose apply is not built: the pins are the cause to name first
    assert script.gone_verdict({'feedback_forms#pins_kept': 1, 'company_personas': 1})['reason'] == (
        'delta_gone_pins_kept')
