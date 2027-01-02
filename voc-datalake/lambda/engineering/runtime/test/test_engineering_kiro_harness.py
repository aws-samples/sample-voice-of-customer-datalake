"""The Kiro harness (7.53.00): kiro-cli over ACP, driven against a scripted fake ``kiro-cli acp`` (``fake_kiro.py``, a
real child process speaking ACP on stdio as kiro-cli 3.4.0 did in the probe): prompt, steer, cancel, load, permission
refusal, and what never reaches kiro-cli (its own tools, the checkout as its directory, the key outside its env)."""
from __future__ import annotations

import io
import json
import os
import stat
import sys
import tarfile
from pathlib import Path
from typing import Any, ClassVar

import pytest

from engineering.runtime.checkpoints import artifact_prefix
from engineering.runtime.harness.acp import AcpClient, AcpError
from engineering.runtime.harness.converse_loop import COORDINATOR_NUDGE
from engineering.runtime.harness.interface import AgentSession
from engineering.runtime.harness.kiro import (
    CONTINUE_LOADED,
    KIRO_ARGV,
    KiroAcp,
    KiroNotOffered,
    StateRefused,
    compiled_config,
    kiro_env,
    pack_sessions,
    permission_answer,
    session_agent,
    ssm_key,
    unpack_sessions,
)
from engineering.runtime.harness.kiro_pin import KIRO_CLI_VERSION, kiro_model
from engineering.runtime.harness.ports import PAUSE, InboxMessage
from engineering.runtime.harness.tools import STEER
from engineering.runtime.harness.transcript import Transcript
from engineering.runtime.test.harness_fakes import HARNESS_COMMIT, RUN_ID, World, world
from engineering.test.fake_clients import recorded

CONFIGS = Path(__file__).resolve().parents[4] / 'templates' / 'orchestration' / 'kiro-agents'
FAKE = Path(__file__).with_name('fake_kiro.py')
KEY = 'kiro-test-key-0123456789'
TOOL_ENV = {'VOC_RUN_ID': RUN_ID, 'VOC_AGENT_ID': 'fixer-1', 'AWS_REGION': 'us-east-1',
            'AWS_CONFIG_FILE': '/run/voc/aws-config'}
HARNESS_ENV = {'HTTPS_PROXY': 'http://127.0.0.1:3128', 'NO_PROXY': '127.0.0.1,localhost',
               'AWS_CONFIG_FILE': '/run/voc/aws-config', 'VOC_RUN_ID': RUN_ID}


def _transcribed(w: World) -> Transcript:
    transcript = Transcript(w.store, artifact_prefix(RUN_ID, 'fixer-1', HARNESS_COMMIT, 1, 'transcripts'))
    w.session.context.transcript = transcript
    return transcript


def _events(w: World) -> list[dict[str, Any]]:
    """Every transcript event held or written, in order."""
    transcript = w.session.context.transcript
    assert transcript is not None
    transcript.flush_quietly()
    lines = [line for key, body in sorted(w.store.objects.items()) if '/_transcripts/' in key
             for line in body.decode().splitlines()]
    return [json.loads(line) for line in lines]


def _own_events(w: World) -> list[dict[str, Any]]:
    """The events this session's transcript wrote, in its chunks' order: never another session's (a continuation's
    store holds the paused session's chunks too, under the same attempt's prefix)."""
    transcript = w.session.context.transcript
    assert transcript is not None
    transcript.flush_quietly()
    return [json.loads(line) for key in transcript.written for line in w.store.objects[key].decode().splitlines()]


def _fake(tmp_path: Path, scenario: dict[str, Any], name: str = 'kiro-cli') -> tuple[str, Path]:
    """The fake as an executable at an absolute path (as the image's /usr/local/bin/kiro-cli), and its log."""
    log = tmp_path / f'{name}.log'
    with open(tmp_path / f'{name}.json', 'w') as stream:
        json.dump({**scenario, 'log': str(log)}, stream)
    binary = tmp_path / name
    binary.write_text(f'#!/bin/sh\nexec "{sys.executable}" -I "{FAKE}" "{tmp_path / f"{name}.json"}" "$@"\n')
    binary.chmod(binary.stat().st_mode | stat.S_IEXEC)
    return str(binary), log


