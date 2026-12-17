"""``scripts/workspaces/migrate_cutover.py``'s half of the route split, slice B: the projects' switch is deployed during
M3's hold (``-c workspacesNative=true``), so ``run --apply`` is refused without ``--hold`` before any read
(``run_apply_needs_hold``), and ``resume`` opens writes only once M1's release check passes again
(``release_not_deployed``) and every function of the stacks carries the switch, its update finished
(``projects_switch_off``, each named: scripts/workspaces/migrate_switch.py), both read dry and again under the lock."""
from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

import pytest
from botocore.exceptions import ClientError

from shared.test.test_migrate_cutover_run import (  # noqa: F401  (run_script: a fixture, taken by name)
    HOLDER,
    NOW,
    _m2_store,
    run_script,
)
from shared.test.test_migrate_cutover_script import FREEZE_ROW, TTL_OFF, TTL_ON
from shared.test.test_migrate_hold import READY, UNTIL, HeldStore

#: The store's fields without a default: every other one is left at the store's own default.
REQUIRED = ('default_holder', 'meta', 'operator', 'take_lock', 'release_lock', 'renew_lock', 'record_run', 'freeze_row',
            'mark_row', 'put_freeze', 'delete_freeze', 'longest_timeout', 'still_held')
OFF = ['voc-projects-api: the switch is off', 'voc-projects-api:live: its last update is not Successful']


def _with(script, *, release: str | None = None, off: list[str] | None = None) -> Any:
    """A held run's store whose hold's deploy reads as given: the release check's detail (None: passed), and what
    keeps the switch off (empty: every function carries it)."""
    return replace(HeldStore().store(script), release_differs=lambda: release, projects_switch=lambda: list(off or []))


def _resumed(script, store, *, apply: bool = True, answer: Any = None) -> tuple[dict[str, Any], list[str]]:
    """resume's report and the holders step 7 ran under; ``answer`` the opening's (else ready)."""
    opened: list[str] = []

    def opening(held, holder: str, _default: str, _freeze_holder: str) -> dict[str, Any]:
        opened.append(holder)
        held.take_lock(holder)
        return READY if answer is None else answer

    report = script.resume_step(store, _m2_store(script, []), apply=apply, holder=HOLDER, now=lambda: NOW,
                                opening=opening)
    return report, opened


def test_a_resume_with_a_function_off_is_refused_naming_each_and_step_7_never_runs(script):
    for apply in (False, True):
        report, opened = _resumed(script, _with(script, off=OFF), apply=apply)
        assert (report['status'], report.get('reason'), report.get('switch_off'), opened) == (
            'refused', 'projects_switch_off', OFF, [])


def test_a_resume_whose_checkout_is_not_the_release_is_refused_before_the_switch_is_read(script):
    read: list[str] = []

    def switch() -> list[str]:
        read.append('switch')
        return []

    store = replace(_with(script, release='the checkout (7.586.0) and the release differ: [7.585.0] deployed'),
                    projects_switch=switch)
    report, opened = _resumed(script, store)
    assert (report['status'], report.get('reason'), opened, read) == ('refused', 'release_not_deployed', [], [])
    assert report.get('release_detail') == 'the checkout (7.586.0) and the release differ: [7.585.0] deployed'


def test_a_store_that_cannot_read_the_deploy_never_opens_writes(script):
    """Unwired (the store's defaults), the release check and then the switch each refuse by name."""
    base = HeldStore().store(script)
    defaults = script.Store(**{field: getattr(base, field) for field in REQUIRED})
    report, opened = _resumed(script, defaults, apply=False)
    assert (report['status'], report.get('reason'), report.get('release_detail'), opened) == (
        'refused', 'release_not_deployed', script.RELEASE_NOT_WIRED, [])
    report, opened = _resumed(script, replace(defaults, release_differs=lambda: None), apply=False)
    assert (report.get('reason'), report.get('switch_off'), opened) == (
        'projects_switch_off', [script.SWITCH_NOT_WIRED], [])


def test_the_runs_record_keeps_the_refusals_code_never_their_details(script):
    """The record keeps codes only: the reason, never the release check's sentence or the functions' list (both stay
    in the report)."""
    assert 'reason' in script.RUN_FIELDS
    assert not {'release_detail', 'switch_off'} & set(script.RUN_FIELDS)


