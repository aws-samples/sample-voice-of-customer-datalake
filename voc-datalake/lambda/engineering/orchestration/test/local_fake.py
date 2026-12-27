"""The local fake runtime of ``npm run orchestration:run -- --models fake``: the Bug hunt test's, driven by a template.
Each scripted flow has its run (``run_flow``: the Bug hunt and fix, described below; 7.608.00 E1 ``run_feature``: the
Feature, which on its eval case stops at its gate, as a real run would), on one body (``_local_run``).

A run of the compiled Bug hunt and fix flow on one eval case's fixture, end to end, in process: moto for the tables
and buckets, voc-engineering-runtime's own handler on the local fake agent runtime, the board's API, the broker's own
handler behind the SigV4-checking function URL and a git host on the fixture (``runtime/test/
test_engineering_bug_hunt_flow.py``'s, reused as they are). Each agent runs the harness's own entry on a real git
checkout of the fixture, on a scripted Converse model that acts out the case's known fix (``known-fix.diff``) on
the skill its launch resolved (its role's bundled template, as the runtime and the board read it): the hunter runs
the case's check and writes what it shows, the fixer writes the fixed files and runs the tests, the gate runner's
``run_gate`` runs the gate plan's checks for real on the judged tree, and the committer and the PR author go through
the broker. Repository commands run for real in the checkout; the dependency step installs nothing (it would need the
registries): the test interpreter, with pytest, is the sandbox's here.

The scripted coordinator waits for its agents as a model must (7.54.00): it posts a step's task, launches its agent and
calls ``wait_for_agents``; the agent's whole session runs while it waits (at the wait's first sleep), and the board's
events go through the inbox router and the delivery function as the bus takes them, so the agent's ``task.done`` lands
in the conductor's inbox and the wait returns with it. Its ``finish`` meets the harness's finish rule: it finishes once
the flow has.

After each step of the flow it evaluates the step's assertions (``params.assert``) on what the step recorded, as the
board will, and prints them. The run is test support (moto, the runtime's test doubles), loaded only by the runner.
"""
from __future__ import annotations

import dataclasses
import functools
import itertools
import json
import re
import shutil
import sys
import tempfile
from collections.abc import Callable, Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

import boto3
import pytest
from moto import mock_aws

from engineering.agent_memory.model import MemoryInput, Provenance, Scope
from engineering.agent_memory.store import AgentMemoryStore
from engineering.benchmark import cases as bench_cases
from engineering.benchmark.runner import ReportedFinding, score_review
from engineering.board.api import BoardApi
from engineering.board.inbox import Inbox
from engineering.board.store import COORDINATE_TASK, BoardStore
from engineering.bus.publish import EventBridgePublisher
from engineering.bus.router import Router
from engineering.bus.schema import Message
from engineering.connectors.broker import Broker
from engineering.connectors.dial import WaysOfWorking
from engineering.connectors.hosts import (
    CommentTarget,
    Connector,
    PullRequestRef,
    PullRequestState,
    ReadKind,
    ReadPage,
)
from engineering.connectors.patches import WorkspacePatches
from engineering.connectors.records import RunRecords, WriteClaims
from engineering.conversation.store import ConversationStore
from engineering.flow.ledger import read_gate_record
from engineering.flow.step_memory import MEMORY_ATTRIBUTE, decode
from engineering.knowledge.store import Actor
from engineering.learning import reactions_broker
from engineering.orchestration import assertions
from engineering.orchestration.assertions import Recorded, Result
from engineering.quality_gate import packs
from engineering.runtime import handler
from engineering.runtime.broker_head import Head
from engineering.runtime.company_memory import MEMORY_FUNCTION_ENV
from engineering.runtime.harness import gate_tools
from engineering.runtime.harness import main as harness_main
from engineering.runtime.harness.converse_loop import ConverseAdapter
from engineering.runtime.interface import CODE_ROLES
from engineering.runtime.outputs import PULL_REQUEST_FILES_PAGE
from engineering.runtime.test import conftest as runtime_world
from engineering.runtime.test import test_engineering_bug_hunt_flow as bug_hunt
from engineering.runtime.test.broker_stub import AgentSessions, FunctionUrl
from engineering.runtime.test.harness_fakes import use
from engineering.runtime.test.local_runtime import LocalAgentRuntime
from engineering.runtime.test.test_engineering_board_bus import Events
from engineering.runtime.test.test_engineering_harness_main import _vm_directory, fixture_repository, run_git
from engineering.skills.templates import bundled
from engineering.workspace.store import WorkspaceStore
from shared import aws as shared_aws
from shared import deployment_freeze
from shared.ai_mode import MODE_AI_DRIVEN, ai_mode_key
from shared.workflow_engineering import flow_settings, step_assertions
from shared.workflow_schema import encode_definition

Out = Callable[[str], None]
#: An agent's whole session, run while the coordinator waits: the errors it was handed.
Agent = Callable[[], list[str]]
RUN = bug_hunt.RUN
#: The flow's steps whose work this script plays, in order (the flow's own ids).
STEPS = ('hunt', 'board', 'gate', 'commit', 'pr_author')
INSTALLED_NOTHING = ('(the local run installs nothing: the dependency step needs the registries; the test interpreter '
                     'and its pytest are the sandbox\'s here)')


class FakeRunError(ValueError):
    """A repository the scripted models cannot act on (no eval case with a known fix around it)."""


@dataclass(frozen=True)
class Case:
    """The eval case the repository is the fixture of, and its known fix, as the scripts need it."""

    directory: Path
    record: Mapping[str, Any]
    files: Mapping[str, str]
    fixed: Mapping[str, str]
    source: str
    line: int
    #: (7.608.00 E2) A review case's check, as the benchmark reads it (None for a fix's case).
    review: bench_cases.ReviewCheck | None = None

    @property
    def language(self) -> str:
        """(7.608.00 E1) The image language a real run of the case names: node for a package.json, else python."""
        return 'node' if 'package.json' in self.files else 'python'

    @property
    def check(self) -> list[str]:
        argv = list(self.record['check']['argv'])
        return [sys.executable if argv[0] == 'python3' else argv[0], *argv[1:]]


def _first_removed_line(diff: str, path: str) -> int:
    """The line (in the original file) of the first line ``diff`` removes from ``path``."""
    current, line = '', 0
    for text in diff.splitlines():
        if text.startswith('+++ '):
            current = text[6:] if text.startswith('+++ b/') else text[4:]
        elif text.startswith('@@ ') and current == path:
            line = int(text.split()[1].lstrip('-').split(',')[0])
        elif current == path and line and text.startswith('-'):
            return line
        elif current == path and line and not text.startswith('+'):
            line += 1
    return 1


