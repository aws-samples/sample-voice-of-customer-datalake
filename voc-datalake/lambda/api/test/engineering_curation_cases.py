"""A person's curation's two-workspace cases (8.00.00, G204; merged into engineering_cross_workspace.py
``ENGINEERING_CASES``): the agents' memory and its retention pass, a skill promoted, a knowledge pack edited, a run's
caps raised and the cross-run Learn pass started by hand, each with the world rows it needs, seeded inside each
place's scope by ``seed_curation`` (engineering_cross_workspace.py ``_seed``), every text naming the place's word and
every id of a fixed shape listed in ``curation_fixed_ids``.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, Final

import boto3
from cross_workspace_switch_on_worlds import Place
from cross_workspace_worlds import UNKNOWN, RouteCase
from engineering_case_support import Getter
from engineering_case_support import case as _case
from engineering_case_support import scope_id as _scope_id

__all__ = ['CURATION_START_ANSWERS', 'curation_cases', 'curation_fixed_ids', 'seed_curation']

ENGINEERING_TABLE: Final = 'voc-engineering'
_HEX: Final = {'A': 'aaaa', 'B': 'bbbb', 'deployment': 'dddd', UNKNOWN: 'eeee'}


def approved_memory(place: Place) -> str:
    """The place's repository memory, approved (an edit's and a forget's)."""
    return f'amem_{_HEX[place.side]}000000000001'


def draft_memory(place: Place) -> str:
    """The place's repository memory a member wrote, a draft (an approval's)."""
    return f'amem_{_HEX[place.side]}000000000002'


def forgotten_lesson(place: Place) -> str:
    """The place's Fixer lesson, forgotten (a restore's)."""
    return f'amem_{_HEX[place.side]}000000000003'


def curation_fixed_ids(place: Place) -> frozenset[str]:
    return frozenset({approved_memory(place), draft_memory(place), forgotten_lesson(place)})


def _store(new_id: str) -> Any:
    from engineering.agent_memory.store import AgentMemoryStore
    return AgentMemoryStore(boto3.client('dynamodb', region_name='us-east-1'), ENGINEERING_TABLE,
                            is_user=lambda _person: True, now=lambda: datetime(2026, 12, 12, 9, tzinfo=UTC),
                            new_id=lambda: new_id)


def seed_curation(place: Place, connection: Callable[[Place], str]) -> None:
    """The place's memories on its connection: an approved repository memory, a member's draft and a forgotten Fixer
    lesson, each naming its word."""
    from engineering.agent_memory.model import MemoryInput, Provenance, Scope
    from engineering.knowledge.store import Actor

    ws, conn = _scope_id(place), connection(place)
    admin, member = Actor(place.owner, 'person', admin=True), Actor(place.member, 'person')
    repository = Scope('repository', conn)
    for memory_id, by, statement in ((approved_memory(place), admin, f'The {place.word} tests run in a container.'),
                                     (draft_memory(place), member, f'The {place.word} reviewers want short commits.')):
        _store(memory_id).write_agent_memory(ws, repository, MemoryInput(
            subject=f'{place.word} habit {memory_id[-1]}', kind='convention', statement=statement,
            provenance=Provenance(person=by.id)), by=by, review_texts=())
    lesson = Scope('role', conn, role='fixer')
    store = _store(forgotten_lesson(place))
    store.write_agent_memory(ws, lesson, MemoryInput(
        subject=f'{place.word} lesson', kind='lesson', statement=f'Read the {place.word} changelog before a fix.',
        provenance=Provenance(person=admin.id)), by=admin, review_texts=())
    store.forget_agent_memory(ws, lesson, forgotten_lesson(place), by=admin)


#: voc-engineering-start's answers to the two curation actions it takes (engineering_cross_workspace.py
#: ``_START_ANSWERS``).
CURATION_START_ANSWERS: Final[dict[str, Callable[[dict[str, Any]], dict[str, Any]]]] = {
    'raise_caps': lambda payload: {'run_id': payload['run_id'], 'status': 'raised',
                                   'caps': {'max_cost_usd': payload.get('max_cost_usd'), 'max_tokens': None},
                                   'was': {'max_cost_usd': None, 'max_tokens': None}},
    'learn_now': lambda payload: {'flow': payload['flow'], 'week': '2026-W52', 'status': 'asked'},
}