def test_the_runs_record_keeps_the_ttls_code_never_its_sentence(script):
    """(7.610.00, voc-lead's 00:06) The same rule for the TTL: ``ttl_status``, a code, never ``ttl_detail``'s
    sentence, which stays in the report."""
    assert ('ttl_status' in script.RUN_FIELDS, 'ttl_detail' in script.RUN_FIELDS) == (True, False)


@pytest.mark.parametrize(('description', 'code'), [
    ({'TimeToLiveStatus': 'DISABLED'}, 'DISABLED'),
    ({'TimeToLiveStatus': 'DISABLING', 'AttributeName': 'ttl'}, 'DISABLING'),
    ({'TimeToLiveStatus': 'ENABLING', 'AttributeName': 'ttl'}, 'ENABLING'),
    ({'TimeToLiveStatus': 'ENABLED', 'AttributeName': 'expires'}, 'ENABLED_elsewhere'),
    ({'AttributeName': 'ttl'}, 'no_status'),
    ({'TimeToLiveStatus': ''}, 'no_status'),
    ({'TimeToLiveStatus': 5}, 'no_status'),
    (None, 'no_description'),
    ({'TimeToLiveStatus': 'OFF: a sentence'}, 'unnamed'),
], ids=['disabled', 'disabling', 'enabling', 'elsewhere', 'no-status', 'empty-status', 'number-status',
        'no-description', 'not-a-code'])
def test_the_ttls_code_names_what_it_read_as(script, description, code):
    assert script.ttl_status_code(description) == code


def test_a_resume_refused_under_the_lock_records_the_ttls_code(script):
    """(7.610.00) Turned off between the dry checks and the take: the refusal's record keeps the code, not the
    sentence."""
    handed: list[dict[str, Any]] = []
    store = replace(_with(script), projects_ttl=_turns(TTL_ON, TTL_OFF),
                    record_run=lambda _holder, report: (handed.append(dict(report)), True)[1])
    _resumed(script, store)
    [recorded] = handed

    row = script.m2.run_record(HOLDER, recorded, '7.610.0', NOW.isoformat(), script.RUN_FIELDS)

    assert (row.get('reason'), row.get('ttl_status'), 'ttl_detail' in row) == ('projects_ttl_on', 'DISABLED', False)


def test_a_ttl_read_that_fails_is_coded_with_its_aws_code(script):
    """(7.610.00) A failed read's code: ``not_read.`` and the AWS error's code."""
    report, _ = _resumed(script, _begun(script, _failing('AccessDeniedException')))
    assert report.get('ttl_status') == 'not_read.AccessDeniedException', report


@pytest.mark.parametrize('code', ['a sentence, not a code', 'E' * 60], ids=['sentence', 'past-64-with-prefix'])
def test_a_failed_reads_code_is_a_code_whatever_aws_names(script, code):
    """(7.610.00) The whole value is held to the record's code rule: an AWS code that is no code, or one the prefix
    takes past 64 characters, is ``unnamed``."""
    report, _ = _resumed(script, _begun(script, _failing(code)))
    assert report.get('ttl_status') == 'unnamed', report


def _failing(code: str) -> Any:
    """A TTL reader whose DescribeTimeToLive fails with the AWS code ``code``."""
    def read() -> Any:
        raise ClientError({'Error': {'Code': code, 'Message': 'no'}}, 'DescribeTimeToLive')

    return read


def test_the_switch_is_read_again_under_the_lock(script):
    """A function's update went back between the dry checks and the take: refused under the lock, step 7 never run."""
    reads = {'count': 0}

    def switch() -> list[str]:
        reads['count'] += 1
        return [] if reads['count'] == 1 else OFF[:1]

    report, opened = _resumed(script, replace(_with(script), projects_switch=switch))
    assert (report['status'], report.get('reason'), report.get('switch_off'), opened, reads['count']) == (
        'refused', 'projects_switch_off', OFF[:1], [], 2)


def test_a_begun_step_7_is_held_to_the_switch_too(script):
    fake = HeldStore(freeze={**FREEZE_ROW, 'hold_until': UNTIL, 'opening_begun_at': NOW.isoformat()})
    report, opened = _resumed(script, replace(fake.store(script), release_differs=lambda: None,
                                              projects_switch=lambda: OFF[:1]))
    assert (report['status'], report.get('reason'), opened) == ('refused', 'projects_switch_off', [])


