"""The harness's entry point: the session from the agent's environment, its restore, its heartbeat, its exit codes."""
import json
import os
import shutil
import stat
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import pytest
from botocore.awsrequest import AWSResponse
from botocore.compat import HTTPHeaders
from botocore.exceptions import ClientError, EndpointConnectionError, ReadTimeoutError
from botocore.retries.standard import ExponentialBackoff

from engineering.board.model import Task
from engineering.runtime.caps import Timings
from engineering.runtime.checkout import checkout_commands
from engineering.runtime.harness import main as harness_main
from engineering.runtime.harness.board_client import InboxHttp
from engineering.runtime.harness.converse_loop import ModelTimedOut
from engineering.runtime.harness.kiro import KiroAcp
from engineering.runtime.harness.main import Ports, S3Store, build_session, main
from engineering.runtime.harness.model_wait import WAITING_ON_THE_MODEL, ModelWait
from engineering.runtime.harness.ports import HarnessPortNotWired, PendingHarnessPorts, TaskBrief
from engineering.runtime.harness.role_tools import PatchNotJudged
from engineering.runtime.harness.runner_client import RunnerClient
from engineering.runtime.harness.tool_server import SessionFiles, crash_checkpoint, sync_notes
from engineering.runtime.liveness import judge
from engineering.runtime.ports import Lease
from engineering.runtime.test.conftest import BUCKET
from engineering.runtime.test.harness_fakes import (
    BRIEF,
    FakeBedrock,
    FakeBoard,
    FakeBroker,
    FakeInbox,
    FakeRunner,
    use,
    world,
)
from engineering.runtime.test.test_engineering_caps import SESSION as SUPERVISED
from engineering.runtime.test.test_engineering_coordinator import FakePlanner
from engineering.runtime.test.test_engineering_images import (
    DATALAKE,
    IMAGES,
    KB_MODULES,
    RUNTIME,
    SHARED,
    SHIPPED,
    SHIPPED_SHARED_DATA,
)
from engineering.runtime.understand_end import own_notes_agent, package_notes
from engineering.runtime.unit_runner import Runner, serve
from engineering.workspace.layout import parse_agent_key

PREFIX = 'ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-1/'
CHECKPOINTS = 'ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-1/commits/cccccccccccccccccccccccccccccccccccccccc/_checkpoints/attempt-1/'
PATCHES = 'ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-1/commits/cccccccccccccccccccccccccccccccccccccccc/_patches/attempt-1/'
#: The test's own git, by absolute path (the fixture repository it builds is the test's, not a session's).
GIT_BIN = shutil.which('git') or '/usr/bin/git'


@dataclass
class BeatingBoard(FakeBoard):
    """Says when ``wanted`` heartbeats have come."""

    wanted: int = 1
    beat: threading.Event = field(default_factory=threading.Event)

    def renewed(self) -> None:
        if len(self.heartbeats) >= self.wanted:
            self.beat.set()


def _env(tmp_path: Any, **extra: str) -> dict[str, str]:
    (tmp_path / 'home').mkdir(exist_ok=True)
    return {'VOC_RUN_ID': '01JD3R4NZXQ7Y2W8K4M6P9T0AB', 'VOC_AGENT_ID': 'fixer-1', 'VOC_TASK_ID': 'task-1', 'VOC_ROLE': 'fixer',
            'VOC_WORKSPACE_BUCKET': BUCKET, 'VOC_COMMIT': 'c' * 40, 'AWS_REGION': 'us-east-1', 'AWS_CONFIG_FILE': '/run/voc/aws-config',
            'HOME': str(tmp_path / 'home'), **extra}


def _ports(board: FakeBoard | None = None) -> Ports:
    return Ports(board=board or FakeBoard(), inbox=FakeInbox(), broker=FakeBroker())


def _run_to_finish(s3: Any, env: dict[str, str], board: FakeBoard) -> None:
    """One converse session on ``board`` whose model finishes at once."""
    main(['run', '--adapter', 'converse', '--model', 'model-a'], env, s3=s3, ports=_ports(board),
         runner=FakeRunner(), bedrock=lambda: FakeBedrock([[use('finish', summary='ok')]]))


def _session(s3: Any, tmp_path: Any, runner: FakeRunner | None = None, **extra: str) -> Any:
    return build_session(_env(tmp_path, **extra), s3=s3, ports=_ports(), runner=runner or FakeRunner(),
                         checkout=str(tmp_path))


def test_the_session_comes_from_the_agents_environment_and_restores_its_own_checkpoint(aws, tmp_path):
    s3, _ = aws
    key = f'{CHECKPOINTS}000007-abcd.json'
    s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps({'position': {'turn': 3}, 'notes': 'n', 'plan': ['p']}))
    session = _session(s3, tmp_path, VOC_RESTORE_KEY=key)
    assert (session.context.task_id, session.context.own_prefix) == ('task-1', PREFIX)
    assert (session.restored_seq, session.notes, session.plan) == (7, 'n', ['p'])
    assert session.checkpoint(turn=1).startswith(f'{CHECKPOINTS}000008-')



@dataclass
class PausedInbox:
    """The board's inbox op holding one old pause: every read answers it, as the window behind the tail does."""

    reads: list[int] = field(default_factory=list)

    def post(self, body: dict[str, Any]) -> dict[str, Any]:
        self.reads.append(body['after'])
        return {'messages': [{'seq': 1, 'event_id': 'E-PAUSE', 'type': 'signal.pause', 'summary': 'pause'}],
                'next': 0}


def test_a_continuation_does_not_take_again_the_pause_its_first_session_acted_on(aws, tmp_path):
    s3, _ = aws
    board = PausedInbox()
    first = _inbox_session(s3, tmp_path, board)
    assert first.take_messages() == ([], True)
    key = first.checkpoint(turn=4)  # the pause's checkpoint
    saved = json.loads(s3.get_object(Bucket=BUCKET, Key=key)['Body'].read())
    assert saved['position']['inbox'] == {'after': 0, 'done': [{'id': 'E-PAUSE', 'seq': 1}]}
    # The continuation reads the inbox again (the old pause still answers) and takes nothing: no second pause.
    assert _inbox_session(s3, tmp_path, board, VOC_RESTORE_KEY=key).take_messages() == ([], False)
    assert board.reads == [0, 0]


def test_a_checkpoints_cursor_is_handed_to_the_inbox_whatever_it_holds(aws, tmp_path):
    s3, _ = aws
    key = f'{CHECKPOINTS}000002-abcd.json'
    s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps({'position': {'turn': 1, 'inbox': 'nonsense'}, 'notes': ''}))
    ports = _ports()
    build_session(_env(tmp_path, VOC_RESTORE_KEY=key), s3=s3, ports=ports, runner=FakeRunner(), checkout=str(tmp_path))
    assert isinstance(ports.inbox, FakeInbox)
    assert ports.inbox.resumed == 'nonsense'  # handed on; InboxHttp.resume ignores what is not a cursor

def _checkpoint_with_a_tree(s3: Any) -> str:
    """A checkpoint of the agent's whose working tree is a patch under its own keys; the checkpoint's key."""
    tree = f'{PATCHES}checkpoint-000003-ab.diff'
    s3.put_object(Bucket=BUCKET, Key=tree, Body=b'diff --git a/x b/x\n')
    key = f'{CHECKPOINTS}000003-ab.json'
    s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps({'position': {'turn': 1}, 'notes': '', 'patch': tree}))
    return key


def test_a_continuation_puts_its_working_tree_back_on_the_fresh_checkout(aws, tmp_path):
    s3, _ = aws
    runner = FakeRunner()
    _session(s3, tmp_path, runner, VOC_RESTORE_KEY=_checkpoint_with_a_tree(s3))
    applied = [call for call in runner.calls if 'apply' in call['argv']]
    assert len(applied) == 1
    assert '--git-dir=../repo.git' in applied[0]['argv']
    assert not applied[0]['repository_code']
    patch = Path(applied[0]['argv'][-1])
    assert patch.read_bytes() == b'diff --git a/x b/x\n'


def _vm_directory(root: Path, cache: Path, commit: str) -> RunnerClient:
    """A session's /work at ``root`` with the commit checked out from ``cache``, and a client of its own runner."""
    for part in ('work', 'home', 'secrets'):
        (root / part).mkdir(parents=True)
    runner = Runner(str(root / 'work'), sandbox=False, secrets_dir=str(root / 'secrets'), agent_home=str(root / 'home'))
    server = serve('127.0.0.1', 0, runner, 'agent')
    threading.Thread(target=server.serve_forever, daemon=True).start()
    client = RunnerClient(f'http://127.0.0.1:{server.server_address[1]}', sleep=lambda _s: time.sleep(0.02))
    for command in checkout_commands(commit, [], 0, source=f'file://{cache}'):
        assert client.run(command.argv, timeout_seconds=60, repository_code=False, in_checkout=False)['exit_code'] == 0
    return client


