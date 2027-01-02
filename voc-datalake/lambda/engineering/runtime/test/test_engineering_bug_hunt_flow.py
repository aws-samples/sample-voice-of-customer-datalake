"""A run of the Bug hunt and fix template, end to end on the local fake runtime: the coordinator follows the flow, the
board launches each step's agent through the runtime's launch (its argv from the role's skill), and each agent runs
the harness's own entry with that argv, on a scripted Converse model, against the board API in process. The writers
reach the host through the harness's own broker client, signed as their own sessions, to the broker's own handler
behind a SigV4-checking function URL (``broker_stub``), with the broker's own readers of the run's record, the GO
ledger, the submitted patch and the dial (the starter's way of working AI-driven) over the run's real rows and
objects, and a host on the fixture repository that rebuilds each push with git. The run goes as far as the models
let it: to the draft pull request, or to a person when an agent stops without finishing."""
from __future__ import annotations

import functools
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import boto3
import pytest

from engineering.board.api import BoardApi
from engineering.board.inbox import Inbox
from engineering.board.store import COORDINATE_TASK, BoardStore
from engineering.bus.publish import EventBridgePublisher
from engineering.connectors.broker import Broker
from engineering.connectors.dial import WaysOfWorking
from engineering.connectors.hosts import (
    BundleContents,
    CiProtection,
    CommentTarget,
    Conflict,
    Connector,
    FileChange,
    PullRequestRef,
    PullRequestState,
    ReadKind,
    ReadPage,
    RunRecord,
)
from engineering.connectors.identity import Caller
from engineering.connectors.patches import WorkspacePatches
from engineering.connectors.reactions import PullRequestReactions
from engineering.connectors.records import RunRecords, WriteClaims
from engineering.flow.ledger import read_gate_record
from engineering.flow.test.fixtures import TEMPLATES
from engineering.runtime import handler
from engineering.runtime.harness import main as harness_main
from engineering.runtime.harness.board_client import BoardHttp, BoardKnowledge, BoardPlanner, InboxHttp
from engineering.runtime.harness.broker_client import BrokerHttp, SignedBroker
from engineering.runtime.harness.converse_loop import ConverseAdapter
from engineering.runtime.harness.interface import AgentSession
from engineering.runtime.harness.library_tools import own, with_library
from engineering.runtime.harness.plan_tools import approved_plan
from engineering.runtime.harness.ports import BrokerRefused
from engineering.runtime.harness.runner_client import RunnerClient
from engineering.runtime.harness.skills import SKILLS, Skill, harness_argv
from engineering.runtime.outputs import run_branch
from engineering.runtime.test.broker_stub import AgentSessions, FunctionUrl
from engineering.runtime.test.conftest import BOARD_URL, BROKER_URL, COMMIT, TABLE, WORKSPACE_BUCKET
from engineering.runtime.test.harness_fakes import FakeBedrock, FakeRunner, use
from engineering.runtime.test.test_engineering_board_bus import Events
from engineering.runtime.test.test_engineering_harness_main import _vm_directory, fixture_repository, run_git
from engineering.runtime.test.test_engineering_inbox_end_to_end import ApiTransport
from engineering.runtime.test.test_engineering_role_skills import PACK_HEAD, TEST_STEP
from engineering.skills.store import SkillStore
from engineering.skills.templates import BundleTemplates
from engineering.workspace.store import WorkspaceStore
from shared.ai_mode import MODE_AI_DRIVEN, ai_mode_key
from shared.workflow_schema import encode_definition

COORDINATOR = SKILLS['coordinator']

RUN = '01JD3R4NZXQ7Y2W8K4M6P9T0CD'
#: The harness's own session builder (a test points its checkout at a temporary directory).
BUILD_SESSION = harness_main.build_session
BRANCH = run_branch(RUN)
SLUGS = 'def slugify(text, max_length):\n    words, slug = text.lower().split(), ""\n'
FIXED = SLUGS.replace('""', '""  # <= max_length')
#: The agents whose session runs on real git (a checkout of the fixture repository): the fixer, whose submitted patch
#: is the change, the commit reviewer, which reviews it on its checkout (7.54.00), the gate's two, which judge it, and
#: (7.71.02) the committer, whose push names the tree its harness hashes from it.
ON_GIT = ('fixer', 'commit-reviewer', 'gate-runner', 'final-go', 'committer')
#: The person who started the run (a person's subject), whose way of working the broker's dial reads: AI-driven.
STARTER = 'person-sub-1'
#: The aggregates table's stand-in, where the people's ways of working are.
AGGREGATES = 'voc-aggregates-test'
#: The stored connection's repository: the run's ``repo`` at its start, and the one the host's credential is for.
REPOSITORY = 'example/app'
PULL_REQUEST = PullRequestRef(number=7, url='https://code.example.com/example/app/pull/7')