def test_with_the_deploy_made_resume_opens_writes(script):
    report, opened = _resumed(script, _with(script))
    assert (report['status'], report.get('outcome'), opened) == ('ready', 'resumed', [HOLDER])


def test_main_refuses_run_apply_without_hold_before_reading_the_stacks(script, monkeypatch, tmp_path):
    monkeypatch.setattr(script.m1, 'read_deployment', lambda *_a, **_k: pytest.fail('the stacks were read'))
    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc1234', True))
    path = tmp_path / 'report.json'
    assert script.main(['run', '--apply', '--region', 'us-west-2', '--report', str(path)]) == 1
    written = json.loads(path.read_text())
    assert (written['status'], written.get('reason'), written['step']) == ('refused', 'run_apply_needs_hold', 'run')


class _Lambda:
    """GetFunctionConfiguration over a dict of environments (``raises``: the error every read answers)."""

    def __init__(self, envs: dict[str, dict[str, str]], raises: Exception | None = None):
        self.envs, self.raises, self.read = envs, raises, []

    def get_function_configuration(self, FunctionName: str, **qualifier: str) -> dict[str, Any]:
        self.read.append((FunctionName, qualifier.get('Qualifier')))
        if self.raises is not None:
            raise self.raises
        return {'Environment': {'Variables': self.envs[FunctionName]}, 'LastUpdateStatus': 'Successful'}


RESOURCES = [{'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'ProjectsApi',
              'PhysicalResourceId': 'voc-projects-api'},
             {'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'MetricsApi',
              'PhysicalResourceId': 'voc-metrics-api'}]


def test_the_release_check_is_m1s_read_again(script):
    on = {'voc-projects-api': {'APP_VERSION': '7.586.0'}, 'voc-metrics-api': {'APP_VERSION': '7.586.0'}}
    assert script.release_differs(_Lambda(on), RESOURCES, checkout=lambda: ('abc', True),
                                  version=lambda: '7.586.0') is None
    older = {**on, 'voc-metrics-api': {'APP_VERSION': '7.585.0'}}
    assert script.release_differs(_Lambda(older), RESOURCES, checkout=lambda: ('abc', True),
                                  version=lambda: '7.586.0') == (
        "the checkout (7.586.0) and the release differ: ['7.585.0'] deployed")
    assert script.release_differs(_Lambda(on), RESOURCES, checkout=lambda: ('abc', False),
                                  version=lambda: '7.586.0') == (
        'the checkout has uncommitted changes: run it from a clean checkout')


def test_a_release_check_that_cannot_read_the_functions_refuses(script):
    denied = ClientError({'Error': {'Code': 'AccessDeniedException'}}, 'GetFunctionConfiguration')
    assert script.release_differs(_Lambda({}, raises=denied), RESOURCES, checkout=lambda: ('abc', True),
                                  version=lambda: '7.586.0') == 'the functions could not be read: ClientError'


class _Aws:
    """boto3 as store_for asks it: the Lambda client given, and DynamoDB tables by name only (never called here)."""

    def __init__(self, lambda_client: Any):
        self.lambda_client = lambda_client

    def client(self, name: str) -> Any:
        assert name == 'lambda'
        return self.lambda_client

    def resource(self, _name: str) -> Any:
        return type('DynamoDB', (), {'Table': staticmethod(lambda table: table)})()


def test_the_wired_release_check_reads_the_functions_and_the_checkout(script, monkeypatch):
    """store_for's ``release_differs``: M1's release check over the deployment's functions and this checkout."""
    client = _Lambda({'voc-projects-api': {'APP_VERSION': '7.586.0'}, 'voc-metrics-api': {'APP_VERSION': '7.585.0'}})
    deployment = script.m1.Deployment(resources=RESOURCES, tables={'workspaces': 'w'},
                                      family_tables={'voc-aggregates': 'a'})
    monkeypatch.setattr(script.m1, 'checkout_version', lambda: '7.586.0')
    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc1234', True))
    store = script.store_for(_Aws(client), deployment)
    assert store.release_differs() == "the checkout (7.586.0) and the release differ: ['7.585.0'] deployed"
    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc1234', False))
    assert store.release_differs() == 'the checkout has uncommitted changes: run it from a clean checkout'


