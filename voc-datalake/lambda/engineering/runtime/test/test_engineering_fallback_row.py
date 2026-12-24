"""(7.616.00) A session's model fallback from its harness's status report to its session row and the run overview: the
runner keeps it only of its shape, the supervisor keeps it on the row only for the session's own model, that model's
fallback and a why the harness has (read on a tick and before the session ends; a later report with one replaces it,
one without leaves it), and the overview answers it, checked again."""
from __future__ import annotations

import re
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from engineering.run_overview import agent_extras
from engineering.runtime import unit_runner
from engineering.runtime.harness import converse_loop, model_choice
from engineering.runtime.harness.converse_loop import MAX_TURNS
from engineering.runtime.interface import AgentStatus
from engineering.runtime.sessions import AgentSession
from engineering.runtime.supervisor import fallback_seen
from engineering.runtime.test.conftest import World

FABLE = 'global.anthropic.claude-fable-5-2'
OPUS = 'global.anthropic.claude-opus-5-5'
SONNET = 'global.anthropic.claude-sonnet-5-5'
FELL = {'from': FABLE, 'to': OPUS, 'why': 'refusal', 'turn': 3}
LATER = {'from': FABLE, 'to': OPUS, 'why': 'retention_mode', 'turn': 7}
FRONTEND_API = Path(__file__).resolve().parents[4] / 'frontend' / 'src' / 'api' / 'engineeringRunsApi.ts'


def _harness(go: Path, *reports: dict[str, Any], then: str = '') -> str:
    """A harness that writes each report in turn, as the real one does (``StatusReport.write``: atomically), the n-th
    once the test has made ``go/<n>`` (a hand-off, never a race with the ticks; at most 60 s), then runs ``then``
    (nothing: it exits, so its session ends between two ticks)."""
    lines = ['import json, os, time', 'os.makedirs("../home/.voc", exist_ok=True)',
             'def put(report):', '    json.dump(report, open("../home/.voc/.status", "w"))',
             '    os.replace("../home/.voc/.status", "../home/.voc/status.json")',
             'def wait(name):', '    deadline = time.monotonic() + 60',
             f'    while not os.path.exists(os.path.join({str(go)!r}, name)) and time.monotonic() < deadline:',
             '        time.sleep(0.01)']
    for index, report in enumerate(reports):
        lines += [f'wait("{index}")', f'put({report!r})']
    return '\n'.join([*lines, then]) + '\n'


def _go(go: Path, index: int) -> None:
    """Lets the harness write its ``index``-th report."""
    (go / str(index)).touch()


def _report(step: str, fallback: dict[str, Any] | None = None) -> dict[str, Any]:
    return {'step': step, 'recent_tools': [], 'tokens': {}, **({'model_fallback': fallback} if fallback else {})}


def _on_fable(world: World, code: str, inspect: dict[str, Any] | None = None) -> AgentSession:
    """A session launched on Fable (its harness's ``--model``, as a launch's argv names it), its row's inspection data
    ``inspect``."""
    session = world.launch(code=code)
    return world.store.save(replace(session, harness=(*session.harness, '--model', FABLE),
                                    inspect={**session.inspect, **(inspect or {})}))


def test_the_runner_keeps_a_fallback_of_its_shape():
    report = unit_runner.bounded_status({'step': 's', 'model_fallback': {**FELL, 'detail': 'never carried'}})
    assert report['model_fallback'] == FELL
    # (a report without one is the report as before: no key)
    assert 'model_fallback' not in unit_runner.bounded_status({'step': 's'})
    assert unit_runner.bounded_fallback({**FELL, 'why': 'retention_mode', 'turn': 0}) == {
        **FELL, 'why': 'retention_mode', 'turn': 0}
    # (its numbers up to their limits: the loop's last turn, the row's continuation below a million)
    assert unit_runner.bounded_fallback({**FELL, 'turn': MAX_TURNS - 1}) == {**FELL, 'turn': MAX_TURNS - 1}
    assert unit_runner.bounded_fallback({**FELL, 'continuation': 10**6 - 1}, keys=('turn', 'continuation')) == {
        **FELL, 'continuation': 10**6 - 1}


@pytest.mark.parametrize('fallback', [
    None, 'refusal', [FELL], {**FELL, 'why': 'capacity'}, {**FELL, 'why': ''}, {**FELL, 'from': ''},
    {**FELL, 'to': ''}, {**FELL, 'to': 7}, {**FELL, 'turn': -1}, {**FELL, 'turn': '3'}, {**FELL, 'turn': True},
    {**FELL, 'turn': 3.0}, {key: value for key, value in FELL.items() if key != 'turn'}, {**FELL, 'turn': MAX_TURNS},
    {**FELL, 'turn': 10**18},
])
def test_the_runner_drops_a_fallback_off_its_shape(fallback: Any):
    assert unit_runner.bounded_fallback(fallback) is None
    assert 'model_fallback' not in unit_runner.bounded_status({'step': 's', 'model_fallback': fallback})


def test_a_fallbacks_models_are_cut_and_scrubbed():
    long = 'm' * 500
    secret = 'AKIA' + 'Z' * 16
    kept = unit_runner.bounded_fallback({**FELL, 'from': long, 'to': f'model {secret}'})
    assert kept is not None
    assert kept['from'] == 'm' * unit_runner.MAX_MODEL_CHARACTERS
    assert secret not in kept['to']


