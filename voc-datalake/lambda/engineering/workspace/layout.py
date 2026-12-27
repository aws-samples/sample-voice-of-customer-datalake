"""The workspace's key layout (plan v3, 4.7, with the agent right after the run so one IAM prefix scopes its writes).

::

    ws/<ws>/runs/<run>/<agent>/commits/<sha>/<package>/attempt-<n>/<shard>.jsonl   findings (voc-finding/1 lines)
    ws/<ws>/runs/<run>/<agent>/commits/<sha>/<package>/attempt-<n>/listing.json    a mapper's listing of its package,
                                                                                    beside its notes (8.00.00)
    ws/<ws>/runs/<run>/<agent>/commits/<sha>/_<kind>/attempt-<n>/<name>             gate outputs, logs, patches, checkpoints,
                                                                                    transcripts, a triage (7.50.00),
                                                                                    tenets (7.52.00), a review (7.54.00),
                                                                                    the code KB (8.00.00), a benchmark's
                                                                                    scorecards (8.00.00)
    ws/<ws>/runs/<run>/_bench/<role>-v<nnnnnn>.json                                a benchmark's request (the runtime's)
    ws/<ws>/runs/<run>/_manifest/v<nnnn>.json                                      the run's manifest (the runtime's)
    ws/<ws>/transcripts-index/<flow>/<yyyy-mm-dd>/<run>.json                       a run's entry, by flow and day
    ws/<ws>/reports/<run>/<level>/<subject>/v<nnnn>.json (+ .md)                    commit, PR and goal reports
    ws/<ws>/knowledge/<connection>/<package>/v<nnnnnn>/<name>                       a knowledge pack's version

Objects are immutable: one per shard, agent and attempt, so a new attempt is a new object and map steps never
collide; a reduce reads the keys the board recorded on its tasks, never a listing. The writer (the runtime) encodes a
package path into one segment: every UTF-8 byte outside ``[A-Za-z0-9_-]`` as ``=XX`` (upper-case hex), and a
leading ``_`` too, which only the artifact kinds begin with (``crates/core`` -> ``crates=2Fcore``, the root package
``.`` -> ``=2E``), so every key stays in the plain character set the board and the bus carry.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# A run or agent id, and a workspace: the bus's shapes (callers check a run id with this module's ID too).
from engineering.bus.schema import ID
from engineering.bus.schema import WS as _WS

# A commit, by its full hash (SHA-1 or SHA-256): the workspace is content-addressed by commit, never abbreviated.
from engineering.runtime.checkpoints import SHA
from engineering.runtime.listing import LISTING_FILE
from engineering.runtime.outputs import encode_package as harness_encode_package

#: The kinds of non-finding artifact an agent writes under a commit.
ARTIFACTS = frozenset({'gate', 'logs', 'patches', 'checkpoints', 'transcripts', 'triage', 'tenets', 'kiro',
                       'review', 'plan', 'kb', 'bench'})
REPORT_LEVELS = frozenset({'commit', 'pr', 'goal'})
_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z')
#: A package segment: plain characters and ``=XX`` escapes, not beginning with ``_`` (escaped as ``=5F``).
_ENCODED = re.compile(r'(?:[A-Za-z0-9-]|=[0-9A-F]{2})(?:[A-Za-z0-9_-]|=[0-9A-F]{2}){0,599}\Z')
_ATTEMPT = re.compile(r'attempt-([1-9][0-9]{0,3})\Z')
#: A repository connection's id (the broker's parameter name after its prefix: no ``/``).
CONNECTION = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,127}\Z')


class LayoutError(ValueError):
    """A workspace key part that is not a valid id, sha, package or name."""


def _check(pattern: re.Pattern[str], value: str, what: str) -> str:
    if not pattern.fullmatch(value):
        raise LayoutError(f'not a valid {what}: {value[:80]!r}')
    return value


def _decode_package(segment: str) -> str | None:
    try:
        return re.sub(rb'=([0-9A-F]{2})', lambda m: bytes([int(m.group(1), 16)]), segment.encode()).decode()
    except UnicodeDecodeError:
        return None


def encode_package(package: str) -> str:
    """A package path as one key segment (the harness's encoding, which ``_decode_package`` reverses: the agents
    write their shards' keys with it, runtime/harness/role_tools.py, which ships alone in their images)."""
    if not package or len(package) > 300:
        raise LayoutError(f'not a valid package: {package[:80]!r}')
    return _check(_ENCODED, harness_encode_package(package), 'package')


def decode_package(segment: str) -> str:
    """A package key segment back as its path (``encode_package``'s inverse; 7.52.00, the ``<pkg>`` of a knowledge
    route): ``LayoutError`` for a segment ``encode_package`` would never write."""
    decoded = _decode_package(segment) if _ENCODED.fullmatch(segment) else None
    if not decoded or encode_package(decoded) != segment:
        raise LayoutError(f'not a package segment: {segment[:80]!r}')
    return decoded


def knowledge_key(ws: str, connection: str, package: str, version: int, name: str) -> str:
    """One object of a knowledge pack's version (``pack.json``, ``<document>.md``): written once, never replaced."""
    if not 0 < version < 1_000_000:
        raise LayoutError('a pack version is 1 to 999999')
    return (f'ws/{_check(_WS, ws, "workspace")}/knowledge/{_check(CONNECTION, connection, "connection id")}/'
            f'{encode_package(package)}/v{version:06d}/{_check(_NAME, name, "name")}')


def agent_shard_key(ws: str, run_id: str, agent: str, sha: str, package: str, attempt: int, name: str) -> str:
    """An agent's object for one shard of ``package`` (a finding shard, a mapper's notes): ``parse_agent_key``'s
    shape."""
    if not 0 < attempt < 10_000:
        raise LayoutError('an attempt is 1 to 9999')
    key = (f'ws/{_check(_WS, ws, "workspace")}/runs/{_check(ID, run_id, "run id")}/{_check(ID, agent, "agent id")}/'
           f'commits/{_check(SHA, sha, "commit sha")}/{encode_package(package)}/attempt-{attempt}/'
           f'{_check(_NAME, name, "name")}')
    if parse_agent_key(key) is None:
        raise LayoutError(f'not a shard key: {name[:80]!r}')
    return key


def report_key(ws: str, run_id: str, level: str, subject: str, version: int, suffix: str = 'json') -> str:
    if level not in REPORT_LEVELS:
        raise LayoutError(f'a report is one of {sorted(REPORT_LEVELS)}')
    return (f'ws/{_check(_WS, ws, "workspace")}/reports/{_check(ID, run_id, "run id")}/{level}/'
            f'{_check(ID, subject, "report subject")}/v{version:04d}.{suffix}')


@dataclass(frozen=True)
class AgentKey:
    """An agent's own object, parsed: ``package`` is set for a finding shard, ``kind`` for another artifact."""

    ws: str
    run_id: str
    agent: str
    sha: str
    attempt: int
    name: str
    package: str = ''
    kind: str = ''


def parse_agent_key(key: str) -> AgentKey | None:
    """The parts of an agent's object key, or None for anything off the layout.

    ``ws / <ws> / runs / <run> / <agent> / commits / <sha> / <package or kind> / attempt-<n> / <name>``
    """
    parts = key.split('/')
    if len(parts) != 10 or (parts[0], parts[2], parts[5]) != ('ws', 'runs', 'commits'):
        return None
    ws, run_id, agent, sha, middle, attempt, name = parts[1], parts[3], parts[4], parts[6], parts[7], parts[8], parts[9]
    numbered = _ATTEMPT.fullmatch(attempt)
    plain = (_WS.fullmatch(ws), ID.fullmatch(run_id), ID.fullmatch(agent), SHA.fullmatch(sha), _NAME.fullmatch(name))
    if numbered is None or not all(plain):
        return None
    kind = middle[1:] if middle[1:] in ARTIFACTS and middle.startswith('_') else ''
    package = ''
    if not kind:
        # (a package's objects: its shards' ``.jsonl`` and, 8.00.00, its mapper's listing, runtime/listing.py)
        packaged = name.endswith('.jsonl') or name == LISTING_FILE
        decoded = _decode_package(middle) if packaged and _ENCODED.fullmatch(middle) else None
        if not decoded:
            return None
        package = decoded
    return AgentKey(ws, run_id, agent, sha, int(numbered.group(1)), name, package=package, kind=kind)