def test_the_wired_switch_reads_every_function_of_the_stacks(script):
    """store_for's ``projects_switch``: migrate_switch over the deployment's resources and its Lambda client."""
    client = _Lambda({'voc-projects-api': {'PROJECTS_RESOLVE': 'true'}, 'voc-metrics-api': {}})
    deployment = script.m1.Deployment(resources=RESOURCES, tables={'workspaces': 'w'},
                                      family_tables={'voc-aggregates': 'a'})
    store = script.store_for(_Aws(client), deployment)
    assert store.projects_switch() == ['voc-metrics-api: the switch is off']
    assert [name for name, _qualifier in client.read] == ['voc-projects-api', 'voc-metrics-api']


def test_the_wired_switch_on_reads_every_function_of_the_stacks(script):
    """store_for's ``projects_switch_on`` (M4's rollback and unfreeze): migrate_switch.py ``switch_on`` over the
    deployment's resources and its Lambda client."""
    client = _Lambda({'voc-projects-api': {'PROJECTS_RESOLVE': 'true'}, 'voc-metrics-api': {}})
    deployment = script.m1.Deployment(resources=RESOURCES, tables={'workspaces': 'w'},
                                      family_tables={'voc-aggregates': 'a'})
    store = script.store_for(_Aws(client), deployment)
    assert store.projects_switch_on() == ['voc-projects-api: the switch is on']


def test_a_resume_with_voc_projects_ttl_off_is_refused_by_the_checks_name_and_step_7_never_runs(script):
    """(7.610.00, voc-lead's 19:40) resume reads the TTL again before it opens writes: a hold deploy without
    ``-c enableProjectsTtl=true`` turns it off, and M3's routes take a row past its ``ttl`` for an expiry."""
    for apply in (False, True):
        report, opened = _resumed(script, replace(_with(script), projects_ttl=lambda: TTL_OFF), apply=apply)
        assert (report['status'], report.get('reason'), opened) == ('refused', 'projects_ttl_on', [])
        assert report['ttl_detail'].startswith('DISABLED: deploy with -c enableProjectsTtl=true')


def test_the_ttl_is_read_again_under_the_lock(script):
    """(7.610.00) Turned off between the dry checks and the take: refused under the lock, step 7 never run."""
    reads = {'count': 0}

    def ttl() -> dict[str, str]:
        reads['count'] += 1
        return TTL_ON if reads['count'] == 1 else TTL_OFF

    report, opened = _resumed(script, replace(_with(script), projects_ttl=ttl))
    assert (report['status'], report.get('reason'), opened, reads['count']) == ('refused', 'projects_ttl_on', [], 2)


def _begun(script, ttl: Any) -> Any:
    """A held run whose step 7 began, its deploy passed, voc-projects' TTL read by ``ttl``."""
    fake = HeldStore(freeze={**FREEZE_ROW, 'hold_until': UNTIL, 'opening_begun_at': NOW.isoformat()})
    return replace(fake.store(script), release_differs=lambda: None, projects_switch=list, projects_ttl=ttl)


def _turns(*answers: Any) -> Any:
    """A TTL reader answering each of ``answers`` in turn, the last repeating."""
    left = list(answers)
    return lambda: left.pop(0) if len(left) > 1 else left[0]


@pytest.mark.parametrize('apply', [True, False], ids=['apply', 'dry-run'])
def test_a_begun_step_7_goes_on_with_the_ttl_off(script, apply):
    """(7.610.00, voc-lead's 21:28) Step 7 is forward-only: a refusal there would hold the freeze, writes answering
    503, until DynamoDB lets the TTL on again (about an hour)."""
    report, opened = _resumed(script, _begun(script, lambda: TTL_OFF), apply=apply)
    assert (report['status'], report.get('outcome'), opened) == (
        'ready', 'resumed' if apply else 'would_resume', [HOLDER] if apply else []), report


@pytest.mark.parametrize('apply', [True, False], ids=['apply', 'dry-run'])
def test_a_begun_step_7_names_the_ttl_off_in_its_report(script, apply):
    report, _ = _resumed(script, _begun(script, lambda: TTL_OFF), apply=apply)
    assert report.get('ttl_warning') == 'projects_ttl_on'
    assert report['ttl_detail'].startswith('DISABLED: deploy with -c enableProjectsTtl=true')