def load_review_case(repo: Path) -> Case:
    """(7.608.00 E2) A review eval case around ``repo`` (``<case>/repo``), read and checked by the benchmark's own
    loader (``benchmark.cases.load_case``: a ``review`` case, its expected findings): its files, no known fix (a review
    changes nothing), its first expected finding's file and line."""
    try:
        bench = bench_cases.load_case(repo.parent)
    except bench_cases.BenchmarkError as error:
        raise FakeRunError(f'{repo} is not a review eval case\'s fixture: {error}') from error
    if repo.name != 'repo' or not isinstance(bench.check, bench_cases.ReviewCheck) or not bench.check.findings:
        raise FakeRunError(f'{repo} is not a review eval case\'s fixture (<case>/repo, beside a case.json of kind '
                           'review naming its expected findings): the scripted reviewer reports those')
    files = {path.relative_to(repo).as_posix(): path.read_text(encoding='utf-8')
             for path in sorted(repo.rglob('*')) if path.is_file() and '__pycache__' not in path.parts}
    first = bench.check.findings[0]
    return Case(repo.parent, {'title': bench.title, 'task': bench.task}, files, {}, first.file, first.first_line,
                review=bench.check)


def load_case(repo: Path) -> Case:
    """The eval case around ``repo`` (``<case>/repo``), its files and the files its known fix leaves."""
    directory = repo.parent
    record_file, diff_file = directory / 'case.json', directory / 'known-fix.diff'
    if repo.name != 'repo' or not record_file.is_file() or not diff_file.is_file():
        raise FakeRunError(f'{repo} is not an eval case\'s fixture with a known fix (<case>/repo, beside case.json and '
                           'known-fix.diff): the scripted models act out that fix')
    files = {path.relative_to(repo).as_posix(): path.read_text(encoding='utf-8')
             for path in sorted(repo.rglob('*')) if path.is_file() and '__pycache__' not in path.parts}
    diff = diff_file.read_text(encoding='utf-8')
    with tempfile.TemporaryDirectory() as scratch:
        shutil.copytree(repo, scratch, dirs_exist_ok=True)
        run_git('-C', scratch, 'apply', str(diff_file))
        changed = assertions.patch_paths(diff)
        fixed = {path: (Path(scratch) / path).read_text(encoding='utf-8') for path in changed}
    source = next((path for path in changed if not assertions.is_test_path(path)), None)
    if source is None:
        raise FakeRunError(f'{diff_file} changes tests only: the scripts need the file the bug is in')
    return Case(directory, json.loads(record_file.read_text(encoding='utf-8')), files, fixed, source,
                _first_removed_line(diff, source))


@dataclass
class Code:
    """A session's runner on its real checkout: the harness's own git and repository commands run for real there; a
    command with network (the dependency step) is answered without running."""

    checkout: Any
    real: bool

    def run(self, argv: Sequence[str], *, timeout_seconds: int, repository_code: bool = True, network: bool = False,
            in_checkout: bool = True, on_wait: Callable[[], None] | None = None) -> dict[str, Any]:
        if repository_code and (network or not self.real):
            return {'exit_code': 0, 'stdout_tail': INSTALLED_NOTHING if network else '', 'stderr_tail': '',
                    'timed_out': False}
        return self.checkout.run(argv, timeout_seconds=timeout_seconds, repository_code=repository_code,
                                 network=network, in_checkout=in_checkout, on_wait=on_wait)


#: (8.00.00) The pull request a local PR review run reviews: the case's fixture as its head (the run's commit).
REVIEWED: Final = 1


@dataclass
class Host(bug_hunt.GitHost):
    """The test's git host, keeping each pull request's text too (ready for review or a draft, as the broker asks);
    (8.00.00) the pull request a PR review run reviews (``REVIEWED``: open, its head the run's commit, its changed
    files ``changed``), and the comments posted on it."""

    pull_requests: list[dict[str, Any]] = field(default_factory=list)
    #: The reviewed pull request's changed files (a PR review case's: the file its task names).
    changed: tuple[str, ...] = ()
    comments: list[dict[str, Any]] = field(default_factory=list)

    def pull_request_state(self, connection_id: str, number: int) -> PullRequestState | None:
        if (connection_id, number) != ('conn-1', REVIEWED) or not self.changed:
            return None
        return PullRequestState(state='open', head_commit=runtime_world.COMMIT, base='main')

    def read(self, connection_id: str, kind: ReadKind, target: str, cursor: str | None, branch: str = '') -> ReadPage:
        """A page of the reviewed pull request's changed files, as the clients shape it (one page here); any other
        read as the bug hunt's host answers it."""
        if kind != 'pull_request_files':
            return super().read(connection_id, kind, target, cursor, branch)
        if (connection_id, target, cursor) != ('conn-1', str(REVIEWED), '1'):
            raise AssertionError(f'a read of another pull request page: {(connection_id, target, cursor)}')
        files = [{'path': path, 'previous_path': None, 'status': 'added', 'patch': '', 'patch_cut': False}
                 for path in self.changed[:PULL_REQUEST_FILES_PAGE]]
        return ReadPage(content=json.dumps({'pull_request': REVIEWED, 'files': files, 'page': 1, 'last_page': 1}),
                        next_cursor=None)

    def post_comment(self, connection_id: str, on: CommentTarget, number: int, body: str) -> str:
        if connection_id != 'conn-1':
            raise AssertionError(f'a comment on another connection: {connection_id}')
        self.comments.append({'on': on, 'number': number, 'body': body})
        return f'https://github.com/{bug_hunt.REPOSITORY}/pull/{number}#issuecomment-{len(self.comments)}'

    def head_commit(self, connection_id: str, branch: str) -> str | None:
        """The run's commit is the default branch's head (the run is started on it)."""
        return runtime_world.COMMIT if (connection_id, branch) == ('conn-1', 'main') else None

    def issue_state(self, connection_id: str, number: int) -> str | None:
        return 'open' if connection_id == 'conn-1' and number > 0 else None

    def open_or_update_draft_pr(self, connection_id: str, branch: str, base: str, title: str, body: str,
                                tree_hash: str, *, draft: bool = True) -> PullRequestRef:
        opened = super().open_or_update_draft_pr(connection_id, branch, base, title, body, tree_hash, draft=draft)
        self.pull_requests.append({'branch': branch, 'tree': tree_hash, 'draft': draft, 'title': title, 'body': body})
        return opened