_MEMORY_FILE: Final = 'agents_engineering_memory_routes.py'
_CURATION_FILE: Final = 'agents_engineering_curation_routes.py'
_MEMORY: Final = '/agents/engineering/memory/<connection_id>'
_REPOSITORY: Final = {'scope': 'repository'}
_LITERALS: Final = {'repository': 'a memory scope', 'role': 'a memory scope', 'fixer': 'an agent role of the bundle',
                    '1': 'a version number, every memory numbers its own alike',
                    '2': 'a version number, every memory numbers its own alike'}


def curation_cases(connection: Getter, run: Getter, learn_flow: Getter) -> dict[tuple[str, str], RouteCase]:
    """Each curation route's case, on the place's connection, run and flow."""
    on_connection: dict[str, Getter] = {'connection_id': connection}

    def memory(get: Getter, **fields: Any) -> RouteCase:
        literals = {**_LITERALS, **fields.pop('literals', {})}
        return _case({**on_connection, 'memory_id': get}, literals=literals, **fields)

    return {
        (_MEMORY_FILE, f'GET {_MEMORY}'): _case(dict(on_connection)),
        (_MEMORY_FILE, f'GET {_MEMORY}/<memory_id>'): memory(approved_memory, query=dict(_REPOSITORY)),
        (_MEMORY_FILE, f'POST {_MEMORY}'): _case(
            dict(on_connection), ok_status=201,
            body={**_REPOSITORY, 'subject': 'release notes', 'kind': 'convention',
                  'statement': 'Release notes go in the changelog.'},
            literals={**_LITERALS, 'release notes': "the memory's subject the admin typed",
                      'convention': 'a memory kind', 'Release notes go in the changelog.': 'what the admin typed'}),
        (_MEMORY_FILE, f'POST {_MEMORY}/<memory_id>/approve'): memory(draft_memory, body={**_REPOSITORY, 'version': 1}),
        (_MEMORY_FILE, f'POST {_MEMORY}/<memory_id>/edit'): memory(
            approved_memory, body={**_REPOSITORY, 'base_version': 1, 'statement': 'Tests run in a container.'},
            literals={'Tests run in a container.': 'what the admin typed'}),
        (_MEMORY_FILE, f'POST {_MEMORY}/<memory_id>/forget'): memory(approved_memory, body=dict(_REPOSITORY)),
        (_MEMORY_FILE, f'POST {_MEMORY}/<memory_id>/restore'): memory(
            forgotten_lesson, body={'scope': 'role', 'role': 'fixer'}),
        (_MEMORY_FILE, f'POST {_MEMORY}/retention'): _case(
            dict(on_connection), body={'apply': True}, literals={'True': 'the pass applied, not a preview'}),
        (_CURATION_FILE, 'POST /agents/engineering/skills/<role>/versions/<version>/promote'): _case(
            dict(on_connection), shared={'role': 'fixer', 'version': '2'}, query={'connection': '{connection_id}'},
            ok_status=201,
            body={'expected_shared': 0, 'instructions': 'Fix the bug the task names, with a failing test first.',
                  'examples': [{'situation': 'A report with no steps', 'action': 'Ask the reporter for them'}],
                  'summary': 'The shared Fixer'},
            literals={**_LITERALS, '0': 'no shared version yet',
                      'Fix the bug the task names, with a failing test first.': 'what the admin typed',
                      'A report with no steps': 'an example', 'Ask the reporter for them': 'its action',
                      'The shared Fixer': 'its summary'}),
        (_CURATION_FILE, 'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/edit'): _case(
            dict(on_connection), shared={'package': '=2E', 'version': '2'}, ok_status=201,
            body={'edits': [{'kind': 'convention', 'claim': 'The code is formatted by the build.'}]},
            literals={**_LITERALS, '=2E': "the repository's root package", 'convention': 'a pack document',
                      'The code is formatted by the build.': 'what the admin typed'}),
        ('agents_engineering_caps_routes.py', 'POST /agents/engineering/<run_id>/caps'): _case(
            {'run_id': run}, body={'max_cost_usd': 20, 'reason': 'More room for the fix.'},
            literals={'20': 'the cap the admin typed, under the deployment\'s', 'More room for the fix.': 'their reason'}),
        ('agents_engineering_learn_routes.py', 'POST /agents/engineering/learn'): _case(
            {'flow': learn_flow}, body={'flow': '{flow}'}, ok_status=202,
            accepts_any_id=("a flow's name keys the pass under the header's scope's own prefix: another place's flow "
                            'has no runs there, so the pass, in A, finds none and writes nothing (cross_run.py step '
                            '1); the audit row is A\'s')),
    }
