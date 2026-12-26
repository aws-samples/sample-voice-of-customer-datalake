"""(8.00.00) A Kiro models listing tells whoever asked for it that it ended (kiro_models_run.py step 5).

The agents API names the listing's starter (``started_by``, its verified caller); the state carries it from step to
step; once the listing ends (listed, unread, capped or failed, never on a hand-on) ``Ports.ended`` is called with the
outcome, and the runtime's handler hands it to the inbox router, by its name beside the runtime's, which tells the
starter on their ``runs`` channel (engineering/bus/notices.py). A starter off a sub's shape names no one; an end that
cannot be told leaves the listing's outcome as it was.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from engineering.bus import notices
from engineering.runtime import handler
from engineering.runtime.kiro_models_run import State, step
from engineering.runtime.test.test_kiro_models_run import LISTING, T0, Clock, FakeRuntime, _new, _ports, _printed
from shared.engineering_kiro_listing import CAP_SECONDS
from shared.test.repo_paths import repo_root

KIRO = frozenset({'fixer'})
STARTER = '11111111-2222-3333-4444-555555555555'


Told = list[tuple[str, str, str]]


def _told(state: State, runtime: FakeRuntime, clock: Clock, *, fails: bool = False) -> tuple[dict[str, str], Told]:
    """One step of ``state`` with an ``ended`` port that records what it is told (or fails) → (answer, told)."""
    told: Told = []

    def ended(at: State, outcome: str) -> None:
        if fails:
            raise RuntimeError('the router could not be invoked')
        told.append((at.id, at.started_by, outcome))

    return step(state, replace(_ports(runtime, clock), ended=ended)), told


def test_the_state_carries_its_starter_from_step_to_step():
    state = State.from_event({'listing': {'id': LISTING, 'started_at': T0, 'started_by': STARTER}}, KIRO)
    assert (state.started_by, state.to_event()['listing']['started_by']) == (STARTER, STARTER)
    assert State.from_event(state.to_event(), KIRO) == state


@pytest.mark.parametrize('starter', ['', 'a b', 'x' * 129, 42], ids=['none', 'space', 'long', 'not-text'])
def test_a_starter_off_a_subs_shape_names_no_one(starter: Any):
    state = State.from_event({'listing': {'id': LISTING, 'started_at': T0, 'started_by': starter}}, KIRO)
    assert (state.started_by, 'started_by' in state.to_event()['listing']) == ('', False)


def test_a_listed_listing_tells_its_starter():
    started = State(id=LISTING, started_at=T0, role='fixer', started_by=STARTER)
    answer, told = _told(started, FakeRuntime([_printed(['claude-opus-5.5'])]), Clock(T0))
    assert (answer, told) == ({'outcome': 'listed'}, [(LISTING, STARTER, 'listed')])


def test_a_capped_and_a_failed_listing_tell_their_outcome():
    capped = State(id=LISTING, started_at=T0, role='fixer', vm_id='vm-1', endpoint='arn:runtime', exec_id='exec-1',
                   started_by=STARTER)
    assert _told(capped, FakeRuntime(), Clock(T0 + CAP_SECONDS))[1] == [(LISTING, STARTER, 'capped')]
    failed = State(id=LISTING, started_at=T0, role='fixer', started_by=STARTER)
    assert _told(failed, FakeRuntime(fail='run'), Clock(T0))[1] == [(LISTING, STARTER, 'failed')]


def test_a_handed_on_step_tells_no_one():
    started = State(id=LISTING, started_at=T0, role='fixer', started_by=STARTER)
    answer, told = _told(started, FakeRuntime(), Clock(T0))
    assert (answer, told) == ({'outcome': 'handed_on'}, [])


def test_a_listing_nobody_named_tells_no_one():
    answer, told = _told(_new(), FakeRuntime([_printed(['claude-opus-5.5'])]), Clock(T0))
    assert (answer, told) == ({'outcome': 'listed'}, [])


def test_an_end_that_cannot_be_told_leaves_the_outcome():
    started = State(id=LISTING, started_at=T0, role='fixer', started_by=STARTER)
    runtime = FakeRuntime([_printed(['claude-opus-5.5'])])
    assert _told(started, runtime, Clock(T0), fails=True)[0] == {'outcome': 'listed'}
    assert runtime.named('terminate') == ['vm-1']


# -- the handler: the router by its name beside the runtime's ------------------------------------------------------

@pytest.mark.parametrize(('runtime_name', 'router'), [
    ('voc-engineering-runtime-111111111111-us-east-1', 'voc-engineering-router-111111111111-us-east-1'),
    ('b-voc-engineering-runtime-111111111111-us-east-1', 'b-voc-engineering-router-111111111111-us-east-1'),
    ('voc-something-else', ''),
    ('', ''),
], ids=['deployment', 'prefixed', 'another-function', 'no-name'])
def test_the_router_is_named_beside_the_runtime(runtime_name: str, router: str):
    assert handler.router_function_name(runtime_name) == router


def test_the_runtime_hands_the_end_to_the_router_asynchronously(monkeypatch: pytest.MonkeyPatch):
    invoked: list[tuple[str, dict[str, Any]]] = []
    monkeypatch.setattr(handler, '_function_name', 'voc-engineering-runtime-111111111111-us-east-1')
    monkeypatch.setattr('shared.aws.invoke_lambda_async', lambda name, payload: invoked.append((name, payload)))
    handler._tell_kiro_listing_ended(State(id=LISTING, started_at=T0, role='fixer', started_by=STARTER), 'unread')
    assert invoked == [('voc-engineering-router-111111111111-us-east-1', {
        'action': 'kiro_listing_ended', 'listing': LISTING, 'started_by': STARTER, 'outcome': 'unread'})]
    assert invoked[0][1] == notices.kiro_listing_event(LISTING, STARTER, 'unread')


def test_the_names_are_the_stacks():
    """LOCKSTEP with lib/utils/function-names.ts and lib/stacks/engineering-runtime.ts (the functions' base names)."""
    names = (repo_root() / 'lib' / 'utils' / 'function-names.ts').read_text(encoding='utf-8')
    runtime = (repo_root() / 'lib' / 'stacks' / 'engineering-runtime.ts').read_text(encoding='utf-8')
    assert f"ENGINEERING_ROUTER_FUNCTION_BASE_NAME = '{handler.ROUTER_BASE_NAME}'" in names
    assert f"const RUNTIME_FUNCTION = '{handler.RUNTIME_BASE_NAME}'" in runtime
