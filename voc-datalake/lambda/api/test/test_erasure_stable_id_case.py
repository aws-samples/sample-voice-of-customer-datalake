"""POST /settings/erasure: a restart of an erasure by email typed with other capitals keeps its erasure id, so its
re-key secret (7.550.00, 7.548.00's follow-up; api/settings_handler.py ``_continued_erasure``).

An erasure by email reaches the address whatever its capitals (shared/retention.py ``erase_filter``: the value lower-cased
beside the value as typed; the boards alike), but the restart's lookup compared the value's hash as typed, so a failed
erasure of ``Dana@example.com`` restarted as ``dana@example.com`` got a new id and a new secret, and could key a +1's
copies apart. The job row now also keeps ``restart_hash``, the hash of the value lower-cased for an erasure by email
(the value's own hash for any other field), and the lookup compares that: both spellings are one erasure. The
value itself, and ``value_hash`` (what the worker checks the job by), stay as typed, so the erasure reaches what it did.

In moto, through the route.
"""
from __future__ import annotations

import hashlib
from typing import Final

import pytest
import test_erasure_stable_id as stable
import test_erasure_workspace_routes as routes

world, route = routes.world, routes.route   # (the module's fixtures: moto's tables and the route's caller)

TYPED: Final = 'Dana@Example.com'


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _failed_then(world, route, failed: dict, restarted: dict) -> tuple[dict, dict]:
    """The job of ``failed`` started and failed, then the job of ``restarted`` started: both jobs' views."""
    first = stable._started(route, None, failed)
    world[0].update_item(Key={'pk': 'JOB#erasure', 'sk': first['job_id']}, UpdateExpression='SET #s = :failed',
                         ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':failed': 'failed'})
    return first, stable._started(route, None, restarted)


@pytest.mark.parametrize(('failed', 'restarted'), [(TYPED, TYPED.lower()), (TYPED.lower(), TYPED)],
                         ids=['capitals failed, lower asked', 'lower failed, capitals asked'])
def test_a_restart_with_other_capitals_keeps_the_id(world, route, failed, restarted):
    first, again = _failed_then(world, route, {**stable.EMAIL, 'value': failed}, {**stable.EMAIL, 'value': restarted})

    assert again['job_id'] != first['job_id']
    assert again['erasure_id'] == first['erasure_id']


def test_the_job_keeps_its_value_as_typed_and_the_lowered_hash_beside_it(world, route):
    job = stable._started(route, None, {**stable.EMAIL, 'value': TYPED})
    row = world[0].get_item(Key={'pk': 'JOB#erasure', 'sk': job['job_id']})['Item']

    assert (row['value_hash'], row['restart_hash']) == (_hash(TYPED), _hash(TYPED.lower()))
    assert 'restart_hash' not in job   # (not in the view: the value's hash is there already)


@pytest.mark.parametrize('failed', [TYPED, TYPED.lower()], ids=['the same capitals', 'lower case, then capitals'])
def test_a_failure_from_before_without_a_restart_hash_is_found_either_way(world, route, failed):
    """A row from before 7.550.00 keeps only ``value_hash``, of the value as typed: a restart typed the same, or one
    whose lower case that value was, carries its id. (One typed with capitals, restarted in lower case, cannot be told
    from its hash: named in the CHANGELOG.)"""
    stable._put(world[0], None, stable.FAILED_ID, 'failed', {**stable.EMAIL, 'value': failed}, erasure_id=stable.FIRST_ID)

    assert stable._started(route, None, {**stable.EMAIL, 'value': TYPED})['erasure_id'] == stable.FIRST_ID


@pytest.mark.parametrize(('failed', 'restarted'), [('straße@example.com', 'strasse@example.com'),
                                                   ('\u017fam@example.com', 'sam@example.com')], ids=['ß', 'long s'])
def test_addresses_the_erasure_keeps_apart_are_two_erasures(world, route, failed, restarted):
    """``lower`` keeps them apart (so ``erase_filter`` does); ``casefold`` would make them one."""
    _, again = _failed_then(world, route, {**stable.EMAIL, 'value': failed}, {**stable.EMAIL, 'value': restarted})

    assert again['erasure_id'] == again['job_id']


def test_another_field_keeps_its_capitals(world, route):
    author = {**stable.EMAIL, 'field': 'author', 'value': 'Dana Doe'}
    _, again = _failed_then(world, route, author, {**author, 'value': 'dana doe'})

    assert again['erasure_id'] == again['job_id']