def test_a_working_tree_survives_a_continuation_on_real_git_and_lands_only_in_the_checkout(aws, tmp_path):
    s3, _ = aws
    cache, commit = fixture_repository(tmp_path)
    first = _vm_directory(tmp_path / 'vm-1', cache, commit)
    env = _env(tmp_path, VOC_ROLE='fixer')
    session = build_session(env, s3=s3, ports=_ports(), runner=first, checkout=str(tmp_path / 'vm-1/work/repo'))
    (tmp_path / 'vm-1/work/repo/src/parse.py').write_text('new\n')
    (tmp_path / 'vm-1/work/repo/src/added.py').write_text('added\n')
    # A file named like the agent's git directory's own: inside the checkout it is only a file of the checkout.
    (tmp_path / 'vm-1/work/repo/repo.git').mkdir()
    (tmp_path / 'vm-1/work/repo/repo.git/commondir').write_text('../repo/evil\n')
    key = session.checkpoint(turn=1)

    second = _vm_directory(tmp_path / 'vm-2', cache, commit)
    build_session({**env, 'VOC_RESTORE_KEY': key}, s3=s3, ports=_ports(), runner=second,
                  checkout=str(tmp_path / 'vm-2/work/repo'))
    work = tmp_path / 'vm-2/work'
    # Open to repository code again (a formatter may rewrite them), as the checkout leaves its own files.
    for written in ('repo/src/parse.py', 'repo/src/added.py', 'repo/src'):
        assert (work / written).stat().st_mode & stat.S_IWGRP
    assert (work / 'repo/src/parse.py').read_text() == 'new\n'
    assert (work / 'repo/src/added.py').read_text() == 'added\n'
    assert (work / 'repo/repo.git/commondir').read_text() == '../repo/evil\n'
    assert not (work / 'repo.git' / 'commondir').exists()
    assert sorted(path.name for path in work.iterdir()) == ['repo', 'repo.git']


@dataclass
class GateBoard(FakeBoard):
    """The board's brief of a gate's task, naming the submitted patch it judges."""

    patch: str = ''

    def brief(self, *, run_id: str, task_id: str) -> TaskBrief:
        super().brief(run_id=run_id, task_id=task_id)
        return replace(BRIEF, patch=self.patch)


def run_git(*argv: str) -> str:
    """The test's own git (a fixture repository is the test's, never a session's): what it prints."""
    return subprocess.run([GIT_BIN, '-c', 'user.name=Example', '-c', 'user.email=dev@example.org', '-c',
                           'init.defaultBranch=main', *argv], check=True, capture_output=True, text=True).stdout.strip()


def fixture_repository(tmp_path: Path, files: dict[str, str] | None = None) -> tuple[Path, str]:
    """A repository of ``files`` (src/parse.py by default) at ``tmp_path / 'origin'``: its bare cache (what a
    checkout clones) and its commit."""
    origin, cache = tmp_path / 'origin', tmp_path / 'cache.git'
    for name, text in (files or {'src/parse.py': 'old\n'}).items():
        (origin / name).parent.mkdir(parents=True, exist_ok=True)
        (origin / name).write_text(text)
    for argv in (['init', '--quiet', str(origin)], ['-C', str(origin), 'add', '.'],
                 ['-C', str(origin), 'commit', '--quiet', '-m', 'first'], ['clone', '--quiet', '--bare', str(origin),
                                                                        str(cache)]):
        run_git(*argv)
    return cache, run_git('-C', str(origin), 'rev-parse', 'HEAD')


def _fixers_patch(s3: Any, tmp_path: Path, cache: Path, commit: str) -> str:
    """The fixer's change to ``src/parse.py``, submitted as a patch on the run's commit (real git): its key."""
    fixer = build_session(_env(tmp_path), s3=s3, ports=_ports(), runner=_vm_directory(tmp_path / 'vm-f', cache, commit),
                          checkout=str(tmp_path / 'vm-f/work/repo'))
    (tmp_path / 'vm-f/work/repo/src/parse.py').write_text('new\n')
    return json.loads(fixer.tools.call('submit_work', {'summary': 'the fix'}).text)['patch']


def test_a_gate_checks_the_submitted_patch_and_records_the_tree_git_hashed_across_a_continuation(aws, tmp_path):
    s3, _ = aws
    cache, commit = fixture_repository(tmp_path)
    submitted = _fixers_patch(s3, tmp_path, cache, commit)
    # The tree of the fixed commit, as git hashes it in the fixer's own checkout.
    fixed = run_git(f'--git-dir={tmp_path}/vm-f/work/repo.git', 'write-tree')
    env = _env(tmp_path, VOC_ROLE='gate-runner', VOC_AGENT_ID='gate-runner-2', VOC_TASK_ID='task-4')
    runner = _vm_directory(tmp_path / 'vm-g1', cache, commit)
    # The checkout opens its files to the group after git wrote them, which changes their times: a second later, they
    # differ from the index's (git compares whole seconds), as after a slow checkout. (Its content is unchanged.)
    time.sleep(1.1)
    os.utime(tmp_path / 'vm-g1/work/repo/src/parse.py')
    gate = build_session(env, s3=s3, ports=Ports(board=GateBoard(patch=submitted), inbox=FakeInbox(),
                                                 broker=FakeBroker()),
                         runner=runner, checkout=str(tmp_path / 'vm-g1/work/repo'))
    # Before anything runs, the checkout holds the change and the harness hashed its tree: the fixer's.
    assert ((tmp_path / 'vm-g1/work/repo/src/parse.py').read_text(), gate.context.gate_tree) == ('new\n', fixed)
    # A check writes a file; the checkpoint's working tree is a patch on the judged tree, never the fix again.
    (tmp_path / 'vm-g1/work/repo/build.log').write_text('3 passed\n')
    key = gate.checkpoint(turn=1)
    tree = json.loads(s3.get_object(Bucket=BUCKET, Key=key)['Body'].read())['patch']
    snapshot = s3.get_object(Bucket=BUCKET, Key=tree)['Body'].read()
    assert b'build.log' in snapshot
    assert b'parse.py' not in snapshot
    again = build_session({**env, 'VOC_RESTORE_KEY': key}, s3=s3,
                          ports=Ports(board=GateBoard(patch='planted'), inbox=FakeInbox(), broker=FakeBroker()),
                          runner=_vm_directory(tmp_path / 'vm-g2', cache, commit),
                          checkout=str(tmp_path / 'vm-g2/work/repo'))
    # The continuation judges the patch its checkpoint's brief names, hashed again, its working tree put back on top.
    work = tmp_path / 'vm-g2/work/repo'
    assert (again.context.gate_tree, again.context.brief.patch) == (fixed, submitted)
    assert ((work / 'src/parse.py').read_text(), (work / 'build.log').read_text()) == ('new\n', '3 passed\n')
    again.context.checks.append({'name': 'pytest -q', 'status': 'pass'})
    again.context.gate_ran = True   # (as run_gate records it)
    # The check's build.log changed the checkout: hashed again by real git, its tree is not the judged one, so no GO.
    drifted = again.tools.call('write_gate_record', {'verdict': 'GO', 'tree_hash': fixed})
    assert drifted.error
    assert f'which differs from the judged {fixed}' in drifted.text
    # Once the check's output is gone the tree is the judged one again, and its GO names it.
    (work / 'build.log').unlink()
    record = json.loads(again.tools.call('write_gate_record', {'verdict': 'GO', 'tree_hash': 'f' * 40}).text)['key']
    assert json.loads(s3.get_object(Bucket=BUCKET, Key=record)['Body'].read())['tree_hash'] == fixed


def test_a_reviewers_session_starts_on_its_checkout_with_the_submitted_patch_applied_and_reads_it(aws, tmp_path,
                                                                                                  monkeypatch):
    # (7.54.00: the first live run's commit reviewer could not read the fixer's patch, 01M7QXJN02WSFMG92VWWZ00NKB)
    s3, _ = aws
    cache, commit = fixture_repository(tmp_path)
    submitted = _fixers_patch(s3, tmp_path, cache, commit)
    env = _env(tmp_path, VOC_ROLE='commit-reviewer', VOC_AGENT_ID='commit-reviewer-4', VOC_TASK_ID='task-3')
    reviewer = build_session(env, s3=s3, ports=Ports(board=GateBoard(patch=submitted), inbox=FakeInbox(),
                                                     broker=FakeBroker()),
                             runner=_vm_directory(tmp_path / 'vm-r', cache, commit),
                             checkout=str(tmp_path / 'vm-r/work/repo'))
    # Before the model's first turn, the checkout holds the change (real git), and the diff reads as data.
    assert ((tmp_path / 'vm-r/work/repo/src/parse.py').read_text(), reviewer.context.patch_unapplied) == ('new\n', '')
    read = reviewer.tools.call('read_patch', {})
    assert not read.error
    assert '-old\n+new' in read.text
    assert 'src/parse.py (+1 -1)' in read.text
    # Its tool server (kiro-cli's) is handed that patch's key (the tool server reads no brief), and only that one.
    handed: list[dict[str, str]] = []

    def adapter(args: Any, tool_env: dict[str, str], bedrock: Any) -> Any:
        del args
        handed.append(dict(tool_env))
        return harness_main.ConverseAdapter(bedrock(), 'model-a')

    monkeypatch.setattr(harness_main, 'adapter_for', adapter)
    main(['run', '--adapter', 'converse', '--model', 'model-a'], {**env, 'VOC_PATCH_KEY': 'planted'}, s3=s3,
         ports=Ports(board=GateBoard(patch=submitted), inbox=FakeInbox(), broker=FakeBroker()),
         runner=_vm_directory(tmp_path / 'vm-r2', cache, commit), bedrock=lambda: FakeBedrock([
             [use('read_patch')], [use('write_review', verdict='approve', reasons=['the one-line fix'])],
             [use('finish', summary='approved')]]))
    assert handed[0]['VOC_PATCH_KEY'] == submitted
    server = build_session({**env, 'VOC_PATCH_KEY': submitted}, s3=s3, ports=_ports(), runner=FakeRunner(),
                           checkout=str(tmp_path / 'vm-r/work/repo'), restore=False)
    assert server.context.brief.patch == submitted
    assert not server.tools.call('read_patch', {}).error