@contextmanager
def _wired(work: Path) -> Generator[pytest.MonkeyPatch]:
    """voc-engineering-runtime's handler on moto and the local fake, wired from its environment."""
    environment = sorted({
        'ENGINEERING_TABLE': runtime_world.TABLE, 'ENGINEERING_SETTINGS_TABLE': runtime_world.TABLE,
        'ENGINEERING_WORKSPACE_BUCKET': runtime_world.WORKSPACE_BUCKET, 'RAW_DATA_BUCKET': runtime_world.BUCKET,
        'ENGINEERING_BOARD_URL': runtime_world.BOARD_URL, 'ENGINEERING_BROKER_URL': runtime_world.BROKER_URL,
        'ENGINEERING_BUS_NAME': runtime_world.BUS, 'SUPERVISOR_RULE_NAME': runtime_world.SCHEDULE,
        'ENGINEERING_AGENT_ROLES': runtime_world.AGENT_ROLES_ENV,
        # (7.608.00 E1: a node image too, for a JavaScript case, as a deployment that builds one has)
        'ENGINEERING_AGENT_RUNTIMES': json.dumps({**runtime_world.IMAGE_ARNS, 'node': {
            'standard': 'arn:aws:bedrock-agentcore:us-east-1:123456789012:runtime/voc_eng_node-a7b8c9'}}),
        'ENGINEERING_BENCHMARK_CASES': '[]',
        'AWS_REGION': 'us-east-1', 'AWS_DEFAULT_REGION': 'us-east-1', 'HOME': str(work / 'home'),
    }.items())
    with mock_aws(), pytest.MonkeyPatch.context() as patched:
        for name, value in environment:
            patched.setenv(name, value)
        # (no memory API in the local world, whatever the process holds: agents/test/conftest.py sets one at import)
        patched.delenv(MEMORY_FUNCTION_ENV, raising=False)
        # (the handler's supervisor waits for no boot command within a tick: runtime/test/conftest.py QuickSupervisor)
        for name, value in (('_runtime', LocalAgentRuntime), ('_checkout_cache', runtime_world.ReadyCache),
                            ('_own_credentials', runtime_world.FakeCredentials), ('_supervisor_cache', None),
                            ('_learning_cache', None), ('Supervisor', runtime_world.QuickSupervisor)):
            patched.setattr(handler, name, value)
        patched.setattr(reactions_broker, '_OPENER', runtime_world.NoPullRequest())
        # (7.607.00) No migration freeze in the local world, which has no voc-workspaces (the tests' own conftest
        # stubs it as this does; without it `orchestration:run --models fake` read the board as frozen, a 503)
        patched.setattr(deployment_freeze, 'FREEZE', deployment_freeze.FreezeCache(
            lambda: False, read_mark=lambda: None, read_guard=lambda: None))
        for client in ('_dynamodb_resource', '_dynamodb_client', '_s3_client', '_lambda_client', '_eventbridge_client'):
            patched.setattr(shared_aws, client, None)
        handler._sts_client.cache_clear()
        s3 = boto3.client('s3', region_name='us-east-1')
        for bucket in (runtime_world.BUCKET, runtime_world.WORKSPACE_BUCKET):
            s3.create_bucket(Bucket=bucket)
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        for table in (runtime_world.TABLE, bug_hunt.AGGREGATES):
            dynamodb.create_table(TableName=table, BillingMode='PAY_PER_REQUEST', KeySchema=[
                {'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
                AttributeDefinitions=[{'AttributeName': key, 'AttributeType': 'S'} for key in ('pk', 'sk')])
        events = boto3.client('events', region_name='us-east-1')
        events.put_rule(Name=runtime_world.SCHEDULE, ScheduleExpression='rate(1 minute)', State='DISABLED')
        events.create_event_bus(Name=runtime_world.BUS)
        yield patched


@dataclass
class LocalRun:
    """One run: the Bug hunt test's world on the case's fixture, and what the run printed and evaluated."""

    world: bug_hunt.BugHunt
    host: Host
    case: Case
    flow: Mapping[str, Any]
    patched: pytest.MonkeyPatch
    out: Out
    issue: int | None
    #: The board's events (its publisher's), and the inbox router they go through as the bus takes them.
    events: Events
    router: Router
    results: dict[str, tuple[Result, ...]] = field(default_factory=dict)
    coordinator: Any = None
    #: The board's events routed so far.
    routed: int = 0
    #: (7.608.00 E1) What the coordinator's last stretch was answered, each tool result in turn.
    said: list[str] = field(default_factory=list)

    def tasks(self) -> list[Any]:
        return list(self.world.api.store.tasks('default', RUN))

    def objects(self, *roles: str) -> list[tuple[str, str, bytes]]:
        """Each output the tasks of ``roles`` recorded: (role, key, body)."""
        s3 = self.world.s3
        return [(task.role, key, s3.get_object(Bucket=runtime_world.WORKSPACE_BUCKET, Key=key)['Body'].read())
                for task in self.tasks() if task.role in roles for key in task.result_keys]

    def recorded(self) -> Recorded:
        """What the run has recorded so far, as the assertions read it."""
        findings, patches, gates, reviews = [], [], [], []
        for role, key, body in self.objects('hunter', 'commit-reviewer', 'pr-reviewer', 'fixer', 'builder', 'gate-runner',
                                             'final-go'):
            if '/_patches/' in key:
                patches.append(body.decode())
            elif key.endswith('/record.json'):
                gates.append({**json.loads(body), 'by': role})
            elif '/_review/' in key:
                reviews.append({**json.loads(body), 'by': role})
            elif key.endswith('.jsonl'):
                findings += [{**json.loads(line), 'by': role} for line in body.decode().splitlines() if line]
        posted = tuple((task.role, task.posted_by.rsplit('-', 1)[0]) for task in self.tasks() if task.posted_by)
        pushes = tuple({'branch': branch, 'tree': tree} for op, branch, tree in self.host.writes if op == 'push_bundle')
        return Recorded(findings=tuple(findings), posted=posted, patches=tuple(patches), gate_records=tuple(gates),
                        pushes=pushes, pull_requests=tuple(self.host.pull_requests), reviews=tuple(reviews),
                        comments=tuple(self.host.comments),
                        issue=self.issue, pr_setting=str(flow_settings(self.flow['definition'])['pr']))

    def agent(self, agent_id: str, turns: Sequence[bug_hunt.Turn]) -> list[str]:
        """``agent_id``'s whole session through the harness's entry on its real checkout; the errors it was handed."""
        argv, env = self.world.environment(agent_id)
        role = env['VOC_ROLE']
        # (read before the model takes its turns: it answers them one by one, off the list; a turn that answers from
        # the opening is not known yet)
        summary = next((block['toolUse']['input'].get('summary', '') for turn in turns if not callable(turn)
                        for block in turn if block.get('toolUse', {}).get('name') == 'finish'), '')
        # (the role's bundled template: the skill the runtime's launch resolved and the board's skill op serves)
        template = bundled().skill(role)
        if template is None:
            raise FakeRunError(f'the bundle has no template for {role}')
        model = self.world.models[agent_id] = bug_hunt.ScriptedModel(template.skill, turns)
        vm = self.world.tmp / agent_id / 'vm'
        runner = Code(_vm_directory(vm, self.world.cache, self.world.commit), real=role in CODE_ROLES)
        self.patched.setattr(harness_main, 'build_session',
                             functools.partial(bug_hunt.BUILD_SESSION, checkout=str(vm / 'work' / 'repo')))
        ports = self.world.ports(agent_id, env['VOC_TASK_ID'], int(env['VOC_ATTEMPT']))
        harness_main.main(list(argv[3:]), env, s3=self.world.s3, ports=ports, bedrock=lambda: model, runner=runner)
        self.out(f'  {agent_id} ({role}, {template.label}): {summary}')
        return model.refused()

    def deliver(self) -> None:
        """The board's events since the last call through the inbox router, which hands the delivery function the
        ones for an inbox (a posted task's, and the conductor's notices: a task done, failed or needing a person)."""
        for entry in self.events.entries[self.routed:]:
            self.router.route_event(str(entry['Source']), json.loads(entry['Detail']),
                                    detail_type=str(entry['DetailType']))
        self.routed = len(self.events.entries)

    def coordinate(self, turns: list[list[dict[str, Any]]], agent: tuple[str, Agent] | None = None) -> list[str]:
        """One stretch of the run coordinator's one session (started at its first), on the model of the skill its
        launch resolved, none of its calls refused. ``agent``: the agent (its id and its session) that runs while the
        coordinator waits for it, at the wait's first sleep; what each wait brought is printed. The agent's errors."""
        if self.coordinator is None:
            self.coordinator = self.world.coordinator()
        session, pending, errors, now = self.coordinator, [agent] if agent else [], [], [0.0]

        def sleep(seconds: float) -> None:
            now[0] += seconds
            while pending:
                errors.extend(pending.pop()[1]())
                self.deliver()

        session.context.sleep, session.context.clock = sleep, lambda: now[0]
        skill = session.tools.skill
        model = bug_hunt.ScriptedModel(skill, turns)
        ConverseAdapter(model, skill.model).run(session)
        self.said = _results(model)
        if model.refused():
            raise FakeRunError(f'the coordinator was refused: {model.refused()}')
        if agent is not None and pending:
            raise FakeRunError(f'the coordinator never waited for {agent[0]}')
        for news in waits(model):
            self.out(f'  {session.context.agent_id} waited for {agent[0] if agent else "its agents"}: {news}')
        return errors

    def plan(self) -> dict[str, Any]:
        """The flow as the run's current coordinator reads it (a Resume's own, after one)."""
        return self.world.plan(self.coordinator.context.agent_id if self.coordinator else 'coordinator-1')

    def resumed_by_a_person(self) -> None:
        """(7.608.00 E2) A person's Resume at the run's decision point: every session ended (the supervisor ends each
        as its harness exits), the next tick puts the run at the person, their Resume reopens the coordinate task for
        a new coordinator, whose session this run's coordinator becomes."""
        sessions = handler._supervisor().sessions
        for agent_id in ['coordinator-1', *self.world.launcher.launched]:
            session = sessions.get(RUN, agent_id)
            if session is not None:
                sessions.save(dataclasses.replace(session, status='done', exec_id=None))
        handler.lambda_handler({'action': 'tick'}, None)
        run = handler._runs().get(RUN)
        self.out(f'    the run is {run.status if run else "(none)"} at {run.waiting_at if run else "(none)"}; a person '
                 'resumes it')
        handler.lambda_handler({'action': 'signal', 'run_id': RUN, 'signal': 'resume', 'actor': bug_hunt.STARTER}, None)
        task = self.world.api.store.task('default', RUN, COORDINATE_TASK)
        self.coordinator = self.world.coordinator(task.launched_agent, attempt=task.attempt)

    def step_done(self, step: str) -> None:
        """The step's state as the conductor says, then its assertions on what it recorded."""
        node = next(node for node in self.flow['definition']['nodes'] if node['id'] == step)
        status = bug_hunt.statuses(self.plan()).get(step)
        found = self.results[step] = assertions.evaluate_all(step_assertions(node), self.recorded())
        self.out(f'step {step}: {status}')
        for result in found:
            self.out(f'    assert {result.check}: {"pass" if result.passed else "FAIL"} ({result.detail})'
                     + ('' if result.passed or result.on_fail == 'block' else f' [{result.on_fail}]'))


#: A message a wait brought, as its DATA block opens (``tools.as_data``: ``message:<kind>``).
_MESSAGE: Final = re.compile(r'^<<<DATA message:(\S+) ', re.MULTILINE)


def _results(model: bug_hunt.ScriptedModel) -> list[str]:
    """Every tool result a stretch's model was handed, in turn."""
    messages = model.requests[-1]['messages'] if model.requests else []
    return [block['toolResult']['content'][0]['text'] for message in messages for block in message['content']
            if 'toolResult' in block]


def waits(model: bug_hunt.ScriptedModel) -> list[str]:
    """What each ``wait_for_agents`` of the stretch returned: the kinds of the messages it brought, or its first line."""
    messages = model.requests[-1]['messages'] if model.requests else []
    found = []
    for asked, answered in itertools.pairwise(messages):
        if any(block.get('toolUse', {}).get('name') == 'wait_for_agents' for block in asked['content']):
            text = next(block['toolResult']['content'][0]['text'] for block in answered['content']
                        if 'toolResult' in block)
            kinds = _MESSAGE.findall(text)
            found.append(f'news ({", ".join(kinds)})' if kinds else text.splitlines()[0])
    return found


def _post(role: str, step: str, task: str, title: str, *, language: str = 'python',
          **extra: str) -> list[list[dict[str, Any]]]:
    """The coordinator's post of one task for a live step, its launch (in the case's image ``language``), and its
    wait for the agent."""
    return [[use('post_task', role=role, step=step, title=title, instructions=f'{title}: see the board.', **extra)],
            [use('launch_agent', task_id=task, role=role, language=language)], [use('wait_for_agents')]]


def _finish(summary: str) -> list[dict[str, Any]]:
    return [use('finish', summary=summary)]


def _hunt(run: LocalRun) -> None:
    case = run.case
    finding = {'file': case.source, 'line': case.line, 'severity': 'blocking', 'rule': 'wrong-result',
               'title': str(case.record['title'])[:200], 'evidence': f'{" ".join(case.check[:3])} ... exits 1 on the '
               f'fixture: the case\'s check fails at {case.source}:{case.line}'}
    errors = run.coordinate([[use('read_flow')], *_post('hunter', 'hunt', 'task-1', f'Hunt in {case.source}')],
                            ('hunter-2', lambda: run.agent('hunter-2', [
                                [use('list_files', path='')], [use('read_file', path=case.source)],
                                [use('run', argv=case.check)],
                                [use('write_findings', package='.', shard='hunt', findings=[finding])],
                                # (7.608.00: its fix is the run's plan, which the check reviews before the board)
                                [use('write_plan', requirements=[{'id': 'R1', 'text': str(case.record['title'])[:200]}],
                                     tasks=[_planned(case)])],
                                _finish('one bug confirmed by the case\'s check, its fix written as the plan')])))
    run.out(f'    the hunter\'s check of the bug exited non-zero, as it should: {len(errors)} error result(s)')
    run.step_done('hunt')


def _planned(case: Case) -> dict[str, Any]:
    """(7.608.00) The hunter's plan of its one fix task: what the task says, as a plan's task."""
    return {'id': 'T1', 'role': 'fixer', 'title': 'Fix: ' + str(case.record['title'])[:180],
            'objective': str(case.record['task'])[:400], 'files': [case.source],
            'acceptance_test': ' '.join(case.check[:3]), 'out_of_bounds': 'the code around the bug', 'covers': ['R1']}


def _check(run: LocalRun, whose: str = 'hunter', reason: str = 'the bug has its fix task, with the check that '
           'shows it') -> None:
    """(7.608.00) The plan check: the plan reviewer reads ``whose`` plan and approves it, by its own review, before
    the board takes its tasks."""
    errors = run.coordinate([[use('read_flow')], *_post('plan-reviewer', 'check', 'task-2', 'Review the plan',
                                                        language=run.case.language)],
                            ('plan-reviewer-3', lambda: run.agent('plan-reviewer-3', [
                                [use('read_plan')], [use('write_review', verdict='approve', reasons=[reason])],
                                _finish('approved: every requirement has a tested task')])))
    if errors:
        raise FakeRunError(f'the plan reviewer was refused: {errors}')
    [review] = [key for task in run.tasks() if task.role == 'plan-reviewer' for key in task.result_keys]
    planned = json.loads(run.world.s3.get_object(Bucket=runtime_world.WORKSPACE_BUCKET, Key=review)['Body'].read())
    run.out(f'    the plan reviewer judged the {whose}\'s plan {planned["plan"].rsplit("/", 1)[-1]}: {planned["verdict"]}')
    run.step_done('check')


def _fix(run: LocalRun) -> None:
    case = run.case
    tests = [sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider']
    errors = run.coordinate(
        # (7.608.00: the coordinator posts the approved plan's fix task, as read_plan serves it)
        [[use('read_plan')], *_post('fixer', 'board', 'task-3', 'Fix: ' + str(case.record['title'])[:180])],
        ('fixer-4', lambda: run.agent('fixer-4', [
            [use('read_file', path=case.source)],
            *[[use('write_file', path=path, text=text)] for path, text in case.fixed.items()],
            [use('run', argv=case.check)], [use('run', argv=tests)],
            [use('submit_work', summary='the fix and its test')],
            _finish(f'fixed {case.source} with a test; the case\'s check and the tests pass')])))
    if errors:
        raise FakeRunError(f'the fixer was refused: {errors}')


#: The first line of a ``read_patch`` answer (7.54.00): the patch's name and its pages.
_PATCH_READ: Final = re.compile(r'^The submitted patch (\S+): page 1 of (\d+)\.$', re.MULTILINE)


def _said(run: LocalRun, agent_id: str) -> str:
    """Every tool result ``agent_id``'s session handed its model, in turn."""
    messages = run.world.models[agent_id].requests[-1]['messages']
    return '\n'.join(block['toolResult']['content'][0]['text'] for message in messages
                     for block in message['content'] if 'toolResult' in block)


def _board(run: LocalRun) -> None:
    """The fix, then its review (7.54.00): the commit reviewer's task names the fixer's submitted patch, which it
    reads with ``read_patch`` and finds applied to its checkout (``read_file`` answers the fixed file), and its review
    approves it."""
    case = run.case
    _fix(run)
    errors = run.coordinate(_post('commit-reviewer', 'board', 'task-4', 'Review the fix', patch=_patch(run)),
                            ('commit-reviewer-5', lambda: run.agent('commit-reviewer-5', [
                                [use('read_patch', page=1)], [use('read_file', path=case.source)],
                                [use('write_findings', package='.', shard='review', findings=[{
                                    'file': case.source, 'line': case.line, 'severity': 'nit', 'rule': 'scope',
                                    'title': 'The fix is the one line the bug needs',
                                    'evidence': 'only the operator changed'}])],
                                [use('write_review', verdict='approve',
                                     reasons=['the fix is the one line the bug needs, and its test fails without it'])],
                                _finish('approved: no blocking finding')])))
    if errors:
        raise FakeRunError(f'the commit reviewer was refused: {errors}')
    said = _said(run, 'commit-reviewer-5')
    found = _PATCH_READ.search(said)
    fixed = case.fixed[case.source].splitlines()[case.line - 1].strip()
    run.out(f'    the commit reviewer read the submitted patch {found[1] if found else "(none)"} '
            f'({found[2] if found else 0} page(s)); its checkout has the fixed {case.source}: '
            f'{"yes" if fixed and fixed in said else "no"}')
    run.coordinate([[use('complete_step', step='board')]])
    run.step_done('board')


def _unreadable_review(run: LocalRun) -> None:
    """The fix, then a review whose patch cannot be read (7.54.00: its task names a submitted patch's key with no
    object): the reviewer says it could not review, its task goes to a person, the board does not close, and the
    board's ``review.no_blocking`` fails, never passing on zero findings."""
    _fix(run)
    missing = f'{_patch(run).rsplit("/", 1)[0]}/task-9-00000000.diff'
    run.coordinate(_post('commit-reviewer', 'board', 'task-4', 'Review the fix', patch=missing),
                   ('commit-reviewer-5', lambda: run.agent('commit-reviewer-5', [
                       [use('read_patch')],
                       [use('write_review', verdict='could_not_review',
                            reasons=['the submitted patch could not be read'])],
                       _finish('could not review: the patch could not be read')])))
    refused = [line for line in _said(run, 'commit-reviewer-5').splitlines() if line.startswith('read_patch refused')]
    run.out(f'    the commit reviewer\'s read_patch: {refused[0] if refused else "answered"}')
    board = next(step for step in run.plan()['steps'] if step['step'] == 'board')
    run.out(f'    the board is {board["status"]}: {board.get("reason", "")}')
    run.step_done('board')


def _patch(run: LocalRun, role: str = 'fixer') -> str:
    [patch] = [key for task in run.tasks() if task.role == role for key in task.result_keys]
    return patch


def _run_gate(run: LocalRun, maker: str, record: Mapping[str, Any], finished: str,
              **post: str) -> tuple[str, list[str]]:
    """The gate runner's task on ``maker``'s submitted patch: ``run_gate``, then its ``record``; the patch and the
    errors the gate runner was handed. ``run_gate`` plans the packs' checks on the sandbox's interpreter ({python}):
    for a local run, the test interpreter, which has pytest (the dependency step installs nothing here)."""
    patch = _patch(run, maker)
    run.patched.setattr(gate_tools.packs, 'plan', functools.partial(packs.plan, python=sys.executable))
    errors = run.coordinate(
        [[use('read_board')], *_post('gate-runner', 'gate', 'task-5', 'Run the gate packs', patch=patch, **post)],
        ('gate-runner-6', lambda: run.agent('gate-runner-6', [
            [use('run_gate')], [use('write_gate_record', **record)], _finish(finished)])))
    return patch, errors


def _gate(run: LocalRun) -> str:
    patch, errors = _run_gate(run, 'fixer', {'verdict': 'GO', 'packs': ['python']}, 'every check passed')
    if errors:
        raise FakeRunError(f'the gate runner was refused: {errors}')
    [record] = [json.loads(body) for _, key, body in run.objects('gate-runner') if key.endswith('/record.json')]
    for check in record['rounds'][0]['checks']:
        run.out(f'    gate check {check["name"]}: {check["status"]}')
    run.coordinate(_post('final-go', 'gate', 'task-6', 'The final go', patch=patch), ('final-go-7', lambda: run.agent(
        # (7.610.00: the GO's reads, the gate record and the findings, before it)
        'final-go-7', [[use('read_file', path=run.case.source)], [use('read_gate_record')], [use('read_findings')],
                       [use('write_gate_record', verdict='GO', reasons=['every check passed',
                                                                        'no blocking finding is open'])],
                       _finish('GO')])))
    run.step_done('gate')
    return str(record['tree_hash'])


def _deliver(run: LocalRun, tree: str) -> None:
    """The commit and the pull request. The committer and the PR author know their write's patch, tree and branch only
    from their opening (7.71.02: the harness fills them in), and write the message, the title and the body alone."""
    patch, title = _patch(run), str(run.case.record['title'])[:200]
    told: dict[str, str] = {}

    def committing(opening: str) -> list[dict[str, Any]]:
        told.update(bug_hunt.told(opening, patch=bug_hunt.PATCH_NAMED, tree=bug_hunt.TREE_NAMED,
                                  branch=bug_hunt.BRANCH_NAMED))
        return [use('push_commit', message=title)]

    run.coordinate(_post('committer', 'commit', 'task-7', 'Commit the fix', patch=patch), ('committer-8', lambda: run.agent(
        'committer-8', [committing, _finish('pushed')])))
    named = ("the fixer's patch and the gate's tree" if (told.get('patch'), told.get('tree')) == (patch, tree)
             else 'another patch or tree')
    run.out(f'    the committer was told {named}, on the branch {told.get("branch", "(none)")}')
    run.step_done('commit')
    body = f'{run.case.record["task"]}\n\nTested by the new test; the quality gate said GO.'
    if run.issue is not None:
        body += f'\n\nFixes #{run.issue}'

    def authoring(opening: str) -> list[dict[str, Any]]:
        told.update(bug_hunt.told(opening, opens=bug_hunt.OPENS_NAMED))
        return [use('open_draft_pr', title=title, body=body)]

    run.coordinate(_post('pr-author', 'pr_author', 'task-8', 'Open the pull request'), ('pr-author-9', lambda: run.agent(
        'pr-author-9', [authoring, _finish('the pull request is open')])))
    run.out(f'    the PR author was told its pull request opens {told.get("opens", "(unsaid)")}')
    run.step_done('pr_author')


def _run_step(run_id: str, step: str, actor: str) -> None:
    """(8.00.00) The board's run of a ready memory or learning loop step: the runtime's own ``flow_step``, in process
    (as ``board/platform_steps.py`` ``LambdaStepRunner`` invokes it)."""
    handler.lambda_handler({'action': 'flow_step', 'run_id': run_id, 'step': step, 'actor': actor}, None)


def _start(world_dir: Path, case: Case, flow: Mapping[str, Any], patched: pytest.MonkeyPatch, out: Out,
           issue: int | None, *, review: bool = False) -> LocalRun:
    """The run started on the case (``review``, 8.00.00: a PR review run, on the pull request ``REVIEWED``: its start
    reads it open through the broker's head read, here the host's answer, and runs on its head, the run's commit)."""
    reviewed = {'pull_request': REVIEWED, 'host': 'github'} if review else {'commit': runtime_world.COMMIT}
    if review:
        patched.setattr(handler, '_start_head', lambda *_args, **_named: Head(
            commit=runtime_world.COMMIT, pull_request=PullRequestState('open', runtime_world.COMMIT, 'main')))
    handler.lambda_handler({'action': 'start_run', 'run_id': RUN, 'max_tasks': 20, 'goal': str(case.record['title']),
                            'connection': 'conn-1', 'repo': bug_hunt.REPOSITORY,
                            'language': case.language, 'flow': f'tpl_{flow["template_id"]}'[:64],
                            'flow_definition': encode_definition(flow['definition']), 'flow_revision': 1,
                            'actor': bug_hunt.STARTER, **reviewed,
                            **({'issue': issue, 'host': 'github'} if issue is not None else {})}, None)
    client = boto3.client('dynamodb', region_name='us-east-1')
    workspace = WorkspaceStore(boto3.client('s3', region_name='us-east-1'), runtime_world.WORKSPACE_BUCKET,
                               denied_is_missing=True)
    counter = iter(range(1, 100))
    launcher = bug_hunt.RuntimeLauncher()
    events = Events()
    api = BoardApi(BoardStore(client, runtime_world.TABLE, new_id=lambda: f'task-{next(counter)}'),
                   EventBridgePublisher(events, 'voc-engineering', 'voc.engineering/board'),
                   Inbox(client, runtime_world.TABLE), launcher=launcher,
                   gate_records=lambda key: read_gate_record(workspace, key),
                   # (the board's own wiring: a done step's recorded outputs, 7.608.00 a plan check's reviews among them)
                   outputs=workspace.read_bytes,
                   # (8.00.00, the board's own wiring: the agents' memory its memory op reads, and a ready memory or
                   # learning loop step run by the runtime's own flow_step, in process as the launches are)
                   memory=AgentMemoryStore(client, runtime_world.TABLE, is_user=lambda _user: False), steps=_run_step)

    def deliver(message: Message, seq: int) -> None:
        """The delivery function, handed what the router's Lambda invokes it with: its own entry point, so its calls
        are its role's (voc-engineering-delivery's), never the router's, which only invokes it."""
        handler.delivery_handler({'message': message.to_dict(), 'seq': seq}, None)

    # The inbox router on the run's conversation.
    router = Router(ConversationStore(client, runtime_world.TABLE), deliver=deliver)
    cache, commit = fixture_repository(world_dir, dict(case.files))
    boto3.resource('dynamodb', region_name='us-east-1').Table(bug_hunt.AGGREGATES).put_item(
        Item={**ai_mode_key(bug_hunt.STARTER), 'mode': MODE_AI_DRIVEN})
    host = Host(cache, commit, world_dir / 'host', changed=(case.source,) if review else ())
    records = RunRecords(client, runtime_world.TABLE, workspace)
    people = boto3.resource('dynamodb', region_name='us-east-1').Table(bug_hunt.AGGREGATES)
    broker = Broker(Connector(host=host, bundles=WorkspacePatches(workspace, host.file_at),
                              runs=bug_hunt.Attested(records), ledger=records, dial=WaysOfWorking(people),
                              writes=WriteClaims(client, runtime_world.TABLE)))
    world = bug_hunt.BugHunt(api, launcher, boto3.client('s3', region_name='us-east-1'), world_dir, cache, commit,
                             host, FunctionUrl(runtime_world.BROKER_URL, broker, AgentSessions(RUN)))
    return LocalRun(world, host, case, flow, patched, out, issue, events, router)


def _understand(run: LocalRun) -> None:
    """(7.608.00 E1) The Feature's understander reads the code the task is about and says what it found."""
    case = run.case
    errors = run.coordinate([[use('read_flow')], *_post('understander', 'understand', 'task-1', 'Understand the task',
                                                        language=case.language)],
                            ('understander-2', lambda: run.agent('understander-2', [
                                [use('list_files', path='')], [use('read_file', path=case.source)],
                                _finish(f'the change is in {case.source}; its acceptance tests are the case\'s')])))
    if errors:
        raise FakeRunError(f'the understander was refused: {errors}')
    run.step_done('understand')


def _feature_plan(run: LocalRun) -> None:
    """The coordinator plans the Feature itself (write_plan, then its own step done): the case's task as its
    requirement, one builder task for it."""
    case = run.case
    task = {**_planned(case), 'role': 'builder', 'title': str(case.record['title'])[:180],
            'acceptance_test': ' '.join(case.record['check']['argv']), 'out_of_bounds': 'the acceptance tests'}
    run.coordinate([[use('read_flow')],
                    [use('write_plan', requirements=[{'id': 'R1', 'text': str(case.record['title'])[:200]}],
                         tasks=[task])],
                    [use('complete_step', step='plan')]])
    run.step_done('plan')


#: A plan as ``read_plan`` serves it, by its key's agent and its file (the DATA block's label and what follows it).
_PLAN_SERVED: Final = re.compile(r'^<<<DATA plan:(\S+) ', re.MULTILINE)
#: ``node --test``'s count of passed tests, as either of its default reporters prints it: TAP's ``# pass 5`` or spec's
#: ``pass 5`` after the information sign (U+2139). Which one a run gets off a terminal depends on the Node its PATH
#: finds (spec on the 26.13.1 .nvmrc pins), so the line is read either way.
NODE_PASSED: Final = re.compile('(?:#|\N{INFORMATION SOURCE}) pass \\d')


def _build(run: LocalRun) -> None:
    """The approved plan's builder task, posted by the coordinator once read_plan served it the approved plan: the
    builder writes the known change and runs the case's acceptance tests for real; then the commit reviewer
    approves the patch."""
    case = run.case
    errors = run.coordinate(
        [[use('read_plan')], *_post('builder', 'board', 'task-3', str(case.record['title'])[:180],
                                    language=case.language)],
        ('builder-4', lambda: run.agent('builder-4', [
            [use('read_file', path=case.source)],
            *[[use('write_file', path=path, text=text)] for path, text in case.fixed.items()],
            [use('run', argv=case.check)], [use('submit_work', summary='the change, its acceptance tests passing')],
            _finish(f'built {case.source}; the acceptance tests pass')])))
    if errors:
        raise FakeRunError(f'the builder was refused: {errors}')
    served = [match for text in run.said[:1] for match in _PLAN_SERVED.findall(text)]
    run.out(f'    the coordinator read the approved plan, {served[0] if served else "none"}\'s, and posted its task')
    said = _said(run, 'builder-4').splitlines()
    ran = [line for line in said if line.startswith('exit code ')][:1] + [line for line in said
                                                                          if NODE_PASSED.search(line)][:1]
    session = handler._supervisor().sessions.get(RUN, 'builder-4')
    run.out(f'    the builder ran {" ".join(case.check)} in the {session.language if session else "(no)"} image: '
            f'{"; ".join(ran) or "(no output)"}'[:300])
    errors = run.coordinate(_post('commit-reviewer', 'board', 'task-4', 'Review the change', language=case.language,
                                  patch=_patch(run, 'builder')),
                            ('commit-reviewer-5', lambda: run.agent('commit-reviewer-5', [
                                [use('read_patch', page=1)], [use('read_file', path=case.source)],
                                [use('write_review', verdict='approve',
                                     reasons=['the change meets the task, and the acceptance tests pass'])],
                                _finish('approved: no blocking finding')])))
    if errors:
        raise FakeRunError(f'the commit reviewer was refused: {errors}')
    run.coordinate([[use('complete_step', step='board')]])
    run.step_done('board')


def _stopped_gate(run: LocalRun) -> None:
    """The gate on the builder's patch: its packs plan no check for the repository, so run_gate itself stops
    (``nothing_checked``), its record says STOPPED with the harness's own reason, and the run goes to a person."""
    # (the record's reason: the harness's own)
    _, errors = _run_gate(run, 'builder', {'verdict': 'STOPPED'},
                          'the gate stopped: no pack planned a check for the repository', language=run.case.language)
    # (run_gate answers an error result when nothing passed: here exactly one, the gate's own stop)
    stops = [error for error in errors if f'"stop_reason": "{packs.NOTHING_STOP}"' in error]
    if len(stops) != 1 or len(errors) != 1:
        raise FakeRunError(f'the gate runner was refused, or its gate did not stop by itself: {errors}')
    [record] = [json.loads(body) for _, key, body in run.objects('gate-runner') if key.endswith('/record.json')]
    run.out(f'    the gate record: {record["verdict"]} ({record.get("stop_reason")}: '
            f'{packs.STOPS.get(str(record.get("stop_reason")), "")}); packs {record.get("packs") or "none"}')
    run.step_done('gate')


def _local_run(flow: Mapping[str, Any], repo: Path, play: Callable[[LocalRun], str], *, out: Out,
               issue: int | None, load: Callable[[Path], Case] = load_case, review: bool = False) -> int:
    """The compiled ``flow`` on ``repo`` (an eval case's fixture), on scripted models, its steps as ``play`` acts them
    (its coordinator's last words); then the flow where it ended, the learn line and the result. 0 when it reached
    its pull request with every blocking assertion passed, 1 otherwise (a flow that ends with no pull request, as the PR
    review's, by its end and every blocking assertion passed). ``load``: how the case is read (a fix's or a review's)."""
    case = load(repo)
    out(f'local run of {flow["template_id"]} v{flow["version"]} on {case.directory.name} (scripted models acting out '
        'its known answer; each agent runs its role\'s bundled template, as the runtime resolves it)')
    with tempfile.TemporaryDirectory() as scratch, _wired(Path(scratch)) as patched:
        (Path(scratch) / 'home').mkdir()
        run = _start(Path(scratch) / 'world', case, flow, patched, out, issue, review=review)
        run.coordinate([[use('read_flow')], _finish(play(run))])
        plan = run.plan()
        statuses = bug_hunt.statuses(plan)
        run.out(f'flow: {", ".join(f"{step} {state}" for step, state in statuses.items())}'
                + (f'; at a person at {plan["at"]}: {plan.get("reason")}'
                   if plan.get('at') and plan.get('outcome') != 'finished' else ''))
        learn = flow_settings(flow['definition'])['learn']
        out(f'learn: {"on" if learn.get("enabled") else "off"} (the built-in Learn step runs at a run\'s end in the '
            'runtime; the local run does not run it)')
        blocked = [f'{step}: {result.check}' for step, results in run.results.items() for result in results
                   if result.blocks]
        end = 'pr' if 'pr' in statuses else 'end'   # (a flow's end: its pull request, else its end step)
        reached = statuses.get(end) == 'done'
    goal = 'pull request' if end == 'pr' else 'end'
    out(f'result: {"reached" if reached else "did not reach"} its {goal}; '
        + (f'{len(blocked)} blocking assertion(s) failed: {", ".join(blocked)}' if blocked else
           'every blocking assertion passed'))
    return 0 if reached and not blocked else 1


def run_feature(flow: Mapping[str, Any], repo: Path, *, out: Out = print, issue: int | None = None) -> int:
    """(7.608.00 E1) The compiled Feature flow on ``repo``: the understander, the coordinator's plan, its plan check,
    the builder and the commit reviewer on the board, then the gate. A gate that stops (no pack for the repository)
    takes the run to a person, as a real run would."""

    def play(run: LocalRun) -> str:
        _understand(run)
        _feature_plan(run)
        _check(run, 'coordinator', 'the requirement has its task, with the acceptance tests')
        _build(run)
        _stopped_gate(run)
        return 'the flow stopped at a person'

    return _local_run(flow, repo, play, out=out, issue=issue)


def _review_findings(check: bench_cases.ReviewCheck) -> list[dict[str, Any]]:
    """The scripted reviewer's findings: the case's known ones (its expected findings), each on its range's first
    line, as a fix's case acts out its known fix."""
    return [{'file': want.file, 'line': want.first_line, 'severity': 'blocking', 'rule': want.rule,
             'title': f'{want.rule} at {want.file}:{want.first_line}',
             'evidence': f'{want.file}:{want.first_line} reads as a {want.rule}'} for want in check.findings]


def _remember(statements: Sequence[str]) -> None:
    """(8.00.00) The connection's approved repository memories, as an administrator writes them (approved at once):
    what a flow's memory read recalls."""
    if not statements:
        return
    admin = Actor('admin-sub-1', 'person', admin=True)
    store = AgentMemoryStore(boto3.client('dynamodb', region_name='us-east-1'), runtime_world.TABLE,
                             is_user=lambda user: user == admin.id)
    for statement in statements:
        store.write_agent_memory('default', Scope('repository', 'conn-1'),
                                 MemoryInput(subject='pagination', kind='convention', statement=statement,
                                             provenance=Provenance(person=admin.id)), by=admin, review_texts=())


def _memory_steps(run: LocalRun) -> None:
    """(8.00.00) What each memory or learning loop step the platform ran recorded, as its ``done`` row says."""
    for found in run.world.api.flows.record.rows('default', RUN):
        record = decode(str(found.get(MEMORY_ATTRIBUTE, {}).get('S', '')))
        if record is not None:
            ids = ', '.join(item.memory_id for item in record.agent) or 'none'
            run.out(f'    the {found["step"]["S"]} step: {record.summary()} (agent memories: {ids})')


def run_pr_review(flow: Mapping[str, Any], repo: Path, *, out: Out = print, issue: int | None = None,
                  remember: Sequence[str] = ()) -> int:
    """(7.608.00 E2; 8.00.00) The compiled PR review flow on ``repo`` (a review eval case's fixture), started on its
    pull request (``REVIEWED``, whose changed file is the case's): the coordinator counts the changed files' pages and
    records them (``pr_files/1``), the PR reviewer of that group reads it and writes the case's known findings, the
    reduce is done, and the comment step's PR reviewer comments on the pull request the run reviews (the harness names
    it; the broker holds it to the run's record). (8.00.00) A flow stored from 7.47.00 starts with its memory step,
    which the platform runs as the coordinator first reads the flow: ``remember``, the repository's approved memories
    it recalls for the steps after it."""
    if issue is not None:
        raise FakeRunError('a PR review run is its pull request\'s: it names no issue (leave --issue out)')

    def play(run: LocalRun) -> str:
        case = run.case
        check = case.review
        if check is None:   # (load_review_case always reads one)
            raise FakeRunError('a PR review run needs a review case')
        _remember(remember)
        run.coordinate([[use('read_flow')], [use('read_pull_request_files', page=1)],
                        [use('fan_out', step='map', shards=['pr_files/1'])]])
        _memory_steps(run)
        run.step_done('map')
        errors = run.coordinate(
            [[use('read_flow')], *_post('pr-reviewer', 'review', 'task-1', 'Review each group of files',
                                        language=case.language, shard='pr_files/1')],
            ('pr-reviewer-2', lambda: run.agent('pr-reviewer-2', [
                [use('read_pull_request_files')], [use('read_file', path=case.source)],
                [use('write_findings', package='.', shard='review', findings=_review_findings(check))],
                [use('write_review', verdict='request_changes',
                     reasons=['an off-by-one twice and a unit mismatch in export_pages.py'])],
                _finish('three findings written on pr_files/1')])))
        if errors:
            raise FakeRunError(f'the PR reviewer of pr_files/1 was refused: {errors}')
        recorded = [ReportedFinding(str(row['file']), int(row['line']), str(row['rule']))
                    for row in run.recorded().findings if row.get('by') == 'pr-reviewer']
        passed, said = score_review(check, recorded)
        # (the findings are the case's known ones, so this pins their round trip through the record, judged by the
        # benchmark's own rule: never a measure of a review)
        run.out(f'    the recorded findings, by the benchmark\'s rule: {"pass" if passed else "FAIL"} ({said})')
        run.step_done('review')
        errors = run.coordinate(
            [[use('read_flow')], *_post('pr-reviewer', 'comment', 'task-2', 'Leave the review comments',
                                        language=case.language)],
            # (its skill's steps: the blocking findings its comment leads with are its own too, so its
            # request_changes names them, review_tools.py ``_judged``)
            ('pr-reviewer-3', lambda: run.agent('pr-reviewer-3', [
                [use('read_file', path=case.source)],
                [use('write_findings', package='.', shard='comment', findings=_review_findings(check))],
                [use('post_comment', body='Three problems in export_pages.py: see the findings.')],
                [use('write_review', verdict='request_changes',
                     reasons=['an off-by-one twice and a unit mismatch in export_pages.py'])],
                _finish('the review comment is on the pull request')])))
        if errors:
            raise FakeRunError(f'the PR reviewer\'s comment was refused: {errors}')
        posted = ', '.join(f'{comment["on"]} #{comment["number"]}' for comment in run.host.comments)
        run.out(f'    the PR reviewer\'s comment: on {posted or "nothing"}')
        if remember:   # (8.00.00: what the memory step recalled, in the comment step's agent's brief)
            asked = json.dumps(run.world.models['pr-reviewer-3'].requests)
            held = all(statement.rstrip('.') in asked for statement in remember)
            run.out(f'    the PR reviewer\'s brief holds the recalled memory: {"yes" if held else "no"}')
        run.step_done('comment')
        return 'the flow reached its end'

    return _local_run(flow, repo, play, out=out, issue=None, load=load_review_case, review=True)


def run_flow(flow: Mapping[str, Any], repo: Path, *, out: Out = print, issue: int | None = None,
             unreadable_review: bool = False) -> int:
    """The compiled Bug hunt and fix ``flow`` on ``repo`` (an eval case's fixture), end to end on scripted models.
    ``unreadable_review`` (7.54.00, a test's): the commit reviewer's patch cannot be read, so the run stops at the
    board, at a person."""

    def play(run: LocalRun) -> str:
        _hunt(run)
        _check(run)
        if unreadable_review:
            _unreadable_review(run)
            return 'the flow stopped at a person'
        _board(run)
        _deliver(run, _gate(run))
        return 'the flow reached its pull request'

    return _local_run(flow, repo, play, out=out, issue=issue)


#: (7.608.00 E1, E2) Each scripted flow's run, by its template id: what the runner calls (runner.FAKE_FLOWS names
#: the same flows, without importing this module until it is asked for a fake run).
RUNS: Final[Mapping[str, Callable[..., int]]] = {'bug-hunt-and-fix': run_flow, 'feature': run_feature,
                                                 'pr-review': run_pr_review}