@dataclass
class GitHost:
    """The repository host on the fixture repository (``cache``, at ``commit``, which the run's ``COMMIT`` stands
    for): a base file read at the run's commit; a push rebuilt with git from the bundle's changes on that commit, and
    the branch moved only when the rebuilt tree is the checked one, as the host's client does (connectors/github.py);
    a draft opened only on a branch whose tree is the checked one."""

    cache: Path
    commit: str
    work: Path
    branches: dict[str, str] = field(default_factory=dict)
    writes: list[tuple[str, str, str]] = field(default_factory=list)

    def __post_init__(self) -> None:
        # The run's commit as the host has it: a clone of the cache at that commit, read file by file.
        run_git('clone', '--quiet', str(self.cache), str(self.work / 'base'))
        assert run_git('-C', str(self.work / 'base'), 'rev-parse', 'HEAD') == self.commit

    def read(self, connection_id: str, kind: ReadKind, target: str, cursor: str | None, branch: str = '') -> ReadPage:
        del connection_id, cursor, branch
        return ReadPage(content=f'{kind}:{target}', next_cursor=None)

    def ci_protection(self, connection_id: str, default_branch: str, branch: str) -> CiProtection:
        """The branch rules the setup guide asks for: the default branch protected with a required check, the agent's
        branch not protected."""
        assert (connection_id, default_branch, branch == run_branch(RUN)) == ('conn-1', 'main', True)
        return CiProtection(default_branch_protected=True, required_checks=('ci / test',), agent_branch_protected=False)

    def file_at(self, connection_id: str, commit: str, path: str) -> bytes | None:
        base = self.work / 'base' / path   # (a path the broker's patch reader took: no '..', no .git)
        return base.read_bytes() if (connection_id, commit) == ('conn-1', COMMIT) and base.is_file() else None

    def default_branch(self, connection_id: str, stored: str = '') -> str:
        assert connection_id == 'conn-1'
        return stored or 'main'

    def repository(self, connection_id: str) -> str:
        assert connection_id == 'conn-1'
        return REPOSITORY

    def post_comment(self, connection_id: str, on: CommentTarget, number: int, body: str) -> str:
        raise AssertionError(f'no comment in this flow ({connection_id}, {on} {number}, {len(body)} characters)')

    def issue_comment(self, connection_id: str, number: int, marker: str) -> str | None:
        raise AssertionError(f'no comment in this flow ({connection_id}, issue {number}, {marker})')

    def branch_tree_hash(self, connection_id: str, branch: str) -> str | None:
        assert connection_id == 'conn-1'
        return self.branches.get(branch)

    def push_bundle(self, connection_id: str, branch: str, contents: BundleContents, tree_hash: str,
                    default_branch: str) -> None:
        assert (connection_id, default_branch, contents.base) == ('conn-1', 'main', COMMIT)
        clone = self.work / f'push-{len(self.writes)}'
        run_git('clone', '--quiet', str(self.cache), str(clone))
        for commit in contents.commits:
            for change in commit.changes:
                target = clone / change.path
                if change.content is None:
                    target.unlink()
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(change.content)
        run_git('-C', str(clone), 'add', '--all')
        rebuilt = run_git('-C', str(clone), 'write-tree')
        if rebuilt != tree_hash:
            raise Conflict('The tree rebuilt from the patch is not the checked one; nothing was pushed.')
        self.branches[branch] = rebuilt
        self.writes.append(('push_bundle', branch, rebuilt))

    def open_or_update_draft_pr(self, connection_id: str, branch: str, base: str, title: str, body: str,
                                tree_hash: str, *, draft: bool = True) -> PullRequestRef:
        # (a flow without ``pr: draft``: ready for review, 7.50.00)
        assert (connection_id, base, bool(title and body), draft) == ('conn-1', 'main', True, False)
        if self.branches.get(branch) != tree_hash:
            raise Conflict("The branch's head is not the checked tree.")
        self.writes.append(('open_or_update_draft_pr', branch, tree_hash))
        return PULL_REQUEST

    def reactions(self, connection_id: str, number: int, url: str, branch: str) -> PullRequestReactions:
        raise AssertionError(f'no reactions read in this flow ({connection_id}, {number} at {url} on {branch})')

    def head_commit(self, connection_id: str, branch: str) -> str | None:
        raise AssertionError(f'no branch head read in this flow ({connection_id}, {branch})')

    def issue_state(self, connection_id: str, number: int) -> str | None:
        raise AssertionError(f'no issue read in this flow ({connection_id}, #{number})')

    def pull_request_state(self, connection_id: str, number: int) -> PullRequestState | None:
        raise AssertionError(f'no pull request read in this flow ({connection_id}, #{number})')

    def label_issue(self, connection_id: str, number: int, labels: tuple[str, ...]) -> tuple[str, ...]:
        raise AssertionError(f'no issue labelled in this flow ({connection_id}, #{number}, {len(labels)} labels)')

    def tree_with(self, connection_id: str, base: str, changes: tuple[FileChange, ...]) -> str:
        raise AssertionError(f'no docs tree in this flow ({connection_id}, {base}, {len(changes)} changes)')


@dataclass
class Attested:
    """The broker's run directory (records.py ``RunRecords``) with the CI attestation given: the test stands in for an
    administrator's attestation of the repository's CI settings (its record, in voc-agents, is the Agents API's:
    lambda/api/test/test_agents_engineering_connections.py runs the broker on it end to end), and for nothing else."""

    records: RunRecords

    def run(self, run_id: str) -> RunRecord | None:
        return self.records.run(run_id)

    def attested(self, run: RunRecord) -> RunRecord:
        return replace(run, ci_attested=True, ci_attestation=1)


@dataclass
class GitRunner:
    """A session's runner: the harness's own git on its real checkout (``unit_runner.Runner``), repository code
    answered by the fake (exit 0: the scripted checks pass)."""

    git: RunnerClient
    code: FakeRunner = field(default_factory=FakeRunner)

    def run(self, argv: Sequence[str], *, timeout_seconds: int, repository_code: bool = True, network: bool = False,
            in_checkout: bool = True, on_wait: Callable[[], None] | None = None) -> dict[str, Any]:
        runner: Any = self.code if repository_code else self.git
        return runner.run(argv, timeout_seconds=timeout_seconds, repository_code=repository_code, network=network,
                          in_checkout=in_checkout, on_wait=on_wait)