def test_on_aws_today_a_fixers_submit_work_stops_its_session_at_the_broker_not_wired_yet(aws, tmp_path):
    s3, _ = aws
    # The ports main wires on AWS: the board's URL, and the broker still pending.
    fixer = build_session(_env(tmp_path), s3=s3, ports=Ports(board=FakeBoard(), inbox=FakeInbox(),
                                                             broker=PendingHarnessPorts()),
                          runner=FakeRunner(), checkout=str(tmp_path))
    with pytest.raises(HarnessPortNotWired, match=r'broker\.submit'):
        fixer.tools.call('submit_work', {'summary': 'the fix'})
    # Its patch was written under its own keys, but nothing is recorded on its task: the gate has none to judge yet.
    written = s3.list_objects_v2(Bucket=BUCKET, Prefix=PATCHES).get('Contents', [])
    assert (len(written), fixer.context.result_keys) == (1, [])


def test_a_gates_patch_that_does_not_apply_stops_the_session_before_anything_runs(aws, tmp_path):
    s3, _ = aws
    submitted = f'ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-3/commits/{"c" * 40}/_patches/attempt-1/t-1.diff'
    s3.put_object(Bucket=BUCKET, Key=submitted, Body=b'diff --git a/x b/x\n')
    runner = FakeRunner(apply_exit=1)
    with pytest.raises(PatchNotJudged, match='does not apply'):
        build_session(_env(tmp_path, VOC_ROLE='final-go', VOC_AGENT_ID='final-go-4'), s3=s3,
                      ports=Ports(board=GateBoard(patch=submitted), inbox=FakeInbox(), broker=FakeBroker()),
                      runner=runner, checkout=str(tmp_path))
    # (the index refreshed and the apply refused: nothing hashed, no repository code)
    assert [call['repository_code'] for call in runner.calls] == [False, False]


def _tool_servers_handed(s3: Any, monkeypatch: pytest.MonkeyPatch) -> tuple[str, list[dict[str, str]]]:
    """A fixer's submitted patch stored in the run's workspace, and the environments the adapter is handed for its
    tool server from now on (the adapter itself the Converse one)."""
    submitted = f'ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-3/commits/{"c" * 40}/_patches/attempt-1/t-1.diff'
    s3.put_object(Bucket=BUCKET, Key=submitted, Body=b'diff --git a/x b/x\n')
    handed: list[dict[str, str]] = []

    def adapter(args: Any, env: dict[str, str], bedrock: Any) -> Any:
        del args
        handed.append(dict(env))
        return harness_main.ConverseAdapter(bedrock(), 'model-a')

    monkeypatch.setattr(harness_main, 'adapter_for', adapter)
    return submitted, handed


def test_the_kiro_tool_server_takes_the_tree_its_harness_hashed_and_nothing_else(aws, tmp_path, monkeypatch):
    s3, _ = aws
    submitted, handed = _tool_servers_handed(s3, monkeypatch)
    env = _env(tmp_path, VOC_ROLE='gate-runner', VOC_AGENT_ID='gate-runner-2', VOC_GATE_TREE='f' * 40)
    main(['run', '--adapter', 'converse', '--model', 'model-a'], env, s3=s3,
         ports=Ports(board=GateBoard(patch=submitted), inbox=FakeInbox(), broker=FakeBroker()),
         runner=FakeRunner(tree='b' * 40), bedrock=lambda: FakeBedrock([[use('finish', summary='ok')]]))
    # The harness's own tree, never the one its start named.
    assert handed[0]['VOC_GATE_TREE'] == 'b' * 40
    server = build_session({**env, 'VOC_GATE_TREE': 'b' * 40}, s3=s3, ports=_ports(), runner=FakeRunner(),
                           checkout=str(tmp_path), restore=False)
    assert server.context.gate_tree == 'b' * 40
    assert build_session({**env, 'VOC_GATE_TREE': 'not-a-tree'}, s3=s3, ports=_ports(), runner=FakeRunner(),
                         checkout=str(tmp_path), restore=False).context.gate_tree == ''


def test_a_committers_tool_server_pushes_the_patch_and_tree_its_harness_judged_to_the_runs_branch(
        aws, tmp_path, monkeypatch):
    # (7.71.02) The committer's checkout has its task's patch applied and hashed as a gate's has; its tool
    # server reads no brief, so it is handed that patch, that tree and the pull request's mode, never the ones the
    # session's start named, and its push names them with the model's message alone.
    s3, _ = aws
    submitted, handed = _tool_servers_handed(s3, monkeypatch)

    class Briefed(GateBoard):
        def brief(self, *, run_id: str, task_id: str) -> TaskBrief:
            return replace(super().brief(run_id=run_id, task_id=task_id), pull_request='ready')

    env = _env(tmp_path, VOC_ROLE='committer', VOC_AGENT_ID='committer-7', VOC_GATE_TREE='f' * 40,
               VOC_PATCH_KEY='planted', VOC_PULL_REQUEST='draft')
    main(['run', '--adapter', 'converse', '--model', 'model-a'], env, s3=s3,
         ports=Ports(board=Briefed(patch=submitted), inbox=FakeInbox(), broker=FakeBroker()),
         runner=FakeRunner(tree='b' * 40), bedrock=lambda: FakeBedrock([[use('finish', summary='ok')]]))
    assert ((handed[0]['VOC_GATE_TREE'], handed[0]['VOC_PATCH_KEY'], handed[0]['VOC_PULL_REQUEST'])
            == ('b' * 40, submitted, 'ready'))
    broker = FakeBroker()
    server = build_session({**env, **handed[0]}, s3=s3, ports=Ports(board=FakeBoard(), inbox=FakeInbox(),
                                                                    broker=broker),
                           runner=FakeRunner(), checkout=str(tmp_path), restore=False)
    assert not server.tools.call('push_commit', {'message': 'Divide with true division'}).error
    [(_, _, _, pushed)] = broker.writes
    assert (pushed['patch'], pushed['tree_hash'], pushed['branch'], server.context.brief.pull_request) == (
        submitted, 'b' * 40, 'voc-agent/01JD3R4NZXQ7Y2W8K4M6P9T0AB-fix', 'ready')


@pytest.mark.parametrize('typed', [{'package': '.'}, {}, {'package': 'src'}], ids=['the-root', 'none', 'another'])
def test_a_mappers_tool_server_writes_its_notes_under_its_tasks_package_which_the_runs_end_reads(
        aws, tmp_path, typed):
    # (7.216.00, the b- check's P2) The mapper of `tests` typed `.` as its package: its notes went under the root's key,
    # which the run's end never takes as `tests`' own, so `tests` got no draft and nothing said so. The brief takes the
    # map's shard from the board's claim, the tool server (which reads no brief) is handed it, never the one its start
    # named, and write_notes writes under it whatever package the model types.
    s3, _ = aws

    class Mapped(FakeBoard):
        def brief(self, *, run_id: str, task_id: str) -> TaskBrief:
            return replace(super().brief(run_id=run_id, task_id=task_id), shard='tests')

    env = _env(tmp_path, VOC_ROLE='mapper', VOC_AGENT_ID='mapper-3', VOC_SHARD='src')
    # (the citations fix: each checkout holds the lines its notes cite, which the harness now checks)
    for checkout, cited in ((tmp_path, 'tests/test_calc.py'), (tmp_path / 'unmapped', 'src/a.py')):
        (checkout / cited).parent.mkdir(parents=True, exist_ok=True)
        (checkout / cited).write_text('def test_add():\n    assert add(1, 2) == 3\n')
    harness = build_session(env, s3=s3, ports=_ports(Mapped()), runner=FakeRunner(), checkout=str(tmp_path))
    handed = harness_main._tool_environment(env, harness.context)
    assert handed.get('VOC_SHARD') == 'tests'
    # (kiro-cli's tool server is started with only TOOL_ENV's names of it and the proxy's: the shard among them)
    args = harness_main._parser().parse_args(['run', '--adapter', 'kiro', '--model', 'model-a', '--kiro-version',
                                              '3.12.0', '--kiro-key-parameter', '/voc/engineering-kiro/api-key'])
    kiro = harness_main.adapter_for(args, handed, lambda: None)
    assert isinstance(kiro, KiroAcp)
    assert kiro.tool_env.get('VOC_SHARD') == 'tests'
    # (a task after no map is handed none, whatever its start named)
    plain = FakeBoard()
    unmapped = build_session(env, s3=s3, ports=_ports(plain), runner=FakeRunner(),
                             checkout=str(tmp_path / 'unmapped'))
    assert harness_main._tool_environment(env, unmapped.context).get('VOC_SHARD') is None
    # (and keeps the package it gives, overriding nothing, so its progress names nothing; since 8.00.00 the mapper's
    # listing of its package follows its first notes, runtime/harness/listing_tools.py, recorded as an output)
    assert not unmapped.tools.call('write_notes', {'package': 'src/', 'shard': 'files-0', 'notes': [
        {'kind': 'convention', 'subject': 'layout', 'claim': 'Sources sit under src.', 'citations': ['src/a.py:1']}]}).error
    assert [seen[3] for seen in plain.progress_seen[-2:]] == ['wrote 1 notes', "wrote the package's listing"]
    board = FakeBoard()
    server = build_session({**env, **handed}, s3=s3, ports=_ports(board), runner=FakeRunner(), checkout=str(tmp_path),
                           restore=False)
    note = {'kind': 'test-strategy', 'subject': 'test layout', 'claim': 'Each module has a test file of its own.',
            'citations': ['tests/test_calc.py:1']}
    answer = server.tools.call('write_notes', {**typed, 'shard': 'files-1', 'notes': [note]})
    key = json.loads(answer.text)['key']
    # (a package typed other than the task's is overridden, and the task's progress, the run's log, says so, before
    # the package's listing, 8.00.00)
    assert [seen[3] for seen in board.progress_seen[-2:]] == [
        f"wrote 1 notes under tests, not under {typed['package']!r} as given" if typed else 'wrote 1 notes',
        "wrote the package's listing"]
    parsed = parse_agent_key(key)
    assert parsed is not None
    assert parsed.package == 'tests'
    body = s3.get_object(Bucket=BUCKET, Key=key)['Body'].read().decode()
    assert [json.loads(line)['package'] for line in body.splitlines()] == ['tests']
    task = Task(task_id='task-1', role='mapper', state='done', title='Map tests', spec='{}', spec_hash='h', depth=0,
                priority=1, attempt=1, lease_agent='mapper-3', result_keys=(key,), shard='tests')
    assert own_notes_agent(key, task, env['VOC_RUN_ID'], env['VOC_COMMIT']) == 'mapper-3'
    assert [n.claim for n in package_notes(body, 'tests').notes] == [note['claim']]


