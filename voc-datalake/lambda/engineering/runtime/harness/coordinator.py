"""The run coordinator's own tools: read the board, post a task, launch its agent, read the knowledge pack, (7.51.00)
relay a person's steering to an agent or a role (``relay_steering``) or make it the run's direction
(``set_direction``: a new create-only version every agent reads at its next turn), and (7.54.00) wait for its agents
(``wait_for_agents``: ``waiting.py``, which also holds the rule its ``finish`` keeps).

The coordinator plans; it changes no code. What it posts and launches goes through the board (``ports.Planner``),
which checks the caller's identity and role as for every agent, and runs on the caller's run's connection and
commit, which the board takes from that run: neither the model nor anything in the session names them. Everything the board or the knowledge pack returns is fenced
as data (``tools.as_data``): a task's title or a pack's text is never an instruction.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Final

from engineering.connectors.identity import AGENT_ROLES
from engineering.runtime.checkout import check_sparse_path
from engineering.runtime.harness.board_client import BoardRefused
from engineering.runtime.harness.waiting import MAX_WAIT_SECONDS, TOOL, wait_for_agents
from engineering.runtime.interface import MAX_TASK_PATHS, check_id
from engineering.runtime.outputs import PATCH_ROLES, PULL_REQUEST_FILES_PAGE, is_submitted_patch

#: What tools.py hands in (its ToolSpec and ToolResult classes, its AgentContext): taken as arguments, never
#: imported, so this module and tools.py, which imports it, do not import each other.
Built = Any
#: What builds one tool's spec (tools.py's ToolSpec, handed in).
SpecMaker = Callable[..., Built]
#: The roles that may have each tool, by the tool's name (role_tools.ROLE_TOOLS, handed in).
RoleGrants = Mapping[str, frozenset[str]]

#: The roles a task may be for: every agent role but the planners themselves.
TASK_ROLES: Final = frozenset(AGENT_ROLES - {'coordinator', 'coach'})
MAX_TITLE: Final = 200
MAX_INSTRUCTIONS: Final = 8_000
#: The image languages (lambda/engineering/runtime/egress.py REGISTRY_HOSTS; the launch checks it again).
LANGUAGES: Final = frozenset({'java', 'node', 'python', 'rust'})
#: The role whose task must name a submitted patch (7.54.00): the commit reviewer's whole job is one.
REVIEWS_A_PATCH: Final = 'commit-reviewer'


#: A step id of the run's flow (shared/workflow_schema.py: at most 64 characters); a map's shard is a repository path.
MAX_STEP: Final = 64
#: The most shards a map lists (shared/workflow_engineering.py MAX_SHARD_CAP; the board holds the map's own cap).
MAX_SHARDS: Final = 200
#: A relayed instruction at most (a bus summary's bytes, bus/schema.py), and the run's direction (board/directions.py).
MAX_STEER_BYTES: Final = 1024
MAX_DIRECTION: Final = 2_000
#: An agent of the run, as the board numbers it (``<role>-<n>``).
_AGENT: Final = re.compile(r'(?P<role>[a-z][a-z-]*[a-z])-(?P<n>[1-9][0-9]{0,2})\Z')


def specs(tool_spec: Callable[..., Built]) -> tuple[Built, ...]:
    text = {'type': 'string'}
    paths = {'type': 'array', 'items': {'type': 'string'},
             'description': f'Repository paths (relative, no ".."), at most {MAX_TASK_PATHS}.'}
    role = {'type': 'string', 'enum': sorted(TASK_ROLES)}
    step = {'type': 'string', 'description': 'The id of a ready step of the run\'s flow (read_flow).'}
    return (
        tool_spec('read_board', 'The run\'s tasks on the board: each one\'s id, role, title, state, attempt, step, '
                  'agent (who works on it: none for a task no agent was launched for at its attempt) and outputs (a '
                  'fixer\'s or builder\'s submitted patch among them).', {}),
        tool_spec('read_flow', 'The run\'s flow: every step\'s status, and the ready ones with their roles, settings '
                  'and what to do at them. The only steps you may work on.', {}),
        tool_spec('post_task', 'Post one task for one role of a ready step, with instructions a person could follow.',
                  {'role': role, 'title': text, 'instructions': text, 'paths': paths, 'step': step,
                   'shard': {'type': 'string', 'description': 'For a step after a map: the shard the task works on.'},
                   'patch': {'type': 'string', 'description': 'For a commit reviewer\'s (required), a PR '
                             'reviewer\'s, a gate runner\'s, a final go\'s or the committer\'s task: the key of the '
                             'patch a fixer or builder submitted (read_board lists it among that task\'s outputs), the '
                             'one it reviews, judges or pushes.'}},
                  ('role', 'title', 'instructions')),
        tool_spec('launch_agent', 'Launch one agent for a task you posted, in the run\'s repository at its commit.',
                  {'task_id': text, 'role': role, 'language': {'type': 'string', 'enum': sorted(LANGUAGES)},
                   'paths': paths}, ('task_id', 'role', 'language')),
        tool_spec('complete_step', 'Record a step you did yourself (an agent step of your own role) or close a board '
                  'once everything on it is done.', {'step': step}, ('step',)),
        tool_spec('fan_out', 'Record a map step\'s shards, at most its shard_cap, each once, by the shard_by its '
                  'settings name in read_flow: by packages, the repository\'s packages, as paths; by history, '
                  'pr_pages or pr_files, its pages from 1: history/<n>, the default branch\'s commits '
                  '(read_history_page), pr_pages/<n>, the repository\'s pull requests (read_pull_requests), or '
                  'pr_files/<n>, the changed files of the pull request the run reviews, '
                  f'{PULL_REQUEST_FILES_PAGE} a page (read_pull_request_files); page 1 of that tool says how many '
                  'there are.',
                  {'step': step, 'shards': {**paths, 'description': 'Repository paths or pages, each once.'}},
                  ('step', 'shards')),
        tool_spec('read_knowledge', 'The repository\'s knowledge pack (its root\'s): conventions, build and test '
                  'commands, the parts that matter.', {}),
        tool_spec('relay_steering', 'Relay a person\'s instruction (a STEERING block you were given) to the agent it '
                  'concerns, or to every agent of a role, in their own words where they need it. It reaches them at '
                  'their next turn, below the platform rules.',
                  {'to': {'type': 'string', 'description': 'An agent of the run (read_board: launched agents, as '
                          '<role>-<n>) or a role.'},
                   'text': {'type': 'string', 'description': f'The instruction, at most {MAX_STEER_BYTES} bytes.'}},
                  ('to', 'text')),
        tool_spec('set_direction', 'Set the run\'s direction from a person\'s instructions: one short text every '
                  'agent of the run reads at its next turn and each new session, replacing the one before.',
                  {'text': {'type': 'string', 'description': f'The direction, at most {MAX_DIRECTION} characters.'}},
                  ('text',)),
        tool_spec(TOOL, 'Wait while the agents you launched work. It returns at the first news (a task '
                  'done or failed, an agent that stopped, a question, a person\'s steering), or after '
                  f'{MAX_WAIT_SECONDS // 60} minutes with none; then read the flow and the board again.', {}),
    )


def bounded(arguments: Mapping[str, Any], name: str, limit: int) -> str:
    """``arguments[name]`` as stripped text of 1-``limit`` characters (the model's JSON may send a number)."""
    value = str(arguments.get(name) or '').strip()
    if not 0 < len(value) <= limit:
        raise ValueError(f'{name} is text of 1-{limit} characters')
    return value


def _role(arguments: Mapping[str, Any]) -> str:
    role = arguments.get('role')
    if role not in TASK_ROLES:
        raise ValueError(f'role is one of {sorted(TASK_ROLES)}')
    return str(role)


def task_paths(arguments: Mapping[str, Any]) -> tuple[str, ...]:
    """Repository paths as the checkout takes them (``checkout.check_sparse_path``: relative, no ``..``, no glob)."""
    raw = arguments.get('paths', [])
    if not isinstance(raw, list) or len(raw) > MAX_TASK_PATHS or not all(isinstance(path, str) for path in raw):
        raise ValueError(f'paths are at most {MAX_TASK_PATHS} repository paths')
    return tuple(check_sparse_path(path) for path in raw)


def optional(arguments: Mapping[str, Any], name: str, limit: int) -> str:
    """``arguments[name]`` as stripped text of at most ``limit`` characters, '' when left out."""
    value = arguments.get(name)
    return '' if value in (None, '') else bounded(arguments, name, limit)


def listed(arguments: Mapping[str, Any], name: str, limit: int, kind: type, what: str) -> list[Any]:
    """``arguments[name]`` as a list of 1-``limit`` items of ``kind`` (``what``: how a refusal names them)."""
    raw = arguments.get(name)
    if not isinstance(raw, list) or not 0 < len(raw) <= limit or not all(isinstance(item, kind) for item in raw):
        raise ValueError(f'{name} are 1-{limit} {what}')
    return raw


def run_keys(context: Built, prefix: str, limit: int) -> list[tuple[str, str]]:
    """The run's keys under ``prefix`` (an agent's role lists its run's prefix only), with their times, at most
    ``limit``: the listing the gate's and the plan's readers find their records by."""
    found: list[tuple[str, str]] = []
    token: str | None = None
    while len(found) < limit:
        page = context.store.list(prefix, token)
        found += [(str(item['Key']), str(item.get('LastModified', ''))) for item in page.get('Contents', [])]
        token = page.get('NextContinuationToken')
        if not token:
            break
    return found[:limit]


#: The pages of a folder's delimited listing read (S3's 1,000 a page): a run's agents' folders (the board numbers at
#: most 999 agents a run), or an agent's package folders at a commit (gate_tools' ``MAX_PACKAGES`` caps those apart).
MAX_FOLDER_PAGES: Final = 2


def folders_under(context: Built, prefix: str, name: re.Pattern[str]) -> list[str] | None:
    """The folders right under ``prefix`` (``<prefix><folder>/``) whose name ``name`` matches (its trailing '/'
    included), from the listing delimited at '/' (S3's ``CommonPrefixes``), every page; None past
    ``MAX_FOLDER_PAGES`` pages, never a part of them read as the whole."""
    folders: list[str] = []
    token: str | None = None
    for _page in range(MAX_FOLDER_PAGES):
        page = context.store.list(prefix, token, '/')
        folders += [folder for item in page.get('CommonPrefixes', [])
                    if (folder := str(item.get('Prefix', ''))).startswith(prefix)
                    and name.fullmatch(folder[len(prefix):])]
        token = page.get('NextContinuationToken')
        if not token:
            return folders
    return None


def keys_under(context: Built, prefixes: Sequence[str], cap: int) -> list[tuple[str, str]] | None:
    """Every key under each of ``prefixes``, each listed to its last page, with its time; None past ``cap`` keys
    together, never a part of them read as the whole."""
    found: list[tuple[str, str]] = []
    for prefix in prefixes:
        found += run_keys(context, prefix, cap + 1 - len(found))
        if len(found) > cap:
            return None
    return found


def _shards(arguments: Mapping[str, Any]) -> tuple[str, ...]:
    return tuple(check_sparse_path(path) for path in listed(arguments, 'shards', MAX_SHARDS, str, 'repository paths'))


Tool = Callable[[Mapping[str, Any]], Built]
#: role_tools' create-only output write, recorded on the task: ``(key, body, what) -> result``.
Record = Callable[[str, bytes, str], Built]


def offered(all_specs: Sequence[Built], role: str, roles: RoleGrants) -> tuple[Built, ...]:
    """The specs of ``all_specs`` that ``role`` may have (``roles``: role_tools.ROLE_TOOLS)."""
    return tuple(spec for spec in all_specs if role in roles[spec.name])


def post_for(context: Built, result: Callable[..., Built], arguments: Mapping[str, Any], role: str,
             shard: str = '', patch: str = '') -> Built:
    """Post one task for ``role`` on the board (its title, instructions, paths and step from ``arguments``)."""
    task_id = context.planner.post(run_id=context.run_id, role=role, title=bounded(arguments, 'title', MAX_TITLE),
                                   instructions=bounded(arguments, 'instructions', MAX_INSTRUCTIONS),
                                   paths=task_paths(arguments), step=optional(arguments, 'step', MAX_STEP),
                                   shard=shard, patch=patch)
    context.progress(f'posted task {task_id}')
    return result(json.dumps({'task_id': task_id}))


def _flow_tools(context: Built, result: Callable[..., Built], as_data: Callable[[str, str], str]) -> dict[str, Tool]:
    """The tools that follow the run's flow: its plan read, and the steps the coordinator does itself recorded."""

    def read_flow(_arguments: Mapping[str, Any]) -> Built:
        plan = context.planner.flow(run_id=context.run_id)
        if plan is None:
            return result('this run follows no flow: plan the work from the run\'s goal')
        # (the flow's titles and instructions are a person's text: data, like the board's)
        return result(as_data('flow', json.dumps(plan)))

    def complete_step(arguments: Mapping[str, Any]) -> Built:
        step = bounded(arguments, 'step', MAX_STEP)
        answer = context.planner.record_step(run_id=context.run_id, step=step, action='complete')
        context.progress(f'completed step {step}')
        return result(as_data('flow', json.dumps(answer.get('flow'))))

    def fan_out(arguments: Mapping[str, Any]) -> Built:
        step, shards = bounded(arguments, 'step', MAX_STEP), _shards(arguments)
        answer = context.planner.record_step(run_id=context.run_id, step=step, action='fan_out', shards=shards)
        # (the fan-out fix) the board adds the packages the connection already has a pack for: say which, so the
        # coordinator posts their tasks too
        raw = answer.get('added')
        added = [path for path in raw if isinstance(path, str)] if isinstance(raw, list) else []
        context.progress(f'listed {len(shards)} shards for step {step}'
                         + (f', and the board added {len(added)} with a pack already' if added else ''))
        flow = as_data('flow', json.dumps(answer.get('flow')))
        if not added:
            return result(flow)
        return result(as_data('added', json.dumps(added)) + '\nThe board added these packages, which already have '
                      'knowledge packs, to the map: post a task for each of them too.\n' + flow)

    return {'read_flow': read_flow, 'complete_step': complete_step, 'fan_out': fan_out}


def steered(raw: object) -> tuple[str, str]:
    """Whom ``relay_steering`` names: ``('role', <role>)`` for a role a task may be for, ``('agent', <id>)`` for one
    of its agents (``<role>-<n>``); ``ValueError`` for anyone else (the coordinator itself, a person, the run)."""
    to = str(raw or '').strip()
    if to in TASK_ROLES:
        return 'role', to
    match = _AGENT.fullmatch(to)
    if match is None or match['role'] not in TASK_ROLES:
        raise ValueError(f'to is an agent of the run (<role>-<n>) or one of the roles {sorted(TASK_ROLES)}')
    return 'agent', to


def _steering_tools(context: Built, result: Callable[..., Built]) -> dict[str, Tool]:
    """The coordinator's steering (7.51.00): a person's instruction relayed, or made the run's direction."""

    def relay_steering(arguments: Mapping[str, Any]) -> Built:
        kind, to = steered(arguments.get('to'))
        text = bounded(arguments, 'text', MAX_STEER_BYTES)
        if len(text.encode('utf-8')) > MAX_STEER_BYTES:
            raise ValueError(f'text is at most {MAX_STEER_BYTES} bytes')
        event = context.planner.steer(run_id=context.run_id, to_kind=kind, to_id=to, text=text)
        context.progress(f'relayed steering to {to}')
        return result(json.dumps({'to': {'kind': kind, 'id': to}, 'event_id': event}))

    def set_direction(arguments: Mapping[str, Any]) -> Built:
        version = context.planner.set_direction(run_id=context.run_id, text=bounded(arguments, 'text', MAX_DIRECTION))
        context.progress(f'set the run\'s direction (v{version})')
        return result(json.dumps({'direction': version}))

    return {'relay_steering': relay_steering, 'set_direction': set_direction}


def handlers(context: Built, result: Callable[..., Built],
             as_data: Callable[[str, str], str]) -> dict[str, Callable[[Mapping[str, Any]], Built]]:
    """The coordinator's tools, on ``context``'s planner and knowledge reader."""

    def read_board(_arguments: Mapping[str, Any]) -> Built:
        tasks = [{'task_id': task.task_id, 'role': task.role, 'title': task.title, 'state': task.state,
                  'attempt': task.attempt, 'step': task.step or None, 'agent': task.agent or None,
                  'outputs': list(task.result_keys)}
                 for task in context.planner.tasks(run_id=context.run_id)]
        return result(as_data('board', json.dumps(tasks)))

    def post_task(arguments: Mapping[str, Any]) -> Built:
        role, shard, patch = _role(arguments), optional(arguments, 'shard', 512), optional(arguments, 'patch', 512)
        if patch and (role not in PATCH_ROLES or not is_submitted_patch(patch, context.run_id, context.commit)):
            raise ValueError(f'patch is for a task of {", ".join(sorted(PATCH_ROLES))} only: the key of a patch a '
                             'fixer or builder of this run submitted (read_board lists it among its outputs)')
        if role == REVIEWS_A_PATCH and not patch:
            # (7.54.00: a commit reviewer reviews one submitted patch, which its harness reads and applies for it; a
            # task naming it only in its text left the first live run's reviewer reading the unchanged files)
            raise ValueError('a commit reviewer\'s task names the patch it reviews: patch is the key of the patch a '
                             'fixer or builder submitted (read_board lists it among that task\'s outputs)')
        return post_for(context, result, arguments, role, check_sparse_path(shard) if shard else '', patch)

    def launch_agent(arguments: Mapping[str, Any]) -> Built:
        language = arguments.get('language')
        if language not in LANGUAGES:
            raise ValueError(f'language is one of {sorted(LANGUAGES)}')
        task_id = check_id('task_id', str(arguments.get('task_id', '')))
        agent = context.planner.launch(run_id=context.run_id, task_id=task_id, role=_role(arguments),
                                       language=str(language), paths=task_paths(arguments))
        context.progress(f'launched {agent} for task {task_id}')
        return result(json.dumps({'agent_id': agent, 'task_id': task_id}))

    def read_knowledge(_arguments: Mapping[str, Any]) -> Built:
        # The root's pack: the coordinator's task (the run's coordinate task) has no paths of its own.
        parts = context.knowledge.read(run_id=context.run_id, task_id=context.task_id, package='')
        if not parts:
            return result('no approved knowledge pack for the repository yet')
        return result('\n'.join(as_data(f'knowledge:{n}', part) for n, part in enumerate(parts, 1)))

    tools = {'read_board': read_board, 'post_task': post_task, 'launch_agent': launch_agent,
             'read_knowledge': read_knowledge, **_flow_tools(context, result, as_data),
             **_steering_tools(context, result),
             TOOL: lambda _arguments: wait_for_agents(context, result)}
    return {name: answered(tool, result) for name, tool in tools.items()}


def answered(tool: Tool, result: Callable[..., Built]) -> Tool:
    """The board's refusal (a 4xx: no skill for the role yet, a cap, a path not the task's) is a result the model
    reads; a 5xx is raised (a crash the supervisor continues)."""
    def call(arguments: Mapping[str, Any]) -> Built:
        try:
            return tool(arguments)
        except BoardRefused as refused:
            if refused.status >= 500:
                raise
            return result(f'the board refused: {refused}', error=True)
    return call