#: The gate runner's pack in this test: one Python root's unit tests (``run_gate``'s plan).
MINI_PACK = PACK_HEAD + TEST_STEP
FINDING = {'file': 'slugs.py', 'line': 2, 'severity': 'blocking', 'rule': 'off-by-one',
           'title': 'A slug exactly max_length long loses its last word', 'evidence': 'the length check uses <'}


#: One scripted turn: the tool calls it answers with, or (7.71.02) a function of the session's opening, its first
#: message, that answers them: what a model knows is what it was told.
Turn = list[dict[str, Any]] | Callable[[str], list[dict[str, Any]]]


class ScriptedModel(FakeBedrock):
    """One agent's Converse model, scripted: its turns in order (each the tool calls it answers with, or a function of
    the opening that answers them), then text only. Each call must be for the skill's own model, with the skill as
    its system prompt and exactly its tools."""

    def __init__(self, skill: Skill, turns: Sequence[Turn]) -> None:
        super().__init__([])
        self.skill = skill
        self.turns = list(turns)

    def converse(self, **request: Any) -> dict[str, Any]:
        if self.turns:
            turn = self.turns.pop(0)
            self._answers.append(turn(str(request['messages'][0]['content'][0]['text'])) if callable(turn) else turn)
        assert request['modelId'] == self.skill.model
        # The platform's rules (the harness's own, or the bundle's as the board served them; the session's fence in
        # them), then the skill's own instructions and examples, then (7.56.00) its role's library skills' list;
        # (8.00.00) then the prompt cache's point, on a model that takes one (harness/caching.py).
        [system] = [block for block in request['system'] if 'cachePoint' not in block]
        assert system['text'].lstrip('# ').startswith('Platform rules')
        assert system['text'].endswith(with_library(f'\n\n{self.skill.system_prompt()}', self.skill.tool_policy,
                                                    own(self.skill.name)))
        assert tuple(tool['toolSpec']['name'] for tool in request['toolConfig']['tools']) == self.skill.tool_policy
        return super().converse(**request)

    def refused(self) -> list[str]:
        """The tool results the session handed back as errors, in turn."""
        last = self.requests[-1]['messages'] if self.requests else []
        return [block['toolResult']['content'][0]['text'] for message in last for block in message['content']
                if 'toolResult' in block and block['toolResult']['status'] == 'error']