@pytest.mark.parametrize('shard', ['../etc', '/abs', 'tests\nx', 'tests\x00x', 'a*', '-rf', 'a//b', ''],
                         ids=['dot-dot', 'absolute', 'a-newline', 'a-nul', 'a-glob', 'an-option', 'a-double-slash',
                              'empty'])
def test_a_shard_that_is_not_a_plain_path_is_never_taken_by_a_tool_server_or_a_continuation(aws, tmp_path, shard):
    # (7.216.00) Where the shard is read, not only where it is set: the tool server's environment and a checkpoint's
    # saved brief take a plain repository path only, as the board's claim does (board_client.task_shard).
    s3, _ = aws
    env = _env(tmp_path, VOC_ROLE='mapper', VOC_AGENT_ID='mapper-3')
    server = build_session({**env, 'VOC_SHARD': shard}, s3=s3, ports=_ports(), runner=FakeRunner(),
                           checkout=str(tmp_path), restore=False)
    assert server.context.brief.shard == ''
    key = f'{CHECKPOINTS.replace("/fixer-1/", "/mapper-3/")}000002-abcd.json'
    s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps({
        'position': {'turn': 1, 'brief': {'title': 'Map tests', 'instructions': 'Map it.', 'shard': shard}},
        'notes': ''}))
    continued = build_session({**env, 'VOC_RESTORE_KEY': key}, s3=s3, ports=_ports(), runner=FakeRunner(),
                              checkout=str(tmp_path))
    assert (continued.context.brief.title, continued.context.brief.shard) == ('Map tests', '')


class _ToolServerSessions:
    """A session on Kiro: its harness (``build_session``, restoring) and its tool server (started with
    the harness's ``_tool_environment``, never restoring), the tool server's files, and its checkpoint at its end."""

    def __init__(self, aws: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, role: str, agent: str) -> None:
        self.s3, _ = aws
        submitted, _handed = _tool_servers_handed(self.s3, monkeypatch)
        self.env = _env(tmp_path, VOC_ROLE=role, VOC_AGENT_ID=agent)
        self.board, self.files = GateBoard(patch=submitted), SessionFiles(str(tmp_path / 'files'))
        self.tmp_path = tmp_path

    def harness(self, **extra: str) -> Any:
        return build_session({**self.env, **extra}, s3=self.s3,
                             ports=Ports(board=self.board, inbox=FakeInbox(), broker=FakeBroker()),
                             runner=FakeRunner(tree='b' * 40), checkout=str(self.tmp_path))

    def tool_server(self, session: Any) -> Any:
        return build_session({**self.env, **harness_main._tool_environment(self.env, session.context)}, s3=self.s3,
                             ports=_ports(self.board), runner=FakeRunner(), checkout=str(self.tmp_path), restore=False)

    def ended(self, first: Any, ended: str) -> str:
        """``first``'s checkpoint as the session ``ended``: a crash's (``crash_checkpoint``) or its own."""
        if ended == 'crash':
            key = crash_checkpoint(first, self.files)
        else:
            sync_notes(first, self.files, None, 1)
            key = first.checkpoint(turn=1)
        assert key is not None
        return key


@pytest.mark.parametrize('ended', ['checkpoint', 'crash'])
def test_a_continued_writer_on_kiro_keeps_the_push_its_first_tool_server_made_and_finishes_done(
        aws, tmp_path, monkeypatch, ended):
    # (7.71.03) On Kiro the tool server makes the writes, in its own process: its harness takes them from
    # the server's state before its checkpoint, and the continuation's tool server is handed them, so a committer that
    # pushed, then was continued, finishes done rather than going to a person over a push that exists. (Q6, 7.71.04)
    # The checkpoint a crash saves takes them too.
    kiro = _ToolServerSessions(aws, tmp_path, monkeypatch, 'committer', 'committer-7')
    first = kiro.harness()
    server = kiro.tool_server(first)
    kiro.files.record(server.tools.call('push_commit', {'message': 'Divide with true division'}), server.context)
    continued = kiro.harness(VOC_ROLE='committer', VOC_RESTORE_KEY=kiro.ended(first, ended))
    assert harness_main._tool_environment(kiro.env, continued.context)['VOC_HOST_WRITES'] == 'push_commit'
    finished = kiro.tool_server(continued).tools.call('finish', {'summary': 'pushed the fix'})
    assert (finished.text, kiro.board.moves[-1][2]) == ('finished', 'done')
    # A fresh start's tool server is handed none, whatever its start named.
    fresh = kiro.harness(VOC_HOST_WRITES='push_commit')
    assert 'VOC_HOST_WRITES' not in harness_main._tool_environment({**kiro.env, 'VOC_HOST_WRITES': 'push_commit'},
                                                                   fresh.context)


@pytest.mark.parametrize('ended', ['checkpoint', 'crash'])
def test_a_final_gos_refused_read_on_kiro_reaches_its_continuations_tool_server(aws, tmp_path, monkeypatch, ended):
    # (7.610.00) On Kiro a final go's reads are its tool server's: the refusal its read kept there, and the
    # findings' pages read, go to its harness through the server's state, into the harness's checkpoint (a crash's
    # too), and the continuation's tool server is handed them (``VOC_GATE_READS``), so its GO stays refused.
    kiro = _ToolServerSessions(aws, tmp_path, monkeypatch, 'final-go', 'final-go-7')
    first = kiro.harness()
    server = kiro.tool_server(first)
    server.context.gate_read_refused = 'the run holds more than 2000 findings shards at this commit'
    server.context.findings_digest, server.context.findings_pages = 'd' * 64, 2
    server.context.findings_pages_read = {1}
    record = (f'ws/default/runs/{server.context.run_id}/gate-runner-2/commits/'
              f'{server.context.commit}/_gate/attempt-1/record.json')
    server.context.gate_record_go = record
    kiro.files.record(server.tools.call('report_progress', {'text': 'reading the findings'}), server.context)
    again = kiro.tool_server(kiro.harness(VOC_ROLE='final-go', VOC_RESTORE_KEY=kiro.ended(first, ended)))
    carried = tuple(getattr(again.context, name, None)
                    for name in ('gate_read_refused', 'findings_pages', 'findings_pages_read', 'gate_record_go'))
    assert carried == ('the run holds more than 2000 findings shards at this commit', 2, {1}, record)
    # A fresh start's tool server is handed none, whatever its start named.
    planted = json.dumps({'refused': 'planted'})
    fresh = kiro.harness(VOC_GATE_READS=planted)
    assert 'VOC_GATE_READS' not in harness_main._tool_environment({**kiro.env, 'VOC_GATE_READS': planted},
                                                                  fresh.context)


def test_a_working_tree_that_does_not_apply_is_a_crash_never_a_silent_loss(aws, tmp_path):
    s3, _ = aws
    with pytest.raises(RuntimeError, match='does not apply'):
        _session(s3, tmp_path, FakeRunner(apply_exit=1), VOC_RESTORE_KEY=_checkpoint_with_a_tree(s3))