def _log(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def _received(path: Path, method: str) -> list[dict[str, Any]]:
    return [entry['in'] for entry in _log(path) if entry.get('in', {}).get('method') == method]


def _adapter(binary: str, w: World, **kwargs: Any) -> KiroAcp:
    return KiroAcp(binary=binary, version=KIRO_CLI_VERSION, agent_home=w.home, environment=HARNESS_ENV,
                   tool_env=TOOL_ENV, key=lambda: KEY, configs_dir=str(CONFIGS), poll_seconds=0.05,
                   timeouts={'exit': 5, 'cancel': 10, 'finish': 2}, **kwargs)


def _finish(**extra: Any) -> dict[str, Any]:
    return {'tool': '@voc/finish', 'finish': True, **extra}


def _one_turn(tmp_path: Path, model: str) -> tuple[World, str, Path]:
    """A fixer's session on ``model``, its transcript kept, and a fake kiro-cli whose one turn finishes: the session,
    the binary and its log."""
    w = world(tmp_path)
    w.session.context.model = model
    _transcribed(w)
    binary, log = _fake(tmp_path, {'turns': [[_finish(), {'stop': 'end_turn'}]]})
    return w, binary, log


# -- kiro-cli 3.12.0 (7.615.00; the Mac VoC's six points, voc-lead's 21:51) ------------------------------------------


def test_every_launch_names_the_v3_engine_explicitly():
    """A headless run naming no engine runs V2 (Kiro's headless doc), and the key owner's fallback models are V3's only:
    the adapter's argv names it, and the fake answers nothing else (``fake_kiro.main``)."""
    assert KIRO_ARGV == ('acp', '--agent-engine=v3')


@pytest.mark.parametrize('version', [1, 2], ids=['ours', 'newer'])
def test_an_initialize_answered_with_the_clis_own_protocol_version_is_not_refused(tmp_path, version):
    """3.10.3 and later answer ``initialize`` with the protocol version they support; the harness reads only their
    capabilities from it, so a session runs either way."""
    w = world(tmp_path)
    _transcribed(w)
    binary, _log = _fake(tmp_path, {'protocol_version': version, 'turns': [[_finish(), {'stop': 'end_turn'}]]})
    try:
        ending = _adapter(binary, w).run(w.session)
    except AcpError as raised:   # (a refusal judged at the comparison, voc-eval2's 01:55)
        ending = type(raised).__name__
    assert ending == 'done'


def test_a_config_the_cli_upgrades_in_place_is_the_sessions_copy_never_the_images(tmp_path):
    """3.6.0's V3 engine upgrades an eligible V2 agent config in place before it starts: it can only reach the copy
    the adapter writes into the session's own home, so the image's compiled configs stay as built, and each session
    starts from them again."""
    before = {path.name: path.read_bytes() for path in sorted(CONFIGS.glob('*.json'))}
    w = world(tmp_path)
    _transcribed(w)
    binary, _log = _fake(tmp_path, {'upgrade_agents': True, 'turns': [[_finish(), {'stop': 'end_turn'}]]})
    ended = _adapter(binary, w).run(w.session)
    copy = json.loads((Path(w.home) / '.voc' / 'kiro' / 'home' / '.kiro' / 'agents' / 'fixer.json').read_text())
    after = {path.name: path.read_bytes() for path in sorted(CONFIGS.glob('*.json'))}
    assert (ended, copy.get('upgraded_by'), after == before) == ('done', 'fake-v3', True)


def test_the_check_takes_the_pinned_version_as_kiro_cli_prints_it():
    """``kiro-cli --version`` prints ``kiro-cli <version>`` (no documented change to 3.12.0); a near version is not it."""
    assert KIRO_CLI_VERSION == '3.12.0'


@pytest.mark.parametrize('shown', ['3.12', '3.12.00', '13.12.0', '3.1.20'])
def test_a_near_version_is_refused(tmp_path, shown):
    w = world(tmp_path)
    binary, _ = _fake(tmp_path, {'version': shown})
    with pytest.raises(KiroNotOffered, match=r'not the pinned kiro-cli 3\.12\.0'):
        _adapter(binary, w).run(w.session)


# -- prompt, the config, the environment ----------------------------------------------------------------------------


def test_a_prompt_runs_to_its_finish_in_an_isolated_home_with_only_the_platforms_tools(tmp_path):
    w = world(tmp_path)
    _transcribed(w)
    binary, log = _fake(tmp_path, {'turns': [[{'think': 'look at parse'}, {'say': 'I will fix the parser.'},
                                              _finish(), {'stop': 'end_turn'}]]})
    assert _adapter(binary, w).run(w.session) == 'done'
    assert w.session.finished_elsewhere is True
    started = next(entry for entry in _log(log) if entry.get('started'))
    home = Path(w.home) / '.voc' / 'kiro' / 'home'
    # kiro-cli: its own home, an empty working directory there (never the checkout), the key in its environment only,
    # and none of the harness's AWS variables.
    assert started['cwd'] == str(home / 'work')
    assert started['key_set'] is True
    assert started['agents'] == ['fixer']
    assert 'AWS_CONFIG_FILE' not in started['env']
    assert 'VOC_RUN_ID' not in started['env']
    assert {'HOME', 'HTTPS_PROXY', 'KIRO_API_KEY', 'PATH', 'TMPDIR'} <= set(started['env'])
    config = json.loads((home / '.kiro' / 'agents' / 'fixer.json').read_text())
    names = sorted(spec.name for spec in w.session.tools.specs)
    assert config['tools'] == ['@voc']
    assert config['allowedTools'] == [f'@voc/{name}' for name in names]
    assert config['permissions'] == {'rules': [{'capability': 'mcp', 'match': [f'voc/{name}' for name in names],
                                                'effect': 'allow'}]}
    assert f'<<<DATA <name> {w.session.context.fence}>>>' in config['prompt']
    server = config['mcpServers']['voc']
    assert server['command'] == '/opt/voc/python/bin/python3'
    assert server['args'] == ['-I', '/opt/voc/harness.py', 'tool-server']
    assert server['env']['KIRO_API_KEY'] == ''
    assert server['env']['VOC_RUN_ID'] == RUN_ID
    assert server['env']['VOC_SESSION_FILES'] == str(Path(w.home) / '.voc' / 'kiro' / 'session')
    # ACP: no fs or terminal capability; mcpServers forced to []; the role's agent selected; the brief as the prompt.
    initialize = _received(log, 'initialize')[0]['params']
    assert initialize['clientCapabilities'] == {'fs': {'readTextFile': False, 'writeTextFile': False}, 'terminal': False}
    assert _received(log, 'session/new')[0]['params'] == {'cwd': str(home / 'work'), 'mcpServers': []}
    assert _received(log, 'session/set_config_option')[0]['params']['value'] == 'fixer'
    prompt = _received(log, 'session/prompt')[0]['params']['prompt'][0]['text']
    assert 'Make tests/test_parse.py pass.' in prompt
    events = _events(w)
    kinds = [event['kind'] for event in events]
    # The chunks coalesced (one event each), the prompt's stop reason recorded.
    assert [event['text'] for event in events if event['kind'] == 'agent_thought_chunk'] == ['look at parse']
    assert [event['text'] for event in events if event['kind'] == 'agent_message_chunk'] == ['I will fix the parser.']
    assert {'kind': 'prompt_end', 'prompt': 'open', 'stop_reason': 'end_turn'}.items() <= next(
        event for event in events if event['kind'] == 'prompt_end').items()
    assert 'acp_session' in kinds
    # The platform's own calls are the tool server's to record (with their results): none here.
    assert not [event for event in events if event['kind'] == 'tool_call']
    assert KEY not in json.dumps(events)
    assert KEY not in json.dumps(config)


def _prompts_of_an_unfinished_run(tmp_path, w, turns: list[list[dict[str, str]]]) -> list[str]:
    """Run ``turns`` (none calls finish): the session ends done but unfinished; the prompts it was sent."""
    binary, log = _fake(tmp_path, {'turns': turns})
    assert _adapter(binary, w).run(w.session) == 'done'
    assert w.session.finished_elsewhere is False
    return [frame['params']['prompt'][0]['text'] for frame in _received(log, 'session/prompt')]


def test_a_turn_without_finish_is_nudged_once_then_ends_unfinished(tmp_path):
    w = world(tmp_path)
    prompts = _prompts_of_an_unfinished_run(tmp_path, w, [[{'say': 'hm'}], [{'say': 'still hm'}]])
    assert len(prompts) == 2
    assert 'call finish' in prompts[1]


def test_a_turn_that_calls_a_tool_after_the_nudge_re_arms_it(tmp_path):
    """(8.00.00 review, engineering-16) As the Converse loop's: a session nudged once early that then works (a tool
    call) is nudged again at its next idle turn end, never ended by it; two idle turns in a row still end it."""
    w = world(tmp_path)
    prompts = _prompts_of_an_unfinished_run(tmp_path, w, [[{'say': 'hm'}],
                                                          [{'tool': '@voc/report_progress'}, {'say': 'worked a while'}],
                                                          [{'say': 'idle again'}], [{'say': 'never asked'}]])
    # The opening, the first nudge (its turn called a tool), a second nudge; that turn idle ends the session.
    assert len(prompts) == 3
    assert all('call finish' in prompt for prompt in prompts[1:])


def test_the_coordinator_is_nudged_to_wait_for_its_agents_never_to_finish_while_they_work(tmp_path):
    w = world(tmp_path, role='coordinator')
    binary, log = _fake(tmp_path, {'turns': [[{'say': 'classify running'}], [{'say': 'still running'}]]})
    _adapter(binary, w).run(w.session)
    prompts = [frame['params']['prompt'][0]['text'] for frame in _received(log, 'session/prompt')]
    assert prompts[1] == COORDINATOR_NUDGE


# -- steering -------------------------------------------------------------------------------------------------------


def test_steering_is_a_prompt_mid_turn_in_the_steering_fence_and_kiro_goes_on_with_it(tmp_path):
    w = world(tmp_path)
    _transcribed(w)
    steer = InboxMessage(kind=STEER, summary='try the fix in ops.py first', event_id='ev-steer-1',
                         sender='coordinator-1')
    w.inbox.queued = [[], [], [steer]]
    binary, log = _fake(tmp_path, {'turns': [[{'say': 'working'}, {'hold': True}], [_finish()]]})
    assert _adapter(binary, w).run(w.session) == 'done'
    prompts = _received(log, 'session/prompt')
    assert len(prompts) == 2
    assert not _received(log, 'session/cancel')
    steering = prompts[1]['params']['prompt'][0]['text']
    fence = w.session.context.fence
    assert f'<<<STEERING steer:coordinator-1 {fence}>>>' in steering
    assert 'try the fix in ops.py first' in steering
    assert 'below the platform rules' in steering
    ends = [(event['prompt'], event['stop_reason']) for event in _events(w) if event['kind'] == 'prompt_end']
    assert ends == [('open', 'cancelled'), ('steer', 'end_turn')]
    assert any(event['kind'] == 'steer' and event['by'] == 'coordinator-1' for event in _events(w))
    # It reached the model with the prompt: done once the model saves notes after it (the CLI's rule).
    assert 'ev-steer-1' in w.session.seen_since_save


@pytest.mark.parametrize(('role', 'woken'), [('coordinator', True), ('fixer', False)])
def test_steering_wakes_a_coordinators_wait_under_way_in_its_tool_server(tmp_path, role: str, woken: bool):
    # (7.54.00) Its tool server answers one call at a time: a wait_for_agents under way would hold the steered turn's
    # next call for up to its 25 minutes, so the adapter leaves the server a wake beside the prompt.
    w = world(tmp_path, role=role)
    w.inbox.queued = [[], [], [InboxMessage(kind=STEER, summary='keep the signature', event_id='ev-steer-2',
                                            sender='human:person-1')]]
    binary, _ = _fake(tmp_path, {'turns': [[{'say': 'waiting'}, {'hold': True}], [_finish()]]})
    assert _adapter(binary, w).run(w.session) == 'done'
    session_files = Path(w.home) / '.voc' / 'kiro' / 'session'
    assert bool(list(session_files.glob('wake-*.json'))) is woken


# -- stop (cancel) and resume (load) --------------------------------------------------------------------------------


#: The first session's turn: what it says, and its save_checkpoint (which the harness saves, and flushes the
#: transcript with, once it reads the tool server's file).
SAID = {'say': 'first half'}
SAVED = {'tool': '@voc/save_checkpoint', 'notes': 'parser half done'}


def _paused(tmp_path: Path, turn: tuple[dict[str, Any], ...] = (SAID, SAVED)) -> tuple[World, Path, dict[str, Any]]:
    w = world(tmp_path)
    _transcribed(w)
    w.inbox.queued = [[], [], [InboxMessage(kind=PAUSE, event_id='ev-pause')]]
    binary, log = _fake(tmp_path, {'turns': [[*turn, {'hold': True}]]})
    assert _adapter(binary, w).run(w.session) == 'paused'
    states = [json.loads(body) for key, body in sorted(w.store.objects.items()) if '/_checkpoints/' in key]
    return w, log, states[-1]


def _continuing(tmp_path: Path, turn: tuple[dict[str, Any], ...] = (SAID, SAVED)) -> tuple[World, World]:
    """A new process's session continuing the paused one (``_paused``, in ``first``) from its checkpoint, its store
    holding what the first one saved; and the first one's world."""
    first, _, state = _paused(tmp_path / 'first', turn)
    w = world(tmp_path / 'second')
    _transcribed(w)
    w.store.objects.update(first.store.objects)
    w.session.restored = state
    return w, first



def test_a_pause_cancels_the_turn_ends_kiro_and_saves_its_session_with_the_checkpoint(tmp_path):
    w, log, last = _paused(tmp_path)
    assert _received(log, 'session/cancel') == [{'jsonrpc': '2.0', 'method': 'session/cancel',
                                                 'params': {'sessionId': 'sess_fake-1'}}]
    assert w.inbox.finished == ['ev-pause']
    kiro = last['position']['kiro']
    assert kiro['session_id'] == 'sess_fake-1'
    assert kiro['state'].startswith(artifact_prefix(RUN_ID, 'fixer-1', HARNESS_COMMIT, 1, 'kiro'))
    with tarfile.open(fileobj=io.BytesIO(w.store.objects[kiro['state']]), mode='r:gz') as archive:
        assert archive.getnames() == ['ws/sess_fake-1/messages.jsonl']
    assert last['notes'] == 'parser half done'
    assert [event['stop_reason'] for event in _events(w) if event['kind'] == 'prompt_end'] == ['cancelled']


def test_a_continuation_loads_the_saved_session_by_its_id_in_a_new_process(tmp_path):
    # (The first session's save_checkpoint before its 'first half': the order load made, which puts the chunk in the
    # paused session's second transcript chunk; the other order is the next test.)
    _loads_the_saved_session(tmp_path, (SAVED, SAID))


def test_a_continuation_after_the_text_was_said_first_loads_the_saved_session(tmp_path):
    _loads_the_saved_session(tmp_path, (SAID, SAVED))


def _loads_the_saved_session(tmp_path: Path, turn: tuple[dict[str, Any], ...]) -> None:
    # (Which of the first session's chunks holds 'first half' depends on whether the harness read it before the
    # save_checkpoint flush, so this reads each session's own chunks, never the store's.)
    w, first = _continuing(tmp_path, turn)
    assert 'first half' in [event.get('text') for event in _own_events(first)]
    binary, log = _fake(tmp_path / 'second', {'turns': [[_finish()]]})
    assert _adapter(binary, w).run(w.session) == 'done'
    assert _received(log, 'session/load')[0]['params']['sessionId'] == 'sess_fake-1'
    assert not _received(log, 'session/new')
    assert _received(log, 'session/prompt')[0]['params']['prompt'][0]['text'] == CONTINUE_LOADED
    events = _own_events(w)
    loaded = next(event for event in events if event['kind'] == 'acp_session')
    assert loaded['loaded'] is True
    assert loaded['replayed'] >= 2
    # The replayed history is not recorded again (the first session's transcript has it).
    assert 'first half' not in [event.get('text') for event in events]


def test_a_session_kiro_cannot_load_opens_a_new_one_from_the_checkpoints_notes(tmp_path):
    w, _ = _continuing(tmp_path)
    w.session.notes = 'parser half done'
    binary, log = _fake(tmp_path / 'second', {'turns': [[_finish()]], 'load_session': False})
    assert _adapter(binary, w).run(w.session) == 'done'
    assert not _received(log, 'session/load')
    assert _received(log, 'session/new')
    assert 'parser half done' in _received(log, 'session/prompt')[0]['params']['prompt'][0]['text']
    why = next(event for event in _events(w) if event['kind'] == 'acp_session')
    assert why['loaded'] is False
    assert 'does not load' in why['why_not']


def test_a_child_runs_agent_loads_its_parents_session_from_the_seed(tmp_path):
    from engineering.runtime.harness import seed
    w = world(tmp_path)
    _transcribed(w)
    parent = tmp_path / 'parent-sessions' / 'ws' / 'sess_parent'
    parent.mkdir(parents=True)
    (parent / 'messages.jsonl').write_text(json.dumps({'kind': 'user', 'text': 'the parent brief'}) + '\n')
    key = seed.kiro_key(RUN_ID, 'task-0')
    w.store.objects[key] = pack_sessions(str(tmp_path / 'parent-sessions'))
    w.session.seed = {'parent': {'run_id': '01JD3R4NZXQ7Y2W8K4M6P9T0CD', 'agent_id': 'fixer-2', 'task_id': 'task-0',
                                 'attempt': 1, 'commit': HARNESS_COMMIT},
                      'kiro': {'session_id': 'sess_parent', 'state': key}}
    binary, log = _fake(tmp_path, {'turns': [[_finish()]]})
    assert _adapter(binary, w).run(w.session) == 'done'
    assert _received(log, 'session/load')[0]['params']['sessionId'] == 'sess_parent'
    first = _received(log, 'session/prompt')[0]['params']['prompt'][0]['text']
    assert first.startswith(CONTINUE_LOADED)
    assert 'A person resumed that earlier run (01JD3R4NZXQ7Y2W8K4M6P9T0CD)' in first


def test_a_saved_state_outside_the_agents_own_keys_is_never_restored(tmp_path):
    w = world(tmp_path)
    _transcribed(w)
    w.session.restored = {'position': {'kiro': {'session_id': 'sess_x', 'state': f'ws/default/runs/{RUN_ID}/other/x.tgz'}}}
    binary, log = _fake(tmp_path, {'turns': [[_finish()]]})
    assert _adapter(binary, w).run(w.session) == 'done'
    assert not _received(log, 'session/load')
    assert 'not under this agent' in next(event for event in _events(w) if event['kind'] == 'acp_session')['why_not']


# -- the permission policy ------------------------------------------------------------------------------------------


def test_permission_requests_are_answered_by_the_harness_policy_fail_closed(tmp_path):
    w = world(tmp_path)
    _transcribed(w)
    binary, log = _fake(tmp_path, {'turns': [[{'ask': '@voc/secret_tool'}, {'ask': 'ls -la'},
                                              {'ask': '@voc/report_progress'}, {'fs': '/etc/hostname'},
                                              _finish()]]})
    assert _adapter(binary, w).run(w.session) == 'done'
    answers = {entry['answered']: entry for entry in _log(log) if 'answered' in entry}
    permissions = [entry['with']['result']['outcome'] for entry in _log(log)
                   if entry.get('answered') == 'session/request_permission']
    assert [outcome.get('optionId', '').rsplit('-', 1)[0] for outcome in permissions] == [
        'reject_once', 'reject_once', 'allow_once']
    # A method the client offers none of is method-not-found, never an allow.
    assert answers['fs/read_text_file']['with']['error']['code'] == -32601
    decisions = [(event.get('title'), event['decision']) for event in _events(w) if event['kind'] == 'permission']
    assert decisions == [('@voc/secret_tool', 'refused'), ('ls -la', 'refused'), ('@voc/report_progress', 'allowed'),
                         (None, 'refused')]
    # The refused calls are in the transcript with their results (the tool server never saw them).
    results = [(event['tool'], event['status']) for event in _events(w) if event['kind'] == 'tool_result']
    assert results == [('secret_tool', 'failed'), ('kiro:ls_la', 'failed')]


def test_the_policy_never_allows_always_and_cancels_when_it_cannot_answer():
    allowed = frozenset({'finish'})
    options = [{'optionId': 'a', 'kind': 'allow_always'}, {'optionId': 'b', 'kind': 'reject_always'}]
    for title in ('@voc/finish', '@voc/run'):
        assert permission_answer({'toolCall': {'title': title}, 'options': options}, allowed).answer == {
            'outcome': {'outcome': 'cancelled'}}
    assert permission_answer({}, allowed).decision == 'cancelled'
    assert permission_answer({'toolCall': {'title': '@voc/../finish'}, 'options': [
        {'optionId': 'r', 'kind': 'reject_once'}]}, allowed).decision == 'refused'


# -- failing closed -------------------------------------------------------------------------------------------------


def test_kiro_selecting_another_agent_is_a_crash_with_the_work_saved(tmp_path):
    w = world(tmp_path)
    binary, _ = _fake(tmp_path, {'refuse_mode': True})
    with pytest.raises(AcpError, match='did not select the fixer agent'):
        _adapter(binary, w).run(w.session)
    assert [key for key in w.store.objects if '/_checkpoints/' in key]


def test_kiro_ending_mid_turn_is_a_crash(tmp_path):
    w = world(tmp_path)
    binary, _ = _fake(tmp_path, {'turns': [[{'say': 'bye'}, {'exit': True}]]})
    with pytest.raises(AcpError, match='kiro-cli ended'):
        _adapter(binary, w).run(w.session)


def test_a_kiro_cli_that_is_missing_or_not_the_pinned_version_is_refused(tmp_path):
    w = world(tmp_path)
    with pytest.raises(KiroNotOffered, match='not an installed kiro-cli'):
        _adapter('kiro-cli', w).run(w.session)
    binary, _ = _fake(tmp_path, {'version': '3.5.0'})   # (7.615.00: the pin before)
    with pytest.raises(KiroNotOffered, match=r'not the pinned kiro-cli 3\.12\.0'):
        _adapter(binary, w).run(w.session)


def test_a_role_with_no_compiled_config_or_one_with_kiros_own_tools_is_refused(tmp_path):
    with pytest.raises(KiroNotOffered, match='no compiled Kiro config'):
        compiled_config('nobody', str(CONFIGS))
    bad = tmp_path / 'fixer.json'
    bad.write_text(json.dumps({**json.loads((CONFIGS / 'fixer.json').read_text()), 'tools': ['@voc', 'shell']}))
    with pytest.raises(KiroNotOffered, match='offers Kiro tools'):
        compiled_config('fixer', str(tmp_path))
    bad.write_text(json.dumps({**json.loads((CONFIGS / 'fixer.json').read_text()),
                               'mcpServers': {'voc': {'command': '/bin/sh', 'args': []}}}))
    with pytest.raises(KiroNotOffered, match='tool server other than'):
        compiled_config('fixer', str(tmp_path))


def test_every_compiled_config_passes_the_harness_check():
    for path in sorted(CONFIGS.glob('*.json')):
        assert compiled_config(path.stem, str(CONFIGS))['tools'] == ['@voc']


def test_the_session_agent_serves_exactly_the_toolboxs_tools_from_its_registry(tmp_path):
    w = world(tmp_path, role='fixer')
    session: AgentSession = w.session
    config = session_agent(session, {'description': 'd'}, {'VOC_RUN_ID': RUN_ID, 'KIRO_API_KEY': KEY})
    assert config['allowedTools'] == sorted(f'@voc/{spec.name}' for spec in session.tools.specs)
    assert config['mcpServers']['voc']['env']['KIRO_API_KEY'] == ''
    assert config['mcpServers']['voc']['timeout'] > 3_600_000


def test_the_session_agent_runs_the_sessions_model_by_kiros_name_never_kiros_default(tmp_path):
    w = world(tmp_path, role='fixer')
    w.session.context.model = 'global.anthropic.claude-sonnet-5-5'
    assert session_agent(w.session, {'description': 'd'}, {})['model'] == 'claude-sonnet-5.5'
    # (a model Kiro has no name for: no pin, so Kiro's own default)
    w.session.context.model = 'amazon.nova-pro-v1:0'
    assert 'model' not in session_agent(w.session, {'description': 'd'}, {})


@pytest.mark.parametrize(('model_id', 'kiro'), [
    ('global.anthropic.claude-sonnet-5-5', 'claude-sonnet-5.5'),
    ('global.anthropic.claude-opus-5-5', 'claude-opus-5.5'),
    ('global.anthropic.claude-haiku-5-5', 'claude-haiku-5.5'),
    ('global.anthropic.claude-opus-5', 'claude-opus-5'),
    ('global.anthropic.claude-sonnet-4-6', 'claude-sonnet-4.6'),
    ('global.anthropic.claude-haiku-4-5-20251001-v1:0', 'claude-haiku-4.5'),
    ('anthropic.claude-opus-4-8', 'claude-opus-4.8'),
    ('amazon.nova-pro-v1:0', None),
    ('global.anthropic.claude-sonnet-5-5 ', None),
    ('', None),
])
def test_kiros_name_for_a_claude_model(model_id, kiro):
    assert kiro_model(model_id) == kiro


def test_a_session_runs_its_skills_model_then_its_effort_selected_after_the_agent(tmp_path):
    w, binary, log = _one_turn(tmp_path, 'global.anthropic.claude-sonnet-5-5')
    assert _adapter(binary, w).run(w.session) == 'done'
    home = Path(w.home) / '.voc' / 'kiro' / 'home'
    assert json.loads((home / '.kiro' / 'agents' / 'fixer.json').read_text())['model'] == 'claude-sonnet-5.5'
    # (the model is set and checked whatever the agent brought (7.58.00); Kiro's model choice resets the effort to its
    # default, so the model's effort comes after it)
    assert [(e['configured'], e['value']) for e in _log(log) if 'configured' in e] == [
        ('mode', 'fixer'), ('model', 'claude-sonnet-5.5'), ('effortLevel', 'high')]
    assert w.session.context.status.step == 'kiro session started on claude-sonnet-5.5 at high effort'
    assert not [e for e in _events(w) if e['kind'] == 'kiro_settings']


def test_each_turn_records_its_answering_model_as_unverified_beside_the_model_asked_for(tmp_path):
    """(7.615.00, slice D2d; voc-lead's 2026-12-18 04:55) Kiro's transcript names the model that answered each turn, in
    a field nobody has seen yet: until the first live 3.12.0 session shows it, a turn records its answering model as
    null, ``model_source: unverified``, beside the model the session asked for; never a guessed field's value."""
    w, binary, _log = _one_turn(tmp_path, 'global.anthropic.claude-sonnet-5-5')
    assert _adapter(binary, w).run(w.session) == 'done'
    ends = [{name: event.get(name) for name in ('answered_by', 'model_source', 'asked')}
            for event in _events(w) if event['kind'] == 'prompt_end']
    assert ends == [{'answered_by': None, 'model_source': 'unverified', 'asked': 'claude-sonnet-5.5'}]


def test_a_cards_effort_is_the_kiro_sessions_effort(tmp_path):
    # (7.607.00) The launch's --effort (the card's ``model.effort``) in place of the model's own level (medium for Opus).
    w, binary, log = _one_turn(tmp_path, 'global.anthropic.claude-opus-5-5')
    assert _adapter(binary, w, effort='high').run(w.session) == 'done'
    assert ([(e['configured'], e['value']) for e in _log(log) if 'configured' in e],
            w.session.context.status.step) == (
        [('mode', 'fixer'), ('model', 'claude-opus-5.5'), ('effortLevel', 'high')],
        'kiro session started on claude-opus-5.5 at high effort')


def test_a_cards_effort_never_reaches_a_kiro_model_the_table_does_not_name(tmp_path):
    # (7.607.00) A launch's chosen Kiro model outside KIRO_EFFORT runs at Kiro's own effort, whatever the card says.
    w, binary, log = _one_turn(tmp_path, 'global.anthropic.claude-opus-5-5')
    assert _adapter(binary, w, model='claude-sonnet-4.5', effort='max').run(w.session) == 'done'   # (offered, not in the table)
    assert ([e['configured'] for e in _log(log) if 'configured' in e],
            [e for e in _events(w) if e['kind'] == 'kiro_settings']) == (['mode', 'model'], [])


def test_an_effort_kiro_runs_already_is_not_set_again(tmp_path):
    w, binary, log = _one_turn(tmp_path, 'global.anthropic.claude-opus-5-5')   # (medium: Kiro's default after the model)
    assert _adapter(binary, w).run(w.session) == 'done'
    assert [e['configured'] for e in _log(log) if 'configured' in e] == ['mode', 'model']
    assert w.session.context.status.step == 'kiro session started on claude-opus-5.5 at medium effort'


@pytest.mark.parametrize('scenario', [{'ignore': ['effortLevel']}, {'refuse_effort': 'no such option'}])
def test_an_effort_kiro_does_not_take_is_recorded_and_the_session_goes_on(tmp_path, scenario):
    w = world(tmp_path)
    w.session.context.model = 'global.anthropic.claude-sonnet-5-5'
    _transcribed(w)
    binary, _ = _fake(tmp_path, {**scenario, 'turns': [[_finish(), {'stop': 'end_turn'}]]})
    assert _adapter(binary, w).run(w.session) == 'done'
    [event] = [e for e in _events(w) if e['kind'] == 'kiro_settings']
    if 'ignore' in scenario:
        assert event['effortLevel'] == {'wanted': 'high', 'current': 'medium'}
    else:
        assert event['effortLevel'] == {'wanted': 'high', 'current': 'medium', 'refused': 'no such option'}
    assert 'model' not in event   # (a model Kiro does not take stops the step instead: test_engineering_kiro_model.py)


def test_a_model_with_no_effort_of_its_own_runs_at_kiros(tmp_path):
    w = world(tmp_path)
    w.session.context.model = 'global.anthropic.claude-opus-5'
    _transcribed(w)
    binary, log = _fake(tmp_path, {'models': ['auto', 'claude-opus-5'], 'turns': [[_finish(), {'stop': 'end_turn'}]]})
    assert _adapter(binary, w).run(w.session) == 'done'
    assert [e['configured'] for e in _log(log) if 'configured' in e] == ['mode', 'model']
    assert not [e for e in _events(w) if e['kind'] == 'kiro_settings']


def test_kiros_environment_is_built_never_inherited():
    env = kiro_env('/h', {**HARNESS_ENV, 'AWS_SECRET_ACCESS_KEY': 'x', 'VOC_BOARD_URL': 'u'}, KEY)
    assert env['KIRO_API_KEY'] == KEY
    assert env['HOME'] == '/h'
    assert env['HTTPS_PROXY'] == HARNESS_ENV['HTTPS_PROXY']
    assert not {'AWS_SECRET_ACCESS_KEY', 'VOC_BOARD_URL', 'AWS_CONFIG_FILE'} & set(env)


# -- the key --------------------------------------------------------------------------------------------------------


class _Ssm:
    def __init__(self, value: str = KEY, error: Exception | None = None) -> None:
        self.value, self.error, self.asked = value, error, []

    def get_parameter(self, **request: Any) -> dict[str, Any]:
        recorded(self.asked, request, self.error)
        return {'Parameter': {'Value': self.value + '\n'}}


def test_the_key_is_read_decrypted_from_exactly_the_deployments_parameter():
    ssm = _Ssm()
    assert ssm_key('/b-voc/engineering-kiro/api-key', 'us-west-2', ssm)() == KEY
    assert ssm.asked == [{'Name': '/b-voc/engineering-kiro/api-key', 'WithDecryption': True}]
    # Never a connection's parameter, nor (7.58.00) the key's old place under the connections' path.
    for elsewhere in ('/voc/engineering/conn-1', '/voc/engineering/_kiro/api-key', '/b-voc/engineering/_kiro/api-key'):
        with pytest.raises(KiroNotOffered):
            ssm_key(elsewhere, 'us-west-2', ssm)


def test_a_key_that_cannot_be_read_says_why_never_what_it_held():
    class Refused(Exception):
        response: ClassVar[dict[str, Any]] = {'Error': {'Code': 'ParameterNotFound', 'Message': f'not {KEY}'}}

    with pytest.raises(KiroNotOffered) as raised:
        ssm_key('/voc/engineering-kiro/api-key', 'us-east-1', _Ssm(error=Refused()))()
    assert 'ParameterNotFound' in str(raised.value)
    assert KEY not in str(raised.value)
    with pytest.raises(KiroNotOffered, match='holds no key'):
        ssm_key('/voc/engineering-kiro/api-key', 'us-east-1', _Ssm(value=' '))()


# -- the saved state ------------------------------------------------------------------------------------------------


def test_the_session_state_packs_plain_files_and_cuts_a_line_being_written(tmp_path):
    root = tmp_path / 'sessions'
    (root / 'ws' / 'sess_a').mkdir(parents=True)
    (root / 'ws' / 'sess_a' / 'messages.jsonl').write_bytes(b'{"a":1}\n{"b":')
    (root / 'ws' / 'sess_a' / 'session.json').write_text('{}')
    os.symlink('/etc/hostname', root / 'ws' / 'sess_a' / 'link')
    body = pack_sessions(str(root))
    target = tmp_path / 'restored'
    assert unpack_sessions(body, str(target)) == 2
    assert (target / 'ws' / 'sess_a' / 'messages.jsonl').read_bytes() == b'{"a":1}\n'
    assert not (target / 'ws' / 'sess_a' / 'link').exists()


@pytest.mark.parametrize('name', ['../escape', '/abs/path', 'a/../../b'])
def test_a_state_with_an_entry_off_its_shape_is_refused(tmp_path, name):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w:gz') as archive:
        info = tarfile.TarInfo(name)
        info.size = 1
        archive.addfile(info, io.BytesIO(b'x'))
    with pytest.raises(StateRefused):
        unpack_sessions(buffer.getvalue(), str(tmp_path / 'out'))
    assert not (tmp_path / 'escape').exists()


def test_a_state_holding_a_link_is_refused(tmp_path):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w:gz') as archive:
        info = tarfile.TarInfo('ws/link')
        info.type, info.linkname = tarfile.SYMTYPE, '/etc/passwd'
        archive.addfile(info)
    with pytest.raises(StateRefused):
        unpack_sessions(buffer.getvalue(), str(tmp_path / 'out'))


# -- the ACP client's own bounds ------------------------------------------------------------------------------------


class _Pipe(io.StringIO):
    def flush(self) -> None:  # (nothing to flush)
        return None


def test_the_client_sends_only_its_methods_and_drops_frames_over_the_cap_or_to_no_request(monkeypatch):
    from engineering.runtime.harness import acp
    monkeypatch.setattr(acp, 'MAX_FRAME_BYTES', 200)
    frames = '\n'.join([json.dumps({'jsonrpc': '2.0', 'method': 'session/update', 'params': {'x': 'y' * 300}}),
                        json.dumps({'jsonrpc': '2.0', 'id': 99, 'result': {}}), '[1]', 'not json',
                        json.dumps({'jsonrpc': '2.0', 'id': 1, 'result': {'ok': True}})]) + '\n'
    seen: list[Any] = []
    stdin = _Pipe()
    client = AcpClient(stdin, io.StringIO(frames), on_request=lambda _method, _params: None,
                       on_notification=seen.append)
    for method in ('fs/read_text_file', 'terminal/create', 'session/delete'):
        with pytest.raises(ValueError, match='not a method this client sends'):
            client.request(method, {})
    with pytest.raises(ValueError, match='not a notification this client sends'):
        client.notify('session/prompt', {})
    ident = client.request('initialize', {})
    assert client.wait(ident, 5) == {'ok': True}
    assert seen == []
    assert client.dropped == 4


class _Recorded(io.StringIO):
    """A stdout that records the longest piece it handed the reader."""

    longest = 0

    def readline(self, size: int = -1, /) -> str:
        line = super().readline(size)
        self.longest = max(self.longest, len(line))
        return line


def test_a_line_over_the_cap_is_dropped_in_pieces_never_held_whole(monkeypatch):
    """(8.00.00 fix: engineering-15) ``for line in stdout`` read a runaway line whole before its length was checked."""
    from engineering.runtime.harness import acp
    monkeypatch.setattr(acp, 'MAX_FRAME_BYTES', 200)
    answer = json.dumps({'jsonrpc': '2.0', 'id': 1, 'result': {'ok': True}})
    stdout = _Recorded(f'{"y" * 5000}\n{"z" * 201}\n{answer}\n')
    client = AcpClient(_Pipe(), stdout, on_request=lambda _method, _params: None, on_notification=lambda _n: None)
    assert client.wait(client.request('initialize', {}), 5) == {'ok': True}
    assert (client.dropped, stdout.longest) == (2, 201)
