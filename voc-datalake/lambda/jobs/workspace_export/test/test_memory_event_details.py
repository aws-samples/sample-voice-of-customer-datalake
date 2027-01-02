"""voc-workspace-export (8.00.00, jobs/workspace_export/memory.py ``DETAIL_FIELDS``): a company memory's event goes out
with only the ``detail`` keys its action lists. Before, the detail was exported whole, so a sub, an email or any key a
later writer put there reached the archive; now an unlisted key, an unlisted action's detail and a nested map stay
out, and every detail key the memory writers set is listed (an AST check of their calls)."""
from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any

from jobs.workspace_export import memory
from jobs.workspace_export.test.conftest import WS, World, memory_item, seed
from jobs.workspace_export.test.test_handler import _jsonl, _unzip
from jobs.workspace_export.test.test_memory import _run

#: What must never reach the export from an event's detail.
SUB, EMAIL = 'sub-ada-0123', 'ada@example.com'
#: The modules that write memory events (shared/memory_store.py ``append_event``'s callers).
WRITERS = ('shared/memory_store.py', 'api/memory_handler.py', 'memory/retention/handler.py')
LAMBDA_ROOT = Path(__file__).resolve().parents[3]


def _event(memory_id: str, n: int, action: str, detail: dict[str, Any]) -> dict[str, Any]:
    return {'pk': f'WS#{WS}#MEMEVT#{memory_id}', 'sk': f'2026-11-0{n}T00:00:00#{n}', 'action': action,
            'at': f'2026-11-0{n}T00:00:00', 'actor': 'h' * 64, 'detail': detail}


def _seed_events(world: World) -> None:
    seed(world)
    world.memory.put_item(Item=memory_item(WS, None, 'mem_d1'))
    for item in (
        _event('mem_d1', 1, 'created', {'status': 'active', 'reason': 'new', 'source_kind': 'user_explicit',
                                        'sub': SUB, 'email': EMAIL}),
        _event('mem_d1', 2, 'merged', {'from': ['mem_a', 'mem_b'], 'by_email': EMAIL}),
        # An action that lists no detail key: its whole detail stays out.
        _event('mem_d1', 3, 'reinforced', {'supporters': 2, 'supporter_sub': SUB}),
        # A listed key holding a map: never exported (no list names the map's keys).
        _event('mem_d1', 4, 'superseded', {'by': {'memory_id': 'mem_w', 'sub': SUB}}),
        _event('mem_d1', 5, 'some_later_action', {'note': EMAIL}),
    ):
        world.memory.put_item(Item=item)


def _exported_events(world: World) -> list[dict[str, Any]]:
    _run(world)
    rows = _jsonl(_unzip(world), 'memory_events')
    return sorted((row for row in rows if row['pk'] == f'WS#{WS}#MEMEVT#mem_d1'), key=lambda row: row['sk'])


def test_an_events_detail_keeps_only_the_keys_its_action_lists(world: World) -> None:
    _seed_events(world)
    events = _exported_events(world)
    assert [(event['action'], event.get('detail')) for event in events] == [
        ('created', {'status': 'active', 'reason': 'new', 'source_kind': 'user_explicit'}),
        ('merged', {'from': ['mem_a', 'mem_b']}),
        ('reinforced', None),
        ('superseded', None),
        ('some_later_action', None),
    ]


def test_no_sub_or_email_in_a_detail_reaches_the_export(world: World) -> None:
    _seed_events(world)
    text = json.dumps(_exported_events(world))
    assert [value for value in (SUB, EMAIL, 'h' * 64) if value in text] == []


def test_event_shown_leaves_a_row_without_a_detail_as_it_was() -> None:
    row = {'pk': f'WS#{WS}#MEMEVT#m', 'sk': 's', 'action': 'edited', 'at': 't', 'actor': 'h' * 64}
    assert memory.event_shown(row) == {'pk': f'WS#{WS}#MEMEVT#m', 'sk': 's', 'action': 'edited', 'at': 't'}


def _written_details() -> dict[str, set[str]]:
    """Every ``append_event(…, '<action>', …, detail={...})`` call of the memory writers: its action and detail keys.
    A call with a detail whose action or keys are not literals fails here, so it is listed by hand."""
    found: dict[str, set[str]] = {}
    for relative in WRITERS:
        tree = ast.parse((LAMBDA_ROOT / relative).read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, 'id', '')
            detail = next((keyword.value for keyword in node.keywords if keyword.arg == 'detail'), None)
            if name != 'append_event' or detail is None:
                continue
            action = node.args[2] if len(node.args) > 2 else None
            assert isinstance(action, ast.Constant), relative
            assert isinstance(action.value, str), relative
            assert isinstance(detail, ast.Dict), relative
            keys = {key.value for key in detail.keys if isinstance(key, ast.Constant) and isinstance(key.value, str)}
            assert len(keys) == len(detail.keys), relative
            found.setdefault(action.value, set()).update(keys)
    return found


def test_every_detail_key_the_memory_writers_set_is_listed_for_its_action() -> None:
    written = _written_details()
    assert written, 'the writers were read'
    assert {action: sorted(keys) for action, keys in written.items()} == {
        action: sorted(keys) for action, keys in memory.DETAIL_FIELDS.items()}
