"""M1 under M3's own freeze leaves out the queue of an email intake that holds its own mail (7.596.00, the owner's
follow-up 2; scripts/workspaces/migrate_default.py ``held_intake``; docs/multi-workspace.md, the cut-over mark's step 1,
"Email during the freeze").

From 7.595.00 the email intake decides no email and writes nothing while M3's freeze row stands: each waits on the
intake queue, in flight. M1, run again by M3 under its own lock (``own_lock_holder``), counts every queue of the
stacks, so that waiting mail made ``run --apply`` refuse (``queues_empty``, "work in flight"). Now, under M3's own
lock and only then, when the intake function reports 7.595.0 or later, its queue is left out of the drain and of the
check, and the report says how many wait there; its DLQ, and every queue before the freeze or of an older intake (or
one whose version cannot be read), are counted as before.
"""
from __future__ import annotations

import re
from typing import Any

import pytest
from botocore.exceptions import ClientError

from shared.migration_freeze import FREEZE_KEY
from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root
from shared.test.test_migrate_default_script import NOW, _check, _queue, _readers

HELD = '7.596.0'
OLDER = '7.594.0'
INGESTION_STACK = repo_root() / 'lib' / 'stacks' / 'ingestion-stack.ts'
M3 = 'migration-m3-run1'


@pytest.fixture(scope='module', name='script')
def migrate_default_script():
    yield from loaded_script('migrate_default', repo_root() / 'scripts' / 'workspaces' / 'migrate_default.py',
                             ('migrate_default', 'switch_projects', 'backfill_review_registries', 'projects_handler'))


def _held_readers(script, version: str, intake: int | None = 3, dlq: int = 0, *, prefix: str = '',
                  intakes: int = 1, **override: Any):
    """Readers on which every check passes but the intake queue (``intake`` waiting) and its DLQ (``dlq``), with every
    function at ``version``, ``intakes`` intake functions among them (a second one in another region), M3's freeze
    row standing with this run's holder (``M3``) and the lock this run's, unless ``freeze_holder`` or
    ``lock_holder`` say otherwise."""
    intake_functions = [_queue(script.EMAIL_INTAKE_BASE, prefix), _queue(script.EMAIL_INTAKE_BASE, prefix).replace(
        'eu-west-1', 'eu-west-2')][:intakes]
    deployed = {'voc-a': version, **dict.fromkeys(intake_functions, version), 'voc-c': None}
    depths = {**{_queue(name, prefix): 0 for name in script.FAILURE_QUEUES},
              _queue(script.EMAIL_INTAKE_BASE, prefix): intake, _queue('voc-email-intake-dlq', prefix): dlq}
    override.setdefault('freeze_holder', lambda: M3)
    override.setdefault('lock_holder', lambda: M3)
    return _readers(script, deployed_versions=lambda: deployed, queue_depths=lambda: depths, **override)


def _dry_run(script, readers, version: str, own: str | None, **more: Any) -> dict[str, Any]:
    return script.run_dry_run(readers, version=version, clean=True, not_yet=[], now=lambda: NOW,
                              own_lock_holder=own, **more)


def _counted(script, readers, version: str, **more: Any) -> tuple[object, str]:
    """queues_empty under M3's own lock: whether it passed, and its detail (each test asserts both itself)."""
    queues = _check(_dry_run(script, readers, version, M3, **more), 'queues_empty')
    return queues['passed'], queues['detail']


def test_under_m3s_own_freeze_a_held_intakes_waiting_mail_is_not_counted(script):
    readers = _held_readers(script, HELD, freeze_holder=lambda: M3, lock_holder=lambda: M3)
    report = _dry_run(script, readers, HELD, M3)
    queues = _check(report, 'queues_empty')
    assert queues['passed'] is True
    assert 'the email intake queue is held by its intake under the freeze: 3 waiting, not counted' in queues['detail']


@pytest.mark.parametrize('row', ['none', 'lock_not_ours'])
def test_without_the_freeze_row_this_run_holds_the_lock_under_the_intake_queue_is_counted(script, row):
    """voc-lead's 12:38: the queue is left out only while M3's freeze row stands and this run holds the lock; no row
    (or one not M3's: ``hold_row`` reads it as none), or the lock another's, and the queue counts (its waiting mail
    is work then)."""
    readers = (_held_readers(script, HELD, freeze_holder=lambda: None) if row == 'none'
               else _held_readers(script, HELD, lock_holder=lambda: 'migration-m3-other'))
    queues = _check(_dry_run(script, readers, HELD, M3), 'queues_empty')
    assert queues['passed'] is False
    assert 'voc-email-intake-<account>' in queues['detail']
    assert 'not counted' not in queues['detail']


def test_a_freeze_row_that_cannot_be_read_refuses_as_the_other_freeze_reads_do(script):
    def unreadable() -> str | None:
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'GetItem')

    report = _dry_run(script, _held_readers(script, HELD, freeze_holder=unreadable), HELD, M3)
    assert (report['status'], report.get('error_code')) == ('error', 'ProvisionedThroughputExceededException')


