"""The platform's tools for kiro-cli: a Model Context Protocol server on stdin/stdout.

kiro-cli starts this server itself (the Kiro adapter, ``kiro.py``, hands it the platform's own server config and no
other, ``TOOL_SERVER``), with none of Kiro's own tools offered, so these are the only tools it has. Messages are
JSON-RPC 2.0, one per line: ``initialize``, ``tools/list``, ``tools/call``, ``ping``; notifications get no answer.
What ``finish`` and ``save_checkpoint`` return is handed back to the harness through ``SessionFiles`` in the
agent's home (kiro-cli is the harness's child; the server is kiro-cli's), and the harness takes it into the session
with ``sync_notes`` (and ``crash_checkpoint`` before a crash is raised).

The harness reads the inbox and leaves its messages here in batches, which reach the model with the next tool result;
the run coordinator's ``wait_for_agents`` (7.54.00) takes them while it waits (``waiter``), and a wake the Kiro
adapter leaves when it sends a person's steering as a prompt ends that wait too. A pause is the harness's: it ends
this server with kiro-cli.

8.00.00: the CLI adapter (``cli.py``, a coding-agent CLI in its headless mode, which no image ever installed) was
removed; this server, its ``TOOL_SERVER`` and the harness's read of what it recorded are the Kiro adapter's.
"""
from __future__ import annotations

import contextlib
import json
import os
import secrets
import time
from collections.abc import Mapping
from typing import IO, Any, Final

from engineering.runtime.harness.gate_tools import reads_state, take_reads
from engineering.runtime.harness.interface import AgentSession
from engineering.runtime.harness.ports import InboxMessage
from engineering.runtime.harness.review_tools import WRITE_TOOLS
from engineering.runtime.harness.tools import AgentContext, ToolBox, ToolResult
from engineering.runtime.harness.waiting import News, Waiter
from engineering.runtime.unit_runner import PYTHON

PROTOCOL_VERSION: Final = '2025-06-18'
SERVER_NAME: Final = 'voc'
#: The harness's own tool server, as kiro-cli starts it (the image's copy of this package; ``-I``: isolated).
TOOL_SERVER: Final = (PYTHON, '-I', '/opt/voc/harness.py', 'tool-server')
_METHOD_NOT_FOUND: Final = -32601
_INVALID: Final = -32602
_INTERNAL: Final = -32603


#: A wake marker's name: ``wake-<time_ns, 20 digits>-<8 hex>.json``.
WAKE: Final = 'wake-'


def _left_at(name: str) -> int:
    """When a wake marker was left (its name's ``time_ns``); 0 for a name off its shape, never newer than a wait."""
    stamp = name[len(WAKE):len(WAKE) + 20]
    return int(stamp) if stamp.isdigit() else 0