@pytest.mark.parametrize('key', [CHECKPOINTS.replace('fixer-1', 'other-1') + '000001-a.json',
                                 f'{CHECKPOINTS}sub/000001-a.json', f'{PREFIX}notes.json',
                                 CHECKPOINTS.replace('attempt-1', 'attempt-2') + '000001-a.json'],
                         ids=['another-agent', 'nested', 'not-a-checkpoint', 'another-attempt'])
def test_a_restore_key_that_is_not_one_of_the_agents_own_checkpoints_starts_afresh(aws, tmp_path, key):
    s3, _ = aws
    s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps({'position': 1, 'notes': 'planted'}))
    session = _session(s3, tmp_path, VOC_RESTORE_KEY=key)
    assert (session.restored, session.notes) == (None, '')


def test_the_tasks_attempt_names_every_key_the_harness_writes(aws, tmp_path):
    s3, _ = aws
    session = _session(s3, tmp_path, VOC_ATTEMPT='2')
    parsed = parse_agent_key(session.checkpoint(turn=1))
    assert parsed is not None
    assert (parsed.kind, parsed.attempt, parsed.sha, parsed.agent) == ('checkpoints', 2, 'c' * 40, 'fixer-1')
    assert session.context.patches_prefix == PATCHES.replace('attempt-1', 'attempt-2')


def test_an_invalid_checkpoint_is_not_restored(aws, tmp_path):
    s3, _ = aws
    key = f'{CHECKPOINTS}000002-a.json'
    s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps({'position': 1, 'notes': {'api_token': 'x'}}))
    assert _session(s3, tmp_path, VOC_RESTORE_KEY=key).restored is None


def test_the_store_puts_only_under_the_agents_own_keys(aws):
    s3, _ = aws
    store = S3Store(s3, BUCKET, PREFIX)
    for key in ('ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/other-1/x', f'{PREFIX}../other-1/x'):
        with pytest.raises(ValueError, match='own keys'):
            store.put(key, b'x')
    store.put(f'{PATCHES}p.diff', b'x')
    # Create-only (If-None-Match, which the workspace bucket requires): an object is never written over.
    with pytest.raises(ClientError, match='PreconditionFailed'):
        store.put(f'{PATCHES}p.diff', b'y')
    assert s3.get_object(Bucket=BUCKET, Key=f'{PATCHES}p.diff')['Body'].read() == b'x'


def test_run_exits_0_when_done_and_75_when_paused(aws, tmp_path):
    s3, _ = aws
    args = ['run', '--adapter', 'converse', '--model', 'model-a']
    done = FakeBedrock([[use('finish', summary='ok')]])
    assert main(args, _env(tmp_path), s3=s3, ports=_ports(), bedrock=lambda: done, runner=FakeRunner()) == 0
    paused = FakeBedrock([[use('list_files', path='')]] * 200)
    assert main(args, _env(tmp_path), s3=s3, ports=_ports(), bedrock=lambda: paused, runner=FakeRunner()) == 75


def _finished_beside(s3: Any, tmp_path: Any, board: FakeBoard, bedrock: type[FakeBedrock]) -> int:
    """``main``'s exit code for a converse session on ``board`` whose model (a ``bedrock`` fake) answers ``finish``."""
    return main(['run', '--adapter', 'converse', '--model', 'model-a'], _env(tmp_path), s3=s3, ports=_ports(board),
                runner=FakeRunner(), bedrock=lambda: bedrock([[use('finish', summary='ok')]]))


def test_the_lease_is_renewed_while_the_session_runs(aws, tmp_path, monkeypatch):
    s3, _ = aws
    monkeypatch.setattr(harness_main, 'HEARTBEAT_SECONDS', 0.01)
    board = BeatingBoard(wanted=2)

    class SlowBedrock(FakeBedrock):
        def converse(self, **request: Any) -> dict[str, Any]:
            board.beat.wait(5)
            return super().converse(**request)

    assert _finished_beside(s3, tmp_path, board, SlowBedrock) == 0
    # The first renewal is main's own; the second can only come from the thread renewing while the session runs.
    assert len(board.heartbeats) >= 2
    assert board.heartbeats[1] == ('01JD3R4NZXQ7Y2W8K4M6P9T0AB', 'task-1', 'fixer-1')


@dataclass
class FlakyBoard(BeatingBoard):
    """Its first heartbeat fails; the next ones are recorded."""

    failed: int = 0

    def heartbeat(self, *, run_id: str, task_id: str, agent_id: str) -> None:
        if not self.failed:
            self.failed += 1
            raise OSError('the board is not answering')
        super().heartbeat(run_id=run_id, task_id=task_id, agent_id=agent_id)


def test_a_failed_heartbeat_does_not_end_the_renewals(monkeypatch):
    monkeypatch.setattr(harness_main, 'HEARTBEAT_SECONDS', 0.01)
    board, stop = FlakyBoard(), threading.Event()
    ids = {'VOC_RUN_ID': '01JD3R4NZXQ7Y2W8K4M6P9T0AB', 'VOC_TASK_ID': 'task-1', 'VOC_AGENT_ID': 'fixer-1'}
    harness_main._renew(board, ids)  # fails, and is said
    beating = threading.Thread(target=harness_main._heartbeat, args=(board, ids, stop), daemon=True)
    beating.start()
    assert board.beat.wait(5)
    stop.set()
    beating.join(5)
    assert board.failed == 1
    assert board.heartbeats[0] == ('01JD3R4NZXQ7Y2W8K4M6P9T0AB', 'task-1', 'fixer-1')


# -- a model call in flight counts as liveness (7.58.01, the review gate's R2-3) ---------------------------------------
IDS = {'VOC_RUN_ID': '01JD3R4NZXQ7Y2W8K4M6P9T0AB', 'VOC_TASK_ID': 'task-1', 'VOC_AGENT_ID': 'fixer-1'}
#: The longest a request to the model can run (its connection and its read), and botocore's longest wait before it sends
#: one again (its backoff's cap, and the most a service's x-amz-retry-after adds to it).
LONGEST_REQUEST = harness_main.BEDROCK_CONNECT_TIMEOUT + harness_main.BEDROCK_READ_TIMEOUT
LONGEST_BACKOFF = vars(ExponentialBackoff)['_MAX_BACKOFF'] + vars(ExponentialBackoff)['_RETRY_AFTER_MAX_ADDITIONAL']


@dataclass
class ClockedBoard(FakeBoard):
    """The task's lease as the supervisor reads it: when it was renewed and its progress reported, on ``clock``."""

    clock: list[float] = field(default_factory=lambda: [0.0])
    renewed_at: float = 0.0
    progress_at: float = 0.0

    def heartbeat(self, *, run_id: str, task_id: str, agent_id: str) -> None:
        super().heartbeat(run_id=run_id, task_id=task_id, agent_id=agent_id)
        self.renewed_at = self.clock[0]

    def progress(self, run_id: str, task_id: str, agent_id: str, step: str, *, waiting: bool = False) -> None:
        super().progress(run_id, task_id, agent_id, step, waiting=waiting)
        self.progress_at = self.clock[0]


@pytest.mark.parametrize('phase', [0, 1, 30, 59], ids=lambda phase: f'heartbeat-at-{phase}s')
@pytest.mark.parametrize('reported', [True, False], ids=['reported', 'unreported-as-in-7.58.00'])
def test_a_model_call_longer_than_the_stall_rule_does_not_get_its_task_stopped(tmp_path, monkeypatch, phase,
                                                                              reported):
    """The harness's real Bedrock client: a reply cut at the cap, then its call again, whose request times out; every
    request as long as the client waits for one. The heartbeat beats once a minute (at each ``phase``) and reports each
    request once; the supervisor judges the task every second. Without the line (7.58.00) the task is stopped mid-call.
    The timed-out request is never sent again (7.63.00: botocore would have sent it up to 8 times, each one reported,
    for 81 minutes): the session ends as ``ModelTimedOut`` after its two requests, 20 minutes, never stopped."""
    for name, value in (('AWS_ACCESS_KEY_ID', 'testing'), ('AWS_SECRET_ACCESS_KEY', 'testing')):
        monkeypatch.setenv(name, value)
    monkeypatch.delenv('AWS_SESSION_TOKEN', raising=False)
    timings, now = Timings(), [0.0]
    board = ClockedBoard(clock=now)
    wait = ModelWait(after=harness_main.HEARTBEAT_SECONDS, clock=lambda: now[0])
    supervised, verdicts = [SUPERVISED], []

    def spend(seconds: int) -> None:
        for _ in range(seconds):
            now[0] += 1
            if (now[0] - phase) % harness_main.HEARTBEAT_SECONDS == 0:
                harness_main.beat(board, IDS, wait if reported else None)
            lease = Lease(task_id='task-1', agent_id='fixer-1', renewed_at=board.renewed_at,
                          last_progress_at=board.progress_at)
            verdict = judge(supervised[0], lease, int(now[0]), timings)
            if verdict in ('ask_state', 'clear_ask'):
                supervised[0] = replace(supervised[0], asked_at=int(now[0]) if verdict == 'ask_state' else None)
            verdicts.append(verdict)

    cut = {'output': {'message': {'role': 'assistant', 'content': [
        {'text': 'I will now wri'}, use('write_file', 'cut-1', path='src/from_a_cut_reply.py', text='cut')]}},
        'stopReason': 'max_tokens', 'usage': {'inputTokens': 1, 'outputTokens': 32_000, 'totalTokens': 32_001},
        'metrics': {'latencyMs': 1}}
    sends: list[int] = []

    def send(request: Any, **_: Any) -> AWSResponse:
        sends.append(int(now[0]))
        spend(LONGEST_REQUEST)
        if len(sends) == 1:
            return AWSResponse(request.url, 200, HTTPHeaders(), _Raw(json.dumps(cut).encode()))
        raise ReadTimeoutError(endpoint_url=request.url)

    client = harness_main.bedrock_client('us-east-1', wait)
    client.meta.events.register('before-send.bedrock-runtime.Converse', send)
    w = world(tmp_path)
    w.session.context.model_wait = wait
    with pytest.raises(ModelTimedOut, match="did not answer within the client's read timeout"):
        harness_main.ConverseAdapter(client, 'model-a').run(w.session)
    assert sends == [0, LONGEST_REQUEST]   # (the cut reply's call again, and no request after its timeout)
    assert now[0] == 2 * LONGEST_REQUEST   # (bounded: two requests, 20 minutes 20 seconds)
    assert timings.stall_after < LONGEST_REQUEST
    assert now[0] > timings.stall_after + timings.answer_window
    lines = [step for *_, step in board.progress_seen]
    if reported:
        assert lines == [WAITING_ON_THE_MODEL] * 2   # (one line per request, never one a minute)
        assert not {'stalled', 'crashed'} & set(verdicts)
    else:
        assert (lines, 'stalled' in verdicts) == ([], True)
    assert not os.path.exists(os.path.join(tmp_path, 'repo', 'src', 'from_a_cut_reply.py'))