def test_the_runners_whys_and_limits_are_the_harnesss_and_the_pages():
    # (unit_runner.py ships alone in the images: it names them itself)
    assert unit_runner.FALLBACK_WHYS == model_choice.FALLBACK_WHYS
    assert unit_runner.FALLBACK_LIMITS['turn'] == MAX_TURNS
    # (the Converse loop falls back by the very mapping the supervisor checks a report against)
    assert converse_loop.FALLBACK is model_choice.FALLBACK
    schema = re.search(r'const ModelFallbackSchema = z\.object\(\{(.*?)\}\)', FRONTEND_API.read_text(), re.DOTALL)
    assert schema is not None
    whys = re.search(r'why: z\.enum\(\[(.*?)\]\)', schema.group(1))
    assert whys is not None
    assert re.findall(r"'([a-z_]+)'", whys.group(1)) == list(model_choice.FALLBACK_WHYS)


def test_the_row_keeps_a_fallback_of_the_sessions_own_model_and_its_fallback(world: World):
    session = _on_fable(world, 'pass')
    assert fallback_seen(session, None) == {}
    assert fallback_seen(session, AgentStatus()) == {}
    assert fallback_seen(session, AgentStatus(model_fallback=FELL)) == {'model_fallback': {**FELL, 'continuation': 0}}
    # (the continuation it came in)
    assert fallback_seen(replace(session, continuation=2), AgentStatus(model_fallback=FELL)) == {
        'model_fallback': {**FELL, 'continuation': 2}}


@pytest.mark.parametrize('forged', [
    {**FELL, 'from': SONNET},                 # (not the session's own model)
    {**FELL, 'to': SONNET},                   # (not its model's fallback)
    {**FELL, 'from': OPUS, 'to': FABLE},      # (the pair turned round)
    {**FELL, 'why': 'capacity'},              # (not a why the harness has)
])
def test_the_row_keeps_no_fallback_the_session_could_not_have_made(world: World, forged: dict[str, Any]):
    # The report is in the agent's home, which the session may write: a pair or a why the platform never makes is
    # dropped.
    assert fallback_seen(_on_fable(world, 'pass'), AgentStatus(model_fallback=forged)) == {}
    # (and Fable's own pair on a session launched on another model, Opus, or on a launch with no model)
    on_opus = world.launch(agent_id='fixer-2', code='pass')
    on_opus = world.store.save(replace(on_opus, harness=(*on_opus.harness, '--model', OPUS)))
    assert fallback_seen(on_opus, AgentStatus(model_fallback=FELL)) == {}
    assert fallback_seen(world.launch(agent_id='fixer-4', code='pass'), AgentStatus(model_fallback=FELL)) == {}


def _working(world: World) -> AgentSession:
    """The session once a tick has seen it working (its harness started)."""
    for _ in range(300):
        world.supervisor.tick(1000)
        if (now := world.session()).status == 'working':
            return now
    raise AssertionError('the session never worked')


def _exited(world: World, session: AgentSession, exec_id: str) -> None:
    """Back once the session's harness command has ended (at most 30 s)."""
    deadline = time.monotonic() + 30
    while world.runtime.poll_exec(session.vm, exec_id) is None:
        assert time.monotonic() < deadline, 'its harness never exited'
        time.sleep(0.02)


def _ticked_until(world: World, step: str, now: int) -> int:
    """Ticks (the lease renewed) until the row's step reads ``step``; the last tick's time."""
    for _ in range(600):
        now += 1
        world.renew(now)
        world.supervisor.tick(now)
        if world.session().inspect.get('step') == step:
            return now
        time.sleep(0.01)
    raise AssertionError(f'the step never read {step}')


@pytest.mark.parametrize('kept', [None, {**FELL, 'continuation': 0}])
def test_a_fallback_reported_just_before_the_session_ends_is_on_its_row(world: World, kept: Any, tmp_path: Path):
    # (and it replaces the one the row had)
    session = _on_fable(world, _harness(tmp_path, _report('finished', LATER)),
                        {'model_fallback': kept} if kept else None)
    started = _working(world)
    assert started.inspect.get('model_fallback') == kept   # (read before the harness reported anything)
    _go(tmp_path, 0)
    _exited(world, session, str(started.exec_id))   # its harness reports, and exits before the next tick
    world.supervisor.tick(1060)
    ended = world.session()
    assert ended.status == 'done'
    assert ended.inspect['model_fallback'] == {**LATER, 'continuation': 0}


def test_a_later_report_without_a_fallback_keeps_the_one_on_the_row_and_one_with_replaces_it(world: World,
                                                                                             tmp_path: Path):
    _on_fable(world, _harness(tmp_path, _report('first', FELL), _report('later'), _report('again', LATER),
                              then='time.sleep(60)'))
    _go(tmp_path, 0)
    now = _ticked_until(world, 'first', 1000)
    assert world.session().inspect['model_fallback'] == {**FELL, 'continuation': 0}
    _go(tmp_path, 1)
    now = _ticked_until(world, 'later', now)   # (the report without one was read)
    assert world.session().inspect['model_fallback'] == {**FELL, 'continuation': 0}
    _go(tmp_path, 2)
    _ticked_until(world, 'again', now)
    assert world.session().inspect['model_fallback'] == {**LATER, 'continuation': 0}


def test_the_overview_answers_the_rows_fallback_checked_again(world: World):
    session = world.launch(code='pass')
    row_fallback = {**FELL, 'continuation': 1}
    assert agent_extras('run', _with(session, row_fallback), None)['model_fallback'] == row_fallback
    assert agent_extras('run', session, None)['model_fallback'] is None
    for bad in ({**row_fallback, 'why': 'other'}, {**row_fallback, 'continuation': -1}, FELL, 'refusal',
                {**row_fallback, 'continuation': 10**6}, {**row_fallback, 'turn': MAX_TURNS}):
        assert agent_extras('run', _with(session, bad), None)['model_fallback'] is None


def _with(session: AgentSession, fallback: object) -> AgentSession:
    return replace(session, inspect={**session.inspect, 'model_fallback': fallback})