class SessionFiles:
    """What the tool server tells the harness: the agent's last checkpoint notes, and its finish."""

    def __init__(self, directory: str) -> None:
        self.directory = directory
        #: When the tool call being answered began (``time.time_ns``; 0 before any): a ``wait_for_agents``'s start,
        #: before which a wake ends nothing (``woken``).
        self.call_started = 0

    def _path(self, name: str) -> str:
        return os.path.join(self.directory, f'{name}.json')

    def write(self, name: str, value: Mapping[str, Any]) -> None:
        os.makedirs(self.directory, mode=0o700, exist_ok=True)
        staged = self._path(f'.{name}-{os.getpid()}')
        with open(staged, 'w') as stream:
            json.dump(dict(value), stream)
        os.replace(staged, self._path(name))

    def read(self, name: str) -> dict[str, Any] | None:
        try:
            with open(self._path(name)) as stream:
                value = json.load(stream)
        except (OSError, ValueError):
            return None
        return value if isinstance(value, dict) else None

    def post(self, messages: list[dict[str, str]]) -> str:
        """Leave inbox messages for the agent: one file per batch, never rewritten (nothing lost to a race); its
        name."""
        name = f'messages-{time.time_ns():020d}-{secrets.token_hex(4)}'
        self.write(name, {'messages': messages})
        return name

    def waiting(self, name: str) -> bool:
        """Whether the batch ``name`` is still there, not yet taken by the tool server."""
        return os.path.exists(self._path(name))

    def wake(self) -> None:
        """End a ``wait_for_agents`` under way (7.54.00: the Kiro adapter, which sends steering as a prompt, never as a
        batch): one marker file, never rewritten, named with when it was left."""
        self.write(f'{WAKE}{time.time_ns():020d}-{secrets.token_hex(4)}', {})

    def woken(self, since: int = 0) -> bool:
        """Whether a wake was left at ``since`` (``time.time_ns``: the wait's start) or later; each marker is taken
        once, and an older one is taken unread. The adapter leaves one with every steering prompt, waiting or not: one
        left outside a wait (its steering already in the conversation) never ends the next wait at once (7.58.00)."""
        found = False
        with contextlib.suppress(FileNotFoundError):
            for name in os.listdir(self.directory):
                if name.startswith(WAKE) and name.endswith('.json'):
                    with contextlib.suppress(FileNotFoundError):
                        os.remove(os.path.join(self.directory, name))
                        found = found or _left_at(name) >= since
        return found

    def take_messages(self) -> list[dict[str, Any]]:
        """Every batch left so far, oldest first, each taken once (renamed away before it is read)."""
        taken: list[dict[str, Any]] = []
        with contextlib.suppress(FileNotFoundError):
            names = sorted(name for name in os.listdir(self.directory)
                           if name.startswith('messages-') and name.endswith('.json'))
            for name in names:
                claimed = os.path.join(self.directory, f'.taken-{name}')
                try:
                    os.rename(os.path.join(self.directory, name), claimed)
                except FileNotFoundError:
                    continue
                with open(claimed) as stream, contextlib.suppress(ValueError):
                    batch = json.load(stream)
                    taken += [item for item in batch.get('messages', []) if isinstance(item, dict)]
                os.remove(claimed)
        return taken

    def record(self, result: ToolResult, context: AgentContext) -> None:
        """What the harness needs from this process: the agent's notes (each save its own, even when the same),
        its finish, its step, (7.71.03) the host writes made (``AgentContext.host_writes``) and (7.610.00) a final
        go's reads (gate_tools ``reads_state``), which the harness's checkpoint keeps for a continuation."""
        if result.checkpoint is not None:
            self.write('checkpoint', {**result.checkpoint, 'save': secrets.token_hex(8)})
        if result.finished is not None:
            self.write('finished', {'summary': result.finished})
        self.write('state', {'step': context.status.step, 'writes': sorted(context.host_writes),
                             'reads': reads_state(context)})


def _take_state(session: AgentSession, files: SessionFiles) -> None:
    """What the tool server recorded: its step, since 7.71.03 the host writes it made and since 7.610.00 a final go's
    reads (gate_tools ``take_reads``: a refusal is never cleared), kept with the session's own for its next
    checkpoint."""
    state = files.read('state')
    if state is not None:
        session.context.status.step = str(state.get('step', ''))
        writes = state.get('writes')
        if isinstance(writes, list):
            session.context.host_writes |= {name for name in writes if name in WRITE_TOOLS}
        take_reads(session.context, state.get('reads'))


def crash_checkpoint(session: AgentSession, files: SessionFiles) -> str | None:
    """The checkpoint a crash saves, once kiro-cli is ended (Q6, 7.71.04), and its key (None when it could not be
    saved): with the tool server's last host writes taken first, so a continued writer that pushed or opened its pull
    request just before the crash keeps them. Best effort, each part: the crash is raised after it either way."""
    with contextlib.suppress(Exception):
        _take_state(session, files)
    with contextlib.suppress(Exception):
        return session.checkpoint(turn=-1)
    return None