def test_a_read_timeout_is_never_sent_again_but_a_server_error_is():
    """botocore's ``needs-retry`` for Converse: a read timeout is ``ModelTimedOut`` at once, anything else (no
    exception, a connection error) left to botocore's retries."""
    with pytest.raises(ModelTimedOut) as raised:
        harness_main.no_resend_after_a_read_timeout(caught_exception=ReadTimeoutError(endpoint_url='https://b'),
                                                    attempts=1)
    assert isinstance(raised.value.__cause__, ReadTimeoutError)
    assert harness_main.no_resend_after_a_read_timeout(caught_exception=None, attempts=1) is None
    assert harness_main.no_resend_after_a_read_timeout(
        caught_exception=EndpointConnectionError(endpoint_url='https://b'), attempts=1) is None


def test_no_model_request_outlasts_the_stall_rule_after_its_line():
    """The bounds the simulation above meets at every phase: a request runs less than ``stall_after`` past its line
    (reported a minute after it was sent at the earliest), so no question comes while it runs; and the lines of two
    requests in a row come within ``stall_after`` and the answer window."""
    timings = Timings()
    beat = harness_main.HEARTBEAT_SECONDS
    assert timings.stall_after > LONGEST_REQUEST - beat
    assert timings.stall_after + timings.answer_window > LONGEST_REQUEST + LONGEST_BACKOFF + beat


class _Raw:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def stream(self, **_: Any) -> Any:
        yield self._body


def test_the_bedrock_client_hands_each_request_it_sends_to_the_model_wait(monkeypatch):
    """The real client: botocore sends the call's request again after a 503, and each send is a request of its own
    (reported once more, past a minute); its timeouts are the bounded ones."""
    for name, value in (('AWS_ACCESS_KEY_ID', 'testing'), ('AWS_SECRET_ACCESS_KEY', 'testing')):
        monkeypatch.setenv(name, value)
    monkeypatch.delenv('AWS_SESSION_TOKEN', raising=False)
    now = [0.0]
    wait = ModelWait(after=60, clock=lambda: now[0])
    client = harness_main.bedrock_client('us-east-1', wait)
    assert (client.meta.config.connect_timeout, client.meta.config.read_timeout) == (10, 600)
    # (8.00.00: the agents' client streams, its read timeout a silence's bound)
    streaming = harness_main.bedrock_client('us-east-1', wait, harness_main.STREAM_READ_TIMEOUT)
    assert streaming.meta.config.read_timeout == harness_main.STREAM_READ_TIMEOUT == 300
    answer = {'output': {'message': {'role': 'assistant', 'content': [{'text': 'done'}]}}, 'stopReason': 'end_turn',
              'usage': {'inputTokens': 1, 'outputTokens': 1, 'totalTokens': 2}, 'metrics': {'latencyMs': 1}}
    answers = [AWSResponse('https://bedrock.example.org', 503, HTTPHeaders(), _Raw(b'{"message": "busy"}')),
               AWSResponse('https://bedrock.example.org', 200, HTTPHeaders(), _Raw(json.dumps(answer).encode()))]
    reported: list[bool] = []

    def send(**_: Any) -> AWSResponse:
        now[0] += 61
        request = wait.due()
        if request is not None:
            wait.reported(request)
        reported.append(request is not None)
        return answers.pop(0)

    client.meta.events.register('before-send.bedrock-runtime.Converse', send)
    with wait.calling():
        assert client.converse(modelId='model-a', messages=[{'role': 'user', 'content': [{'text': 'go'}]}])[
            'stopReason'] == 'end_turn'
    assert reported == [True, True]   # (with no before-send of its own, the resend would be the first's: reported)
    now[0] += 61
    assert wait.due() is None   # (no call in flight)


@dataclass
class RefusingOnceBoard(FakeBoard):
    """Its first progress report fails (the board unreachable); the next ones are recorded."""

    refused: int = 0

    def progress(self, run_id: str, task_id: str, agent_id: str, step: str, *, waiting: bool = False) -> None:
        if not self.refused:
            self.refused += 1
            raise OSError('the board is not answering')
        super().progress(run_id, task_id, agent_id, step, waiting=waiting)


def test_a_model_wait_the_board_did_not_take_is_reported_at_the_next_heartbeat():
    now = [0.0]
    wait = ModelWait(after=60, clock=lambda: now[0])
    board = RefusingOnceBoard()
    with wait.calling():
        now[0] = 59
        harness_main.beat(board, IDS, wait)   # (not a minute yet: nothing)
        now[0] = 61
        for _ in range(3):   # refused, reported, then not again
            harness_main.beat(board, IDS, wait)
    harness_main.beat(board, IDS, wait)
    assert (board.refused, [step for *_, step in board.progress_seen]) == (1, [WAITING_ON_THE_MODEL])
    assert len(board.heartbeats) == 5


def test_a_model_wait_line_never_closes_the_wait_the_session_opens_after_its_call():
    """The heartbeat's line has no ``waiting``, and a report without it closes the wait on the lease: a line sent after
    its call returned would close the wait ``wait_for_agents`` opens right after it. The heartbeat has looked (a
    request due) and is sending its line when the call returns; the session's wait comes after the line, never before
    (before 7.63.00 the call ended at once, the wait went first and the late line closed it)."""
    now = [61.0]
    wait = ModelWait(after=60, clock=lambda: now[0])
    sending, waited = threading.Event(), threading.Event()

    @dataclass
    class SlowLineBoard(FakeBoard):
        """The model wait's line is held until the session's wait is on the board, or for a second at most."""

        def progress(self, run_id: str, task_id: str, agent_id: str, step: str, *, waiting: bool = False) -> None:
            if step == WAITING_ON_THE_MODEL:
                sending.set()
                waited.wait(1)
            super().progress(run_id, task_id, agent_id, step, waiting=waiting)
            if waiting:
                waited.set()

    board = SlowLineBoard()
    calling = wait.calling()
    calling.__enter__()
    now[0] += 61
    beating = threading.Thread(target=harness_main.beat, args=(board, IDS, wait), daemon=True)
    beating.start()
    assert sending.wait(5)

    def session() -> None:
        calling.__exit__(None, None, None)   # (the call returns while the line is under way)
        board.progress(IDS['VOC_RUN_ID'], IDS['VOC_TASK_ID'], IDS['VOC_AGENT_ID'], 'waiting for 1 agent',
                       waiting=True)   # (wait_for_agents)

    ending = threading.Thread(target=session, daemon=True)
    ending.start()
    ending.join(5)
    beating.join(5)
    assert list(zip([step for *_, step in board.progress_seen], board.waiting_seen, strict=True)) == [
        (WAITING_ON_THE_MODEL, False), ('waiting for 1 agent', True)]
    now[0] += 61
    assert (wait.due(), harness_main.beat(board, IDS, wait), len(board.progress_seen)) == (None, None, 2)


def test_the_heartbeat_reports_a_long_model_call_once(aws, tmp_path, monkeypatch):
    """The harness's own heartbeat thread, beside a call that outlasts several heartbeats: one line."""
    s3, _ = aws
    monkeypatch.setattr(harness_main, 'HEARTBEAT_SECONDS', 0.01)
    reported = threading.Event()

    class ReportedBoard(BeatingBoard):
        """Says when the model wait was reported (``reported``), then when 5 more heartbeats came (``beat``)."""

        def progress(self, run_id: str, task_id: str, agent_id: str, step: str, *, waiting: bool = False) -> None:
            super().progress(run_id, task_id, agent_id, step, waiting=waiting)
            if step == WAITING_ON_THE_MODEL:
                self.wanted = len(self.heartbeats) + 5
                reported.set()

    board = ReportedBoard(wanted=10**9)

    class SlowBedrock(FakeBedrock):
        def converse(self, **request: Any) -> dict[str, Any]:
            assert reported.wait(5)
            assert board.beat.wait(5)
            return super().converse(**request)

    assert _finished_beside(s3, tmp_path, board, SlowBedrock) == 0
    steps = [step for *_, step in board.progress_seen]
    assert steps.count(WAITING_ON_THE_MODEL) == 1
    assert len(board.heartbeats) >= 6