def test_before_the_freeze_the_intake_queue_is_counted_as_before(script):
    queues = _check(_dry_run(script, _held_readers(script, HELD), HELD, None), 'queues_empty')
    assert queues['passed'] is False
    assert 'voc-email-intake-<account>' in queues['detail']


@pytest.mark.parametrize('version', [OLDER, 'not-a-version', '7.595.0-rc'], ids=['older', 'unreadable', 'suffixed'])
def test_an_intake_that_does_not_hold_its_mail_is_counted_under_the_freeze_too(script, version):
    passed, detail = _counted(script, _held_readers(script, version), version)
    assert passed is False
    assert 'voc-email-intake-<account>' in detail


def test_the_first_release_that_holds_its_mail_is_held(script):
    release = '.'.join(map(str, script.INTAKE_HOLDS_ITS_MAIL))
    assert _check(_dry_run(script, _held_readers(script, release), release, M3), 'queues_empty')['passed'] is True


@pytest.mark.parametrize('intakes', [0, 2], ids=['none', 'two'])
def test_with_no_intake_function_or_two_the_intake_queue_is_counted(script, intakes):
    passed, detail = _counted(script, _held_readers(script, HELD, intakes=intakes), HELD)
    assert passed is False
    assert 'voc-email-intake-<account>' in detail


def test_a_prefixed_deployments_held_intake_queue_is_held(script):
    report = script.run_dry_run(_held_readers(script, HELD, prefix='b'), version=HELD, clean=True, not_yet=[],
                                now=lambda: NOW, own_lock_holder=M3, prefix='b')
    assert _check(report, 'queues_empty')['passed'] is True


def test_an_intake_queue_whose_count_was_not_read_refuses_as_any_unread_count(script):
    """A count SQS did not answer is never an empty queue, held or not (round 1, Q1)."""
    passed, detail = _counted(script, _held_readers(script, HELD, intake=None), HELD)
    assert passed is False
    assert 'counts SQS did not answer' in detail


def test_the_intake_dlq_is_counted_under_the_freeze_whatever_its_intake(script):
    passed, detail = _counted(script, _held_readers(script, HELD, dlq=1), HELD)
    assert passed is False
    assert 'voc-email-intake-dlq-<account>' in detail


def test_the_drain_under_the_freeze_settles_with_the_held_intake_queue_waiting(script):
    """M1's ``--wait`` samples again while anything is busy: a held intake queue never drains, so it must not keep the
    freeze (and its 503s) for the whole wait."""
    slept: list[float] = []
    report = _dry_run(script, _held_readers(script, HELD), HELD, M3, wait=300, clock=lambda: 0.0,
                      sleep=slept.append)
    assert (slept, _check(report, 'queues_empty')['passed']) == ([], True)


def test_the_intakes_function_and_queue_share_the_base_name_the_stack_gives_them(script):
    """LOCKSTEP: lib/stacks/ingestion-stack.ts names the intake's queue and function ``uniqueName(...)`` with one base,
    which ``EMAIL_INTAKE_BASE`` is (its DLQ is another base, ``EMAIL_INTAKE_DLQ_BASE_NAME``)."""
    names = set(re.findall(r"(queue|functionName):\s*this\.uniqueName\(\s*'([a-z-]+)'\s*\)",
                           INGESTION_STACK.read_text()))
    assert {('queue', script.EMAIL_INTAKE_BASE), ('functionName', script.EMAIL_INTAKE_BASE)} <= names


def test_a_resumed_run_under_the_first_runs_freeze_row_leaves_the_queue_out_too(script):
    """A resumed run keeps the first run's row (migrate_cutover.py ``freeze_held``) and holds the lock as its own:
    its intake's mail still only waits for that row to go."""
    readers = _held_readers(script, HELD, freeze_holder=lambda: 'migration-m3-first', lock_holder=lambda: M3)
    queues = _check(_dry_run(script, readers, HELD, M3), 'queues_empty')
    assert queues['passed'] is True
    assert 'held by its intake under the freeze: 3 waiting, not counted' in queues['detail']


class _FreezeTable:
    """voc-workspaces as the wiring reads M3's freeze row: each GetItem's arguments, the row answered."""

    def __init__(self, item: dict[str, Any] | None) -> None:
        self.item, self.asked = item, []

    def get_item(self, **asked: Any) -> dict[str, Any]:
        self.asked.append(asked)
        return {'Item': self.item} if self.item is not None else {}


@pytest.mark.parametrize(('item', 'holder'), [
    ({'pk': 'MIGRATION#freeze', 'sk': 'freeze', 'holder': 'migration-m3-first'}, 'migration-m3-first'),
    ({'pk': 'MIGRATION#freeze', 'sk': 'freeze', 'holder': 'operator-by-hand'}, None),
    (None, None),
])
def test_the_freeze_reader_reads_m3s_row_strongly_and_names_its_holder(script, item, holder):
    table = _FreezeTable(item)
    assert script.freeze_row_holder(table) == holder
    (asked,) = table.asked
    assert (asked['Key'], asked['ConsistentRead']) == (dict(FREEZE_KEY), True)