def sync_notes(session: AgentSession, files: SessionFiles, seen: dict[str, Any] | None,
               turn: int) -> dict[str, Any] | None:
    """Take what the tool server recorded (``_take_state``); a new ``save_checkpoint`` is saved at once (the Kiro
    adapter hears its tool server through ``SessionFiles``)."""
    _take_state(session, files)
    notes = files.read('checkpoint')
    if notes is not None and notes != seen:
        session.remember(notes)
        session.checkpoint(turn=turn)
        return notes
    return seen


def _taken(files: SessionFiles) -> tuple[InboxMessage, ...]:
    """The inbox's messages the harness left, as the session's inbox gives them (each taken once)."""
    return tuple(InboxMessage(kind=str(item.get('kind', '')), summary=str(item.get('summary', '')),
                              sender=str(item.get('sender', ''))[:128]) for item in files.take_messages())


def waiter(files: SessionFiles) -> Waiter:
    """How ``wait_for_agents`` looks at the inbox in this server (7.54.00): the batches its harness left, and the
    Kiro adapter's wake left since the call began (7.58.00); never a pause (the harness acts on one itself, ending this
    server)."""
    return lambda: News(messages=_taken(files), interrupted=files.woken(files.call_started))


def _messages(files: SessionFiles, context: AgentContext) -> str:
    """The inbox's messages the harness left for the agent, fenced as data with the session's fence (empty when
    there are none)."""
    return ''.join('\n' + context.note(message) for message in _taken(files))


def answer(toolbox: ToolBox, files: SessionFiles, request: Mapping[str, Any]) -> dict[str, Any] | None:
    """The JSON-RPC answer to ``request`` (None for a notification)."""
    method, ident = request.get('method'), request.get('id')
    if ident is None:
        return None
    raw = request.get('params')
    params: Mapping[str, Any] = raw if isinstance(raw, dict) else {}
    if method == 'initialize':
        result: dict[str, Any] = {'protocolVersion': str(params.get('protocolVersion') or PROTOCOL_VERSION),
                                  'capabilities': {'tools': {}},
                                  'serverInfo': {'name': SERVER_NAME, 'version': '1'}}
    elif method == 'ping':
        result = {}
    elif method == 'tools/list':
        result = {'tools': [{'name': spec.name, 'description': spec.description, 'inputSchema': spec.schema()}
                            for spec in toolbox.specs]}
    elif method == 'tools/call':
        arguments = params.get('arguments')
        if not isinstance(params.get('name'), str) or not isinstance(arguments, dict | None):
            return {'jsonrpc': '2.0', 'id': ident, 'error': {'code': _INVALID, 'message': 'name and arguments'}}
        files.call_started = time.time_ns()
        try:
            outcome = toolbox.call(params['name'], arguments or {})
        except Exception as error:  # noqa: BLE001 - said to the harness, which crashes the session from it
            # A port failing (the board, the broker): the session crashes and is continued from its checkpoint,
            # never ends as done because kiro-cli went on without its tools.
            files.write('crashed', {'error': f'{type(error).__name__}: {error}'[:300]})
            return {'jsonrpc': '2.0', 'id': ident, 'error': {'code': _INTERNAL, 'message': 'the tool failed'}}
        files.record(outcome, toolbox.context)
        result = {'content': [{'type': 'text', 'text': outcome.text + _messages(files, toolbox.context)}], 'isError': outcome.error}
    else:
        return {'jsonrpc': '2.0', 'id': ident, 'error': {'code': _METHOD_NOT_FOUND, 'message': f'no method {method}'}}
    return {'jsonrpc': '2.0', 'id': ident, 'result': result}


def serve(toolbox: ToolBox, files: SessionFiles, reader: IO[str], writer: IO[str]) -> None:
    """Answer requests from ``reader`` until it ends."""
    for line in reader:
        try:
            request = json.loads(line)
        except ValueError:
            continue
        if not isinstance(request, dict):
            continue
        reply = answer(toolbox, files, request)
        if reply is not None:
            writer.write(json.dumps(reply) + '\n')
            writer.flush()