@dataclass
class OrderedBoard(FakeBoard):
    """Records what came first: a heartbeat or the brief."""

    order: list[str] = field(default_factory=list)

    def heartbeat(self, *, run_id: str, task_id: str, agent_id: str) -> None:
        self.order.append('heartbeat')
        super().heartbeat(run_id=run_id, task_id=task_id, agent_id=agent_id)

    def brief(self, *, run_id: str, task_id: str) -> Any:
        self.order.append('brief')
        return super().brief(run_id=run_id, task_id=task_id)


def test_a_fresh_start_claims_its_brief_before_any_renewal(aws, tmp_path):
    s3, _ = aws
    board = OrderedBoard()
    _run_to_finish(s3, _env(tmp_path), board)
    # Its task is not claimed yet: a renewal first would be refused.
    assert board.order[0] == 'brief'


def test_a_continuation_renews_its_lease_at_once_before_the_restore(aws, tmp_path):
    s3, _ = aws
    key = f'{CHECKPOINTS}000002-abcd.json'
    s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps({'position': {'turn': 1}, 'notes': ''}))
    board = OrderedBoard()
    _run_to_finish(s3, _env(tmp_path, VOC_RESTORE_KEY=key), board)
    assert board.order[0] == 'heartbeat'
    # Restored: no first checkpoint of a fresh start written beside it.
    keys = [item['Key'] for item in s3.list_objects_v2(Bucket=BUCKET, Prefix=CHECKPOINTS)['Contents']]
    assert keys == [key]


def test_a_coordinators_continuation_closes_the_wait_its_last_session_left_open(aws, tmp_path):
    # (7.54.00) Its wait_for_agents was paused without news: the wait stayed open on its lease, and this session
    # closes it first, so the supervisor never holds it on a wait it is no longer in.
    s3, _ = aws
    checkpoints = CHECKPOINTS.replace('/fixer-1/', '/coordinator-1/')
    key = f'{checkpoints}000002-abcd.json'
    s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps({'position': {'turn': 4}, 'notes': 'waiting for task-2'}))
    env = _env(tmp_path, VOC_RESTORE_KEY=key, VOC_ROLE='coordinator', VOC_AGENT_ID='coordinator-1')
    board = OrderedBoard()
    ports = replace(_ports(board), planner=FakePlanner())
    main(['run', '--adapter', 'converse', '--model', 'model-a'], env, s3=s3, ports=ports, runner=FakeRunner(),
         bedrock=lambda: FakeBedrock([[use('finish', summary='the flow has finished')]]))
    assert (board.progress_seen[0][3], board.waiting_seen[0]) == (harness_main.CONTINUING, False)
    # A fresh start opens no wait to close; nor does any other role's continuation.
    fresh = OrderedBoard()
    (tmp_path / 'fresh').mkdir()
    main(['run', '--adapter', 'converse', '--model', 'model-a'],
         _env(tmp_path / 'fresh', VOC_ROLE='coordinator', VOC_AGENT_ID='coordinator-1'), s3=s3,
         ports=replace(_ports(fresh), planner=FakePlanner()), runner=FakeRunner(),
         bedrock=lambda: FakeBedrock([[use('finish', summary='ok')]]))
    assert harness_main.CONTINUING not in [seen[3] for seen in fresh.progress_seen]


def test_until_the_board_lands_the_harness_refuses_rather_than_guess(aws, tmp_path):
    s3, _ = aws
    with pytest.raises(HarnessPortNotWired, match=r'is not wired \(the session was handed no'):
        main(['run', '--adapter', 'converse', '--model', 'model-a'], _env(tmp_path), s3=s3, runner=FakeRunner())


@pytest.mark.parametrize(('method', 'args', 'kwargs'), [
    ('brief', (), {'run_id': 'r', 'task_id': 't'}), ('heartbeat', (), {'run_id': 'r', 'task_id': 't', 'agent_id': 'a'}),
    ('progress', ('r', 't', 'a', 's'), {}), ('take', (), {'run_id': 'r', 'agent_id': 'a'}),
    ('submit', ('r', 'a', 't', 'k', 's'), {})], ids=['brief', 'heartbeat', 'progress', 'take', 'submit'])
def test_every_pending_harness_port_refuses(method, args, kwargs):
    with pytest.raises(HarnessPortNotWired):
        getattr(PendingHarnessPorts(), method)(*args, **kwargs)


def test_the_harness_offers_no_cli_adapter(capsys):
    # (8.00.00) The CLI adapter was removed (no image ever installed a CLI for it): its argv is refused before anything
    # runs, and its flags are gone with it.
    for argv in (['run', '--adapter', 'cli', '--model', 'm'],
                 ['run', '--adapter', 'converse', '--model', 'm', '--cli-binary', '/usr/local/bin/claude']):
        with pytest.raises(SystemExit):
            harness_main._parser().parse_args(argv)
    err = capsys.readouterr().err
    assert ("argument --adapter: invalid choice: 'cli'" in err, 'unrecognized arguments: --cli-binary' in err) == (
        True, True)


def test_the_images_entry_script_imports_the_harness_from_its_own_directory_under_isolated_mode(tmp_path):
    # The image's layout: /opt/voc/harness.py beside /opt/voc/engineering/... and (the engineering scope's reader)
    # /opt/voc/shared/..., run with -I (no path but its own).
    opt = tmp_path / 'opt-voc'
    # (and what else the images ship, which the harness imports: the code knowledge base's modules, KB_MODULES)
    for module in (*SHIPPED, *KB_MODULES):
        target = opt / module.relative_to(RUNTIME.parent.parent)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(module, target)
    shutil.copy(RUNTIME.parent / '__init__.py', opt / 'engineering' / '__init__.py')
    for name in SHIPPED_SHARED_DATA:   # (8.00.00: the capabilities table plugin_identity reads at import)
        shutil.copy(SHARED / name, opt / 'shared' / name)
    shutil.copy(IMAGES / 'common' / 'harness.py', opt / 'harness.py')
    # (7.53.00: the shipped skills are read from the compiled bundle, which the image copies beside them)
    (opt / 'orchestration').mkdir()
    shutil.copy(DATALAKE / 'templates' / 'orchestration' / 'bundle.json', opt / 'orchestration' / 'bundle.json')
    shown = subprocess.run([sys.executable, '-I', str(opt / 'harness.py'), '--help'], capture_output=True, text=True,
                           timeout=60, cwd=tmp_path, check=False)
    assert shown.returncode == 0, shown.stderr
    assert 'usage: harness' in shown.stdout


def test_the_tool_servers_session_reads_no_brief(aws, tmp_path):
    s3, _ = aws
    board = FakeBoard()
    session = build_session(_env(tmp_path), s3=s3, ports=_ports(board), runner=FakeRunner(), checkout=str(tmp_path),
                            restore=False)
    assert (board.briefs_asked, session.context.brief.task_id) == ([], 'task-1')


@dataclass
class Batch:
    """The inbox op answering one batch, then nothing new (the window behind the tail answers it again)."""

    notices: list[tuple[str, str]]

    def post(self, body: dict[str, Any]) -> dict[str, Any]:
        del body
        return {'messages': [{'seq': n, 'event_id': f'E{n}', 'type': kind, 'summary': text}
                             for n, (kind, text) in enumerate(self.notices, 1)], 'next': 0}