def test_a_begun_step_7_names_a_ttl_turned_off_under_the_lock(script):
    """(7.610.00) The warning is the TTL as read under the lock, where step 7 runs."""
    report, opened = _resumed(script, _begun(script, _turns(TTL_ON, TTL_OFF)))
    assert (report.get('outcome'), report.get('ttl_warning'), opened) == ('resumed', 'projects_ttl_on', [HOLDER])


def test_a_begun_step_7_names_no_ttl_turned_on_again_by_the_lock(script):
    """(7.610.00) Off in the dry checks, on under the lock: the report is the lock's reading, no warning."""
    report, _ = _resumed(script, _begun(script, _turns(TTL_OFF, TTL_ON)))
    assert (report.get('outcome'), 'ttl_warning' in report) == ('resumed', False), report


def test_a_begun_step_7_with_the_ttl_on_names_no_warning(script):
    report, _ = _resumed(script, _begun(script, lambda: TTL_ON))
    assert (report.get('outcome'), 'ttl_warning' in report, 'ttl_detail' in report) == ('resumed', False, False)


def test_a_begun_step_7_that_stops_still_names_the_ttl_off(script):
    """(7.610.00) An opening that stops keeps the warning in its report: the rerun's operator sees it too."""
    answer = {'status': 'refused', 'reason': 'counters_rebuild_failed'}
    report, opened = _resumed(script, _begun(script, lambda: TTL_OFF), answer=answer)
    assert (report['status'], report.get('reason'), opened) == ('refused', 'opening_stopped', [HOLDER]), report
    assert report.get('ttl_warning') == 'projects_ttl_on'


def test_a_begun_step_7_whose_ttl_read_fails_goes_on_and_names_it(script):
    """(7.610.00) A read that fails (no DescribeTimeToLive grant) never closes the way out: named, not the run's
    error."""
    report, opened = _resumed(script, _begun(script, _failing('AccessDeniedException')))
    assert (report.get('outcome'), report.get('ttl_warning'), report.get('ttl_detail'), opened) == (
        'resumed', 'projects_ttl_on', 'not read: AccessDeniedException', [HOLDER]), report


def test_a_begun_step_7_on_an_unwired_store_names_the_ttl(script):
    """(7.610.00) An unwired reader answers None: taken as off, named, and step 7 goes on."""
    report, _ = _resumed(script, _begun(script, lambda: None))
    assert (report.get('outcome'), report.get('ttl_warning')) == ('resumed', 'projects_ttl_on'), report


def test_a_begun_step_7s_run_record_keeps_the_ttl_warning(script):
    """(7.610.00, voc-lead's 22:08) The record in voc-aggregates (``MIGRATION#runs``) keeps the warning as the report
    has it: the one sign, after the run, that step 7 went on with the TTL off."""
    handed: list[dict[str, Any]] = []
    store = _begun(script, lambda: TTL_OFF)
    _resumed(script, replace(store, record_run=lambda _holder, report: (handed.append(dict(report)), True)[1]))
    [recorded] = handed   # what the run handed its store's record_run

    row = script.m2.run_record(HOLDER, recorded, '7.610.0', NOW.isoformat(), script.RUN_FIELDS)

    assert (row.get('ttl_warning'), row.get('ttl_status'), 'ttl_detail' in row) == ('projects_ttl_on', 'DISABLED',
                                                                                    False)


def test_a_begun_step_7_that_faults_records_the_ttl_warning(script):
    """(7.612.00) A fault in the opening, after the TTL was read off under the lock, is recorded as the run's error
    with the warning and its code (m2._recorded)."""
    handed: list[dict[str, Any]] = []
    store = replace(_begun(script, lambda: TTL_OFF),
                    record_run=lambda _holder, report: (handed.append(dict(report)), True)[1])

    def faulting(*_args: Any) -> dict[str, Any]:
        raise RuntimeError('a fault')

    with pytest.raises(RuntimeError):
        script.resume_step(store, _m2_store(script, []), apply=True, holder=HOLDER, now=lambda: NOW, opening=faulting)

    [recorded] = handed
    row = script.m2.run_record(HOLDER, recorded, '7.612.0', NOW.isoformat(), script.RUN_FIELDS)
    assert (row.get('status'), row.get('error_code'), row.get('ttl_warning'), row.get('ttl_status')) == (
        'error', 'RuntimeError', 'projects_ttl_on', 'DISABLED')