@dataclass
class RuntimeLauncher:
    """The board's launch, handed to voc-engineering-runtime's own ``launch`` in process (as LambdaLauncher invokes
    it): the runtime takes the agent's argv from its role's skill."""

    launched: list[str] = field(default_factory=list)

    def launch(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        self.launched.append(str(request['agent_id']))
        return handler.lambda_handler({**request, 'action': 'launch'}, None)


@dataclass
class BugHunt:
    api: BoardApi
    launcher: RuntimeLauncher
    s3: Any
    tmp: Path
    #: The fixture repository's cache (what a real checkout clones) and its commit.
    cache: Path
    commit: str
    #: The repository host and the broker's function URL in front of the broker's own handler.
    host: GitHost
    url: FunctionUrl
    #: The gate runner's packs (``VOC_GATES_DIR``).
    gates: Path = Path('/nonexistent')
    models: dict[str, ScriptedModel] = field(default_factory=dict)

    def transport(self, agent_id: str) -> ApiTransport:
        role, index = agent_id.rsplit('-', 1)
        return ApiTransport(self.api, Caller(role, RUN, int(index)))

    def broker(self, agent_id: str) -> BrokerHttp:
        """The harness's own broker client, signed with the agent's own role session (the launcher's)."""
        return BrokerHttp(SignedBroker(BROKER_URL, 'us-east-1', self.url.sessions.credentials(agent_id),
                                       opener=self.url), RUN, agent_id, COMMIT)

    def ports(self, agent_id: str, task_id: str, attempt: int) -> harness_main.Ports:
        """``main.default_ports`` on the board API in process and the broker's function URL: the agent's own caller,
        never another's."""
        transport = self.transport(agent_id)
        return harness_main.Ports(board=BoardHttp(transport, RUN, task_id, epoch=attempt),
                                  inbox=InboxHttp(transport, RUN, agent_id), broker=self.broker(agent_id),
                                  planner=BoardPlanner(transport, RUN), knowledge=BoardKnowledge(transport, RUN, task_id))

    def broker_calls(self) -> list[tuple[str, str, int]]:
        """Each call the broker's function URL took: the caller's session name, the operation, the status."""
        return [(str(caller).rsplit('/', 1)[-1], operation, status) for caller, operation, status, _ in self.url.calls]

    def environment(self, agent_id: str) -> tuple[tuple[str, ...], dict[str, str]]:
        """The agent's argv and environment, as its session row has them (what the runtime starts it with)."""
        session = handler._supervisor().sessions.get(RUN, agent_id)
        assert session is not None
        home = self.tmp / agent_id / 'home'
        home.mkdir(parents=True)
        (self.tmp / agent_id / 'repo').mkdir()
        (self.tmp / agent_id / 'repo' / 'slugs.py').write_text(SLUGS)
        env = {**session.spec(None, WORKSPACE_BUCKET, BOARD_URL, BROKER_URL).environment(), 'AWS_REGION': 'us-east-1',
               'HOME': str(home)}
        assert (env['VOC_BROKER_URL'], BROKER_URL.removeprefix('https://').rstrip('/') in session.egress) == (
            BROKER_URL, True)
        return session.harness, env

    def run_agent(self, agent_id: str, turns: Sequence[Turn], monkeypatch: pytest.MonkeyPatch) -> int:
        """The agent's whole session through the harness's entry, with the argv its session row records."""
        argv, env = self.environment(agent_id)
        # (the gate runner's packs: the test's own, one Python root's unit tests)
        env = {**env, 'VOC_GATES_DIR': str(self.gates)} if env['VOC_ROLE'] == 'gate-runner' else env
        skill = SKILLS[env['VOC_ROLE']]
        assert argv == harness_argv(skill)
        model = self.models[agent_id] = ScriptedModel(skill, turns)
        # (its own checkout: the image's /work/repo; the fixer's and the gate's a real one of the fixture repository)
        checkout, runner = str(self.tmp / agent_id / 'repo'), FakeRunner()
        if env['VOC_ROLE'] in ON_GIT:
            vm = self.tmp / agent_id / 'vm'
            checkout, runner = str(vm / 'work' / 'repo'), GitRunner(_vm_directory(vm, self.cache, self.commit))
        monkeypatch.setattr(harness_main, 'build_session', functools.partial(BUILD_SESSION, checkout=checkout))
        # argv[3:]: past the image's entry script (/opt/voc/python/bin/python3 -I /opt/voc/harness.py), as the image runs it.
        code = harness_main.main(list(argv[3:]), env, s3=self.s3,
                                 ports=self.ports(agent_id, env['VOC_TASK_ID'], int(env['VOC_ATTEMPT'])),
                                 bedrock=lambda: model, runner=runner)
        assert model.refused() == []
        return code

    def coordinator(self, agent_id: str = 'coordinator-1', attempt: int = 1) -> AgentSession:
        """The run coordinator's session (its start's, or (7.71.04) one a person's Resume launched at a later attempt of
        the coordinate task), as its session row has it."""
        argv, env = self.environment(agent_id)
        assert argv == harness_argv(COORDINATOR)
        return BUILD_SESSION(env, s3=self.s3, ports=self.ports(agent_id, COORDINATE_TASK, attempt),
                             runner=FakeRunner(), checkout=str(self.tmp / agent_id / 'repo'))

    def plan(self, coordinator: str = 'coordinator-1') -> dict[str, Any]:
        """The flow as the run's current coordinator reads it (a replaced one is refused every op)."""
        flow = self.transport(coordinator).post({'op': 'flow'})['flow']
        assert isinstance(flow, dict)
        return flow

    def results(self, agent_id: str, start: str) -> list[str]:
        """The tool results ``agent_id``'s session was handed that start with ``start``."""
        texts = [block['toolResult']['content'][0]['text'] for message in self.models[agent_id].requests[-1]['messages']
                 for block in message['content'] if 'toolResult' in block]
        return [text for text in texts if text.startswith(start)]

    def read(self, agent_id: str, path: str) -> list[str]:
        """What ``agent_id``'s session was handed for each ``read_file`` of ``path``: its checkout's file, fenced (the
        block's body)."""
        return [text.split('\n', 1)[1].rsplit('\n', 1)[0]
                for text in self.results(agent_id, f'<<<DATA file:{path} ')]


def coordinate(session: AgentSession, turns: list[list[dict[str, Any]]]) -> str:
    """One stretch of the coordinator's session: its scripted turns, on the model of the skill it runs (the one its
    launch resolved), none of them refused."""
    skill = session.tools.skill or COORDINATOR
    model = ScriptedModel(skill, turns)
    ending = ConverseAdapter(model, skill.model).run(session)
    assert model.refused() == []
    return ending


def statuses(flow: dict[str, Any]) -> dict[str, str]:
    return {step['step']: step['status'] for step in flow['steps']}


@pytest.fixture
def bug_hunt(wired: Any, aws: tuple[Any, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> BugHunt:
    assert wired is not None
    s3, _ = aws
    # The runtime's templates (and the board's, below) are the shipped skills from the run's start, the coordinator's
    # launch included: the runs' skills come from the store first, then the templates, which this test pins to the
    # harness's own.
    shipped = BundleTemplates.shipped()
    monkeypatch.setattr(handler, 'bundled', lambda: shipped)
    handler.lambda_handler({'action': 'start_run', 'run_id': RUN, 'max_tasks': 20, 'goal': 'hunt the slug bugs',
                            'connection': 'conn-1', 'repo': REPOSITORY, 'commit': COMMIT, 'language': 'python',
                            'flow': 'wf_bugs',
                            'flow_definition': encode_definition(TEMPLATES['bug-hunt-and-fix']), 'flow_revision': 1,
                            'actor': STARTER}, None)
    client = boto3.client('dynamodb', region_name='us-east-1')
    counter = iter(range(1, 100))
    workspace = WorkspaceStore(s3, WORKSPACE_BUCKET, denied_is_missing=True)
    launcher = RuntimeLauncher()
    # The board's own wiring (board/api.py _from_environment), on the same templates.
    api = BoardApi(BoardStore(client, TABLE, new_id=lambda: f'task-{next(counter)}'),
                   EventBridgePublisher(Events(), 'voc-engineering', 'voc.engineering/board'), Inbox(client, TABLE),
                   launcher=launcher, gate_records=lambda key: read_gate_record(workspace, key), templates=shipped,
                   skills=SkillStore(client, TABLE), outputs=workspace.read_bytes)
    cache, commit = fixture_repository(tmp_path, {'slugs.py': SLUGS, 'pyproject.toml': '[project]\nname = "slugs"\n'})
    gates = tmp_path / 'gates' / 'mini'
    gates.mkdir(parents=True)
    (gates / 'manifest.toml').write_text(MINI_PACK)
    # The broker's own wiring (connectors/handler.py broker_for) over the run's rows and objects, the starter's way
    # of working AI-driven in the aggregates table, and the host on the fixture repository.
    people = boto3.resource('dynamodb', region_name='us-east-1').create_table(
        TableName=AGGREGATES, BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
        AttributeDefinitions=[{'AttributeName': name, 'AttributeType': 'S'} for name in ('pk', 'sk')])
    people.put_item(Item={**ai_mode_key(STARTER), 'mode': MODE_AI_DRIVEN})
    host = GitHost(cache, commit, tmp_path / 'host')
    records = RunRecords(client, TABLE, workspace)
    broker = Broker(Connector(host=host, bundles=WorkspacePatches(workspace, host.file_at), runs=Attested(records),
                              ledger=records, dial=WaysOfWorking(people), writes=WriteClaims(client, TABLE)))
    return BugHunt(api, launcher, s3, tmp_path, cache, commit, host, FunctionUrl(BROKER_URL, broker, AgentSessions(RUN)),
                   gates=gates.parent)


def _fixed_tree(flow: BugHunt) -> str:
    """The tree of the run's commit with the fix, as the test's own git hashes it in a clone of its own."""
    clone = flow.tmp / 'expected'
    run_git('clone', '--quiet', str(flow.cache), str(clone))
    (clone / 'slugs.py').write_text(FIXED)
    run_git('-C', str(clone), 'add', 'slugs.py')
    return run_git('-C', str(clone), 'write-tree')


#: What a writer's opening names (7.71.02, ``role_tools.writer_parts``), as a model reads it: the submitted patch's
#: key, the tree and the run's branch for the committer; the branch and how its pull request opens for the PR author.
PATCH_NAMED = re.compile(r'(ws/default/runs/\S+/_patches/\S+\.diff)')
TREE_NAMED = re.compile(r'\btree ([0-9a-f]{40})\b')
BRANCH_NAMED = re.compile(r'\b(voc-agent/[^\s,]+)')
OPENS_NAMED = re.compile(r'\b(ready for review|as a draft)\b')


def told(opening: str, **named: re.Pattern[str]) -> dict[str, str]:
    """What the opening names of each pattern, as a model takes it from its first message; a value it does not name
    fails the session (the first live run's committer was named none of them)."""
    found = {name: pattern.search(opening) for name, pattern in named.items()}
    missing = [name for name, match in found.items() if match is None]
    assert not missing, f'the opening names no {", ".join(missing)}:\n{opening}'
    return {name: match.group(1) for name, match in found.items() if match is not None}


def _committing(pushed: dict[str, str]) -> Turn:
    """The committer's first turn: what its opening names of its push (kept in ``pushed``), then the push with its
    message alone."""
    def turn(opening: str) -> list[dict[str, Any]]:
        pushed.update(told(opening, patch=PATCH_NAMED, tree=TREE_NAMED, branch=BRANCH_NAMED))
        return [use('push_commit', message='Keep a slug exactly max_length long')]
    return turn


def _authoring(opened: dict[str, str]) -> Turn:
    """The PR author's first turn: what its opening names of its pull request (kept in ``opened``), then the gate
    record its description quotes."""
    def turn(opening: str) -> list[dict[str, Any]]:
        opened.update(told(opening, branch=BRANCH_NAMED, opens=OPENS_NAMED))
        return [use('read_gate_record')]
    return turn


def pushed_by(flow: BugHunt, committer: str, patch: str, tree: str, monkeypatch: pytest.MonkeyPatch,
              coordinator: str = 'coordinator-1') -> dict[str, str]:
    """The committer's session: it pushes the fixer's submitted patch, for the tree the gate judged, to the run's
    branch, knowing them only from its opening (7.71.02: the harness fills them in; the first live run's committer was
    told none, and wrote nothing), its model giving the message alone. What its opening named; the PR author's step is
    ready after it."""
    pushed: dict[str, str] = {}
    flow.run_agent(committer, [_committing(pushed), _done('pushed')], monkeypatch)
    assert (pushed, statuses(flow.plan(coordinator))['pr_author']) == ({'patch': patch, 'tree': tree,
                                                                        'branch': run_branch(RUN)}, 'ready')
    return pushed


def opened_by(flow: BugHunt, coordinator: AgentSession, task: str, author: str, tree: str,
              monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """The coordinator posts the PR author's task and launches it, and the PR author opens the pull request from the
    run's branch, knowing it and how it opens only from its opening, its model giving the title and the body alone.
    What its opening named."""
    coordinate(coordinator, _post_and_launch('pr-author', 'pr_author', task, 'Open the draft pull request'))
    opened: dict[str, str] = {}
    flow.run_agent(author, [
        _authoring(opened), [use('open_draft_pr', title='Keep a slug exactly max_length long',
                                 body='Fixes the slug cut (slugs.py:2), tested; the gate said GO.')],
        _done('#7 opened')], monkeypatch)
    # (7.71.02: the run's META says ready, whatever the task's own words say, "draft" included)
    assert opened == {'branch': run_branch(RUN), 'opens': 'ready for review'}
    assert [json.loads(text.split('\n', 1)[1].rsplit('\n', 1)[0])[0]['tree_hash']
            for text in flow.results(author, '<<<DATA gate-records ')] == [tree]
    return opened


def _commit_and_open(flow: BugHunt, coordinator: AgentSession, patch: str, tree: str,
                     monkeypatch: pytest.MonkeyPatch) -> tuple[dict[str, str], dict[str, str]]:
    """After the GO: the committer pushes the fixer's submitted patch, for the tree the gate judged, to the run's
    branch, and the PR author opens the pull request from it. What each opening named."""
    coordinate(coordinator, _post_and_launch('committer', 'commit', 'task-7', 'Commit the slug fix', patch=patch))
    pushed = pushed_by(flow, 'committer-8', patch, tree, monkeypatch)
    return pushed, opened_by(flow, coordinator, 'task-8', 'pr-author-9', tree, monkeypatch)


def ends_done_at_the_next_tick(flow: BugHunt, coordinators: tuple[str, ...] = ('coordinator-1',)) -> None:
    """The coordinator finished on a finished flow: once its session and every other has ended (the supervisor ends
    each as its harness exits; the test runs each harness in process, never through its session), the next tick ends
    the run done and settling no longer lists it (7.71.02: no code ended a run done before, so the first live run
    stayed active, the rule ticking every minute, its engineering agent's lock held)."""
    sessions = handler._supervisor().sessions
    for agent_id in [*coordinators, *flow.launcher.launched]:
        session = sessions.get(RUN, agent_id)
        assert session is not None
        sessions.save(replace(session, status='done', exec_id=None))
    handler.lambda_handler({'action': 'tick'}, None)
    runs = handler._runs()
    meta = runs.get(RUN)
    assert (meta.status if meta else None, RUN in runs.listed()) == ('done', False)


def _post_and_launch(role: str, step: str, task: str, title: str, **extra: Any) -> list[list[dict[str, Any]]]:
    """The coordinator's two turns for one task of a live step: post it (``extra``: a gate's patch, a task's paths),
    then launch its agent."""
    return [[use('post_task', role=role, step=step, title=title, instructions=f'{title}: see the board.', **extra)],
            [use('launch_agent', task_id=task, role=role, language='python')]]


def _done(summary: str) -> list[dict[str, Any]]:
    return [use('finish', summary=summary)]


def _reviewed(flow: BugHunt, patch: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """The commit reviewer's session (7.54.00): it reads the submitted patch its task names with read_patch, finds it
    applied to its checkout (the fixed file), writes a nit and approves."""
    flow.run_agent('commit-reviewer-5', [
        [use('read_patch')], [use('read_file', path='slugs.py')],
        [use('write_findings', package='.', shard='review', findings=[{**FINDING, 'severity': 'nit'}])],
        [use('write_review', verdict='approve', reasons=['the <= fix and its test'])],
        _done('no blocking finding')], monkeypatch)
    assert flow.read('commit-reviewer-5', 'slugs.py') == [FIXED]
    [diff] = flow.results('commit-reviewer-5', 'The submitted patch ')
    assert diff.startswith(f'The submitted patch {patch.rsplit("/", 1)[1]}: page 1 of 1.')
    assert 'slugs.py (+' in diff


#: (7.608.00) The hunter's plan of its one fix: the bug as its requirement, the fix task it posted as its task.
PLANNED: dict[str, dict[str, Any]] = {
    'requirement': {'id': 'R1', 'text': 'A slug exactly max_length long keeps its last word.'},
    'task': {'id': 'T1', 'role': 'fixer', 'title': 'Fix the slug cut', 'objective': 'slugs.py:2 keeps the last word.',
             'files': ['slugs.py'], 'acceptance_test': 'python3 -m unittest', 'out_of_bounds': 'the rest of slugify',
             'covers': ['R1']}}


def through_the_gate(flow: BugHunt, monkeypatch: pytest.MonkeyPatch) -> tuple[AgentSession, str, str]:
    """The run from its start to its gate's GO, every agent on its role's skill: the hunter finds the bug and
    (7.608.00) writes its fix as the run's plan, the plan reviewer approves the plan, the coordinator posts its fix, the
    fixer
    submits its patch, the commit reviewer approves it, and the gate's runner and final go say GO on the tree the patch
    makes; the commit step is ready. The coordinator's session, the submitted patch and that tree."""
    coordinator = flow.coordinator()
    coordinate(coordinator, [[use('read_flow')], *_post_and_launch('hunter', 'hunt', 'task-1', 'Hunt in slugs.py')])
    assert flow.run_agent('hunter-2', [
        [use('list_files', path='')], [use('run', argv=['python3', '-m', 'unittest'])],
        [use('write_findings', package='.', shard='slugs', findings=[FINDING])],
        # (7.608.00: its fix is the run's plan, which the check reviews before the board takes it)
        [use('write_plan', requirements=[PLANNED['requirement']], tasks=[PLANNED['task']])],
        _done('one bug, its fix written as the plan')], monkeypatch) == 0
    assert (statuses(flow.plan())['hunt'], statuses(flow.plan())['check'], statuses(flow.plan())['board']) == (
        'done', 'ready', 'waiting')
    # The hunter's fix is no task on the board: the coordinator posts it once the plan reviewer approved the plan.
    with pytest.raises(Exception, match='step board is waiting'):
        flow.transport('coordinator-1').post({'op': 'post', 'role': 'fixer', 'flow_step': 'board', 'title': 'Fix',
                                              'spec': {'instructions': 'Fix it.'}})
    coordinate(coordinator, _post_and_launch('plan-reviewer', 'check', 'task-2', 'Review the hunt\'s plan'))
    flow.run_agent('plan-reviewer-3', [
        [use('read_plan')],
        [use('write_review', verdict='approve', reasons=['the one bug has its task, with its test'])],
        _done('approved: every requirement has a tested task')], monkeypatch)
    assert (statuses(flow.plan())['check'], statuses(flow.plan())['board']) == ('done', 'ready')

    coordinate(coordinator, [[use('read_plan')], *_post_and_launch(
        'fixer', 'board', 'task-3', PLANNED['task']['title'], paths=['slugs.py'])])
    # (what its read_plan served: the hunter's plan, the one the review approved)
    planned = approved_plan(coordinator.context)
    assert planned is not None
    assert (planned[1]['tasks'][0]['objective'], planned[0]) == (PLANNED['task']['objective'], json.loads(
        flow.s3.get_object(Bucket=WORKSPACE_BUCKET, Key=flow.api.store.task('default', RUN, 'task-2').result_keys[0])[
            'Body'].read())['plan'])
    flow.run_agent('fixer-4', [
        [use('read_file', path='slugs.py')],
        [use('write_file', path='slugs.py', text=FIXED)],
        [use('run', argv=['python3', '-m', 'unittest'])], [use('submit_work', summary='the <= fix and its test')],
        _done('fixed with a test')], monkeypatch)
    # The board lists the submitted patch among the fixer's task's outputs, where the coordinator reads it for the
    # gate's tasks. The submission went through the harness's broker client, which makes no call for it: the broker
    # reads the patch at the committer's push.
    listed = {task['task_id']: task for task in flow.transport('coordinator-1').post({'op': 'tasks'})['tasks']}
    [patch] = listed['task-3']['result_keys']
    assert patch.startswith(f'ws/default/runs/{RUN}/fixer-4/commits/{COMMIT}/_patches/attempt-1/task-3-')
    assert [json.loads(text)['broker'][:10] for text in flow.results('fixer-4', '{"patch"')] == ['submitted:']
    assert flow.broker_calls() == []
    # The commit reviewer's task names the same patch (7.54.00): its harness answers it with read_patch and applies it
    # to the reviewer's checkout, so the reviewer reads the change and the fixed file, and its review approves it.
    coordinate(coordinator, _post_and_launch('commit-reviewer', 'board', 'task-4', 'Review the slug fix', patch=patch))
    _reviewed(flow, patch, monkeypatch)
    # Nothing is committed before the gate: the template's commit step comes after its GO, and the broker's own
    # checks refuse a push asked for early (no GO in the ledger for the fixed tree) or by a fixer (its role).
    tree = _fixed_tree(flow)
    assert (statuses(flow.plan())['commit'], flow.host.writes) == ('waiting', [])
    with pytest.raises(BrokerRefused, match='no final-go GO for this tree') as early:
        flow.broker('committer-19').push(RUN, 'committer-19', branch=BRANCH, patch_key=patch, tree_hash=tree,
                                         message='Keep a slug exactly max_length long')
    with pytest.raises(BrokerRefused, match='The fixer role may not push bundle') as fixer:
        flow.broker('fixer-4').push(RUN, 'fixer-4', branch=BRANCH, patch_key=patch, tree_hash=tree, message='m')
    assert (early.value.status, fixer.value.status, flow.host.writes) == (409, 403, [])

    # The gate's two tasks name the fixer's patch: the harness applies it to each one's checkout and hashes the tree
    # before anything runs, so the checks run on the fix and the record's tree is that tree, never a model's word.
    coordinate(coordinator, [[use('complete_step', step='board')], [use('read_board')],
                             *_post_and_launch('gate-runner', 'gate', 'task-5', 'Run the gate packs', patch=patch)])
    flow.run_agent('gate-runner-6', [
        [use('read_file', path='slugs.py')], [use('run_gate')],
        [use('write_gate_record', verdict='GO', tree_hash='d' * 40, packs=['python-ts'])],
        _done('every check passed')], monkeypatch)
    assert flow.read('gate-runner-6', 'slugs.py') == [FIXED]
    # The board ties the final go to the patch the gate runner's checks ran on: never another submitted patch.
    other = patch.rsplit('/', 1)[0] + '/task-9-0a1b2c3d.diff'
    with pytest.raises(Exception, match="a final go judges the patch the gate runner's checks passed on"):
        flow.transport('coordinator-1').post({'op': 'post', 'role': 'final-go', 'flow_step': 'gate', 'title': 'Go',
                                              'spec': {'instructions': 'The final go.', 'patch': other}})
    coordinate(coordinator, _post_and_launch('final-go', 'gate', 'task-6', 'The final go', patch=patch))
    # (7.610.00: its GO rests on what it read: the gate runner's GO record of its tree, the findings, every page)
    flow.run_agent('final-go-7', [[use('read_file', path='slugs.py')], [use('read_gate_record')], [use('read_findings')],
                                  [use('write_gate_record', verdict='GO', reasons=['checked'])], _done('GO')],
                   monkeypatch)
    assert flow.read('final-go-7', 'slugs.py') == [FIXED]
    plan = flow.plan()
    assert (statuses(plan)['gate'], statuses(plan)['commit']) == ('done', 'ready')
    tasks = {task.task_id: task for task in flow.api.store.tasks('default', RUN)}
    records = [json.loads(flow.s3.get_object(Bucket=WORKSPACE_BUCKET, Key=tasks[task].result_keys[0])['Body'].read())
               for task in ('task-5', 'task-6')]
    assert [(record['verdict'], record['tree_hash']) for record in records] == [('GO', tree), ('GO', tree)]
    return coordinator, patch, tree


def test_a_bug_hunt_runs_every_step_with_its_roles_skill_to_the_draft_pull_request(
        bug_hunt: BugHunt, monkeypatch: pytest.MonkeyPatch):
    flow = bug_hunt
    coordinator, patch, tree = through_the_gate(flow, monkeypatch)

    pushed, opened = _commit_and_open(flow, coordinator, patch, tree, monkeypatch)
    assert coordinate(coordinator, [[use('read_flow')], _done('the flow reached its pull request')]) == 'done'

    # Every step's agent was launched by the board through the runtime, with its role's skill's argv and label.
    assert flow.launcher.launched == ['hunter-2', 'plan-reviewer-3', 'fixer-4', 'commit-reviewer-5', 'gate-runner-6',
                                      'final-go-7', 'committer-8', 'pr-author-9']
    table = boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)
    for agent_id in ['coordinator-1', *flow.launcher.launched]:
        row = table.get_item(Key={'pk': f'WS#default#RUN#{RUN}', 'sk': f'AGENT#{agent_id}'}).get('Item')
        assert row is not None
        skill, argv = SKILLS[str(row['role'])], row['harness']
        assert isinstance(argv, list)
        assert (tuple(argv), row['model'], row['skill_version']) == (
            harness_argv(skill), skill.model, f'{skill.name}@template-{skill.version}')
    plan = flow.plan()
    assert statuses(plan) == {'start': 'done', 'hunt': 'done', 'check': 'done', 'board': 'done', 'gate': 'done',
                              'commit': 'done', 'pr_author': 'done', 'pr': 'done', 'human': 'skipped'}
    # The outputs went where their readers read them, recorded on the tasks (the fixer's: its submitted patch, the
    # one the committer pushed). The host writes went through the broker, each writer as its own session: the push
    # only after the GO, rebuilt by the host from the patch to exactly the tree the gate judged, and the draft on
    # that branch's tree.
    tasks = {task.task_id: task for task in flow.api.store.tasks('default', RUN)}
    assert all(task.state == 'done' for task in tasks.values())
    # (the hunter's two: its findings and, 7.608.00, its plan; the plan reviewer's one: its review, naming the
    # hunter's plan; the commit reviewer's two: its findings and, 7.54.00, its review's verdict)
    assert [len(tasks[t].result_keys) for t in ('task-1', 'task-2', 'task-3', 'task-4', 'task-5', 'task-6')] == [
        2, 1, 1, 2, 1, 1]
    assert tasks['task-3'].result_keys == (patch,)
    review = next(key for key in tasks['task-4'].result_keys if key.endswith('/_review/attempt-1/review.json'))
    assert json.loads(flow.s3.get_object(Bucket=WORKSPACE_BUCKET, Key=review)['Body'].read())['verdict'] == 'approve'
    [planned] = [key for key in tasks['task-1'].result_keys if '/_plan/' in key]
    [judged] = tasks['task-2'].result_keys
    assert json.loads(flow.s3.get_object(Bucket=WORKSPACE_BUCKET, Key=judged)['Body'].read())['plan'] == planned
    assert flow.host.writes == [('push_bundle', pushed['branch'], pushed['tree']),
                                ('open_or_update_draft_pr', opened['branch'], tree)]
    assert flow.broker_calls() == [(f'{RUN}.19', 'push_bundle', 409), (f'{RUN}.4', 'push_bundle', 403),
                                   (f'{RUN}.8', 'push_bundle', 200), (f'{RUN}.9', 'open_or_update_draft_pr', 200)]
    assert [json.loads(text)['broker'] for text in flow.results('pr-author-9', '{"branch"')] == [
        {'number': PULL_REQUEST.number, 'url': PULL_REQUEST.url}]
    ends_done_at_the_next_tick(flow)


def test_an_agent_that_stops_without_finishing_takes_the_run_to_a_person(bug_hunt: BugHunt,
                                                                         monkeypatch: pytest.MonkeyPatch):
    flow = bug_hunt
    coordinate(flow.coordinator(), _post_and_launch('hunter', 'hunt', 'task-1', 'Hunt in slugs.py'))
    # The model reads one file and answers without a tool twice: the session ends, its task goes to a person.
    assert flow.run_agent('hunter-2', [[use('read_file', path='slugs.py')]], monkeypatch) == 0
    task = flow.api.store.task('default', RUN, 'task-1')
    plan = flow.plan()
    assert (task.state, statuses(plan)['hunt'], statuses(plan)['board'], plan['at']) == (
        'needs_human', 'blocked', 'waiting', 'hunt')
    assert flow.launcher.launched == ['hunter-2']


def test_a_launch_of_a_role_with_no_skill_is_refused_by_the_board_before_an_agent_is_numbered(bug_hunt: BugHunt):
    caller: Callable[[dict[str, Any]], dict[str, Any]] = bug_hunt.transport('coordinator-1').post
    caller({'op': 'post', 'role': 'hunter', 'flow_step': 'hunt', 'title': 'Hunt', 'spec': {'instructions': 'Hunt.'}})
    bug_hunt.api.skill = lambda role: None if role == 'hunter' else SKILLS.get(role)
    with pytest.raises(Exception, match='no hunter agent can be launched yet: the role has no skill'):
        caller({'op': 'launch', 'task_id': 'task-1', 'role': 'hunter', 'language': 'python', 'paths': []})
    bug_hunt.api.skill = SKILLS.get
    assert caller({'op': 'launch', 'task_id': 'task-1', 'role': 'hunter', 'language': 'python',
                   'paths': []})['agent_id'] == 'hunter-2'
    assert bug_hunt.launcher.launched == ['hunter-2']