class Failing:
    """The board's inbox op failing (a 503 past its retries)."""

    def post(self, body: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError(f'board down ({body["op"]})')

def _inbox_session(s3: Any, tmp_path: Any, board: Batch | Failing | PausedInbox, **extra: str) -> Any:
    ports = Ports(board=FakeBoard(), inbox=InboxHttp(board, '01JD3R4NZXQ7Y2W8K4M6P9T0AB', 'fixer-1'), broker=FakeBroker())
    return build_session(_env(tmp_path, **extra), s3=s3, ports=ports, runner=FakeRunner(), checkout=str(tmp_path))


def test_an_answer_taken_with_a_pause_reaches_the_continuation(aws, tmp_path):
    s3, _ = aws
    board = Batch([('msg.answer', 'Use the second parser.'), ('signal.pause', 'pause')])
    first = _inbox_session(s3, tmp_path, board)
    notes, pause = first.take_messages()
    assert pause
    key = first.checkpoint(turn=2)  # the pause's checkpoint: the answer was never shown to the model
    others, again = _inbox_session(s3, tmp_path, board, VOC_RESTORE_KEY=key).take_messages()
    assert (notes, [(note.kind, note.summary) for note in others], again) == (
        notes, [('msg.answer', 'Use the second parser.')], False)


def test_a_save_in_a_batch_leaves_the_batchs_other_messages_to_be_read_again(aws, tmp_path):
    s3, _ = aws
    board = Batch([('signal.save', 'save'), ('msg.answer', 'Yes, go on.')])
    first = _inbox_session(s3, tmp_path, board)
    first.take_messages()
    [key] = [item['Key'] for item in s3.list_objects_v2(Bucket=BUCKET, Prefix=CHECKPOINTS)['Contents']]
    # The save is done; the answer, not yet shown to the model, is before the cursor's end: read again.
    others, _ = _inbox_session(s3, tmp_path, board, VOC_RESTORE_KEY=key).take_messages()
    assert [(note.kind, note.summary) for note in others] == [('msg.answer', 'Yes, go on.')]


def test_a_continuation_whose_first_read_fails_keeps_the_cursor_it_restored(aws, tmp_path):
    s3, _ = aws
    board = Batch([('msg.answer', 'Use the second parser.'), ('signal.pause', 'pause')])
    first = _inbox_session(s3, tmp_path, board)
    first.take_messages()
    key = first.checkpoint(turn=2)
    second = _inbox_session(s3, tmp_path, Failing(), VOC_RESTORE_KEY=key)
    with pytest.raises(RuntimeError, match='board down'):
        second.take_messages()
    crash = second.checkpoint(turn=0)  # the crash's checkpoint: the answer is still to be read
    others, _ = _inbox_session(s3, tmp_path, board, VOC_RESTORE_KEY=crash).take_messages()
    assert [note.summary for note in others] == ['Use the second parser.']


def test_messages_the_model_saved_after_are_not_handed_out_again(aws, tmp_path):
    s3, _ = aws
    board = Batch([('msg.answer', 'Yes.')])
    first = _inbox_session(s3, tmp_path, board)
    first.take_messages()  # shown to the model
    first.take_messages()  # the loop came back: the batch reached it
    first.remember({'notes': 'The person said yes.', 'plan': []})  # the model saved its notes after
    key = first.checkpoint(turn=3)
    assert _inbox_session(s3, tmp_path, board, VOC_RESTORE_KEY=key).take_messages() == ([], False)


def test_a_message_the_model_had_but_never_saved_after_is_read_again(aws, tmp_path):
    s3, _ = aws
    board = Batch([('msg.answer', 'Use the second parser.')])
    first = _inbox_session(s3, tmp_path, board)
    first.take_messages()
    first.take_messages()  # it reached the model; then a pause before the model saved its notes
    key = first.checkpoint(turn=3)
    others, _ = _inbox_session(s3, tmp_path, board, VOC_RESTORE_KEY=key).take_messages()
    assert [note.summary for note in others] == ['Use the second parser.']


def test_a_continuation_reads_its_brief_in_its_checkpoint_and_claims_nothing(aws, tmp_path):
    s3, _ = aws
    key = f'{CHECKPOINTS}000004-abcd.json'
    s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps({
        'position': {'turn': 2, 'brief': {'title': 'Fix the parser', 'instructions': 'Read src/parse.py.'}},
        'notes': ''}))
    board = FakeBoard()
    session = build_session(_env(tmp_path, VOC_RESTORE_KEY=key), s3=s3, ports=_ports(board), runner=FakeRunner(),
                            checkout=str(tmp_path))
    assert (board.briefs_asked, session.context.brief.title, session.context.brief.instructions) == (
        [], 'Fix the parser', 'Read src/parse.py.')


def test_a_checkpoint_saves_the_brief_for_its_continuation(aws, tmp_path):
    s3, _ = aws
    session = _session(s3, tmp_path)
    # (7.71.02: the run's facts its claim read, and the host writes the broker made, go with it)
    # (7.216.00: and the map's shard, a mapper's package; 8.00.00: and the pull request a review run reviews)
    session.context.brief = replace(session.context.brief, issue=7, pull_request='draft', shard='tests', review=12)
    session.context.host_writes.add('open_draft_pr')
    key = session.checkpoint(turn=1)
    saved = json.loads(s3.get_object(Bucket=BUCKET, Key=key)['Body'].read())
    assert saved['position']['brief'] == {'title': BRIEF.title, 'instructions': BRIEF.instructions, 'patch': '',
                                          'issue': 7, 'pull_request': 'draft', 'review': 12, 'shard': 'tests'}
    continued = build_session(_env(tmp_path, VOC_ROLE='pr-author', VOC_RESTORE_KEY=key), s3=s3, ports=_ports(),
                              runner=FakeRunner(), checkout=str(tmp_path))
    assert (continued.context.brief.issue, continued.context.brief.pull_request, continued.context.brief.shard,
            continued.context.brief.review, continued.context.host_writes) == (7, 'draft', 'tests', 12,
                                                                                {'open_draft_pr'})


def test_a_fresh_start_saves_its_brief_in_a_first_checkpoint_at_once(aws, tmp_path):
    s3, _ = aws
    board = FakeBoard()
    _run_to_finish(s3, _env(tmp_path), board)
    [first, *_] = sorted(item['Key'] for item in s3.list_objects_v2(Bucket=BUCKET, Prefix=CHECKPOINTS)['Contents'])
    saved = json.loads(s3.get_object(Bucket=BUCKET, Key=first)['Body'].read())
    # A continuation after a crash before any save of the agent's restores it: no claim of a task it holds.
    assert (first.removeprefix(CHECKPOINTS)[:6], saved['position']['turn'], set(saved['position']['brief'])) == (
        '000001', 0, {'title', 'instructions', 'patch', 'issue', 'pull_request', 'review', 'shard'})


def test_a_session_ending_without_finish_sends_its_task_to_a_person_never_done(aws, tmp_path):
    calls: list[str] = []

    class Ordered(FakeBoard):
        def progress(self, run_id: str, task_id: str, agent_id: str, step: str, *, waiting: bool = False) -> None:
            super().progress(run_id, task_id, agent_id, step, waiting=waiting)
            calls.append(step)

        def move(self, run_id: str, task_id: str, *, to_state: str, result_keys: tuple[str, ...] = ()) -> None:
            super().move(run_id, task_id, to_state=to_state, result_keys=result_keys)
            calls.append(to_state)

    s3, _ = aws
    board = Ordered()
    # Two answers without a tool: the loop ends the session, the model never said it was done (it may have given up).
    assert main(['run', '--adapter', 'converse', '--model', 'model-a'], _env(tmp_path), s3=s3, ports=_ports(board),
                runner=FakeRunner(), bedrock=lambda: FakeBedrock([[], []])) == 0
    assert board.moves == [('01JD3R4NZXQ7Y2W8K4M6P9T0AB', 'task-1', 'needs_human')]
    # Its last progress report says why, before the move (the board takes none once the task left its holder).
    assert board.progress_seen[-1][1:] == ('task-1', 'fixer-1', harness_main.STOPPED_UNFINISHED)
    assert calls[-2:] == [harness_main.STOPPED_UNFINISHED, 'needs_human']


def test_a_finish_moves_the_task_once(aws, tmp_path):
    s3, _ = aws
    board = FakeBoard()
    _run_to_finish(s3, _env(tmp_path), board)
    assert [move[2] for move in board.moves] == ['done']


def test_a_refused_move_at_the_end_is_a_crash_never_a_success(aws, tmp_path):
    from engineering.runtime.harness.board_client import BoardRefused

    class Refused(FakeBoard):
        def move(self, run_id: str, task_id: str, *, to_state: str, result_keys: tuple[str, ...] = ()) -> None:
            del result_keys
            raise BoardRefused(409, f'the lease of {run_id}/{task_id} is not yours or has run out: no {to_state}')

    s3, _ = aws
    with pytest.raises(BoardRefused):
        main(['run', '--adapter', 'converse', '--model', 'model-a'], _env(tmp_path), s3=s3, ports=_ports(Refused()),
             runner=FakeRunner(), bedrock=lambda: FakeBedrock([[], []]))


def test_a_run_coordinator_that_stops_without_finish_is_a_crash_never_its_task_sent_to_a_person(aws, tmp_path):
    s3, _ = aws
    board = FakeBoard()
    session = build_session(_env(tmp_path, VOC_ROLE='coordinator', VOC_AGENT_ID='coordinator-1',
                                 VOC_TASK_ID='coordinate'), s3=s3, ports=_ports(board), runner=FakeRunner(),
                            checkout=str(tmp_path))
    # Its task is the run's plan: the supervisor continues it, then sends the run to a person, whose Resume
    # replaces it (the task still held, so it can be re-posted).
    with pytest.raises(harness_main.CoordinatorStopped):
        harness_main._finished(session)
    # Its last progress report says it is continued, never that a person decides.
    assert (board.moves, board.progress_seen[-1][3]) == ([], harness_main.COORDINATOR_STOPPED)
    assert 'person' not in harness_main.COORDINATOR_STOPPED


def test_a_session_its_kiro_tool_server_finished_moves_nothing_more(aws, tmp_path):
    s3, _ = aws
    board = FakeBoard()
    session = build_session(_env(tmp_path), s3=s3, ports=_ports(board), runner=FakeRunner(), checkout=str(tmp_path))
    session.finished_elsewhere = True  # kiro-cli's tool server's finish moved the task to done
    harness_main._finished(session)
    assert board.moves == []
