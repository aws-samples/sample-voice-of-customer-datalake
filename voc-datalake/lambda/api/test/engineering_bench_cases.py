"""The two-workspace cases of a connection's own benchmark cases (8.00.00, G251; shared/agents_engineering_bench_routes.py):
each place's connection holds one live case, ``own-add-bug`` (the same id in every place, as a skill's role is: the
connection tells the scopes apart), listed and retired through its connection's routes (merged into
engineering_cross_workspace.py ``ENGINEERING_CASES``; its seed is ``seed_bench_case``)."""
from __future__ import annotations

from typing import Final

from cross_workspace_switch_on_worlds import Place
from cross_workspace_worlds import RouteCase
from engineering_case_support import Getter, case, scope_id

__all__ = ['BENCH_CASE', 'bench_cases', 'seed_bench_case']

BENCH_FILE: Final = 'agents_engineering_bench_routes.py'
BENCH_CASE: Final = 'own-add-bug'
_PATH: Final = '/agents/engineering/connections/<connection_id>/benchmark-cases'
_NAMES_ITS_CONNECTION: Final = ("the cases' list names the connection it was asked about, an unknown one's empty "
                                '(a view)')


def seed_bench_case(place: Place, connection_id: str, table: str) -> None:
    """The place's one live case on its connection, in its scope (version 1)."""
    import boto3

    from engineering.benchmark.connection_cases import CaseStore
    from engineering.benchmark.test.test_benchmark_exchange import own_case

    CaseStore(boto3.client('dynamodb', region_name='us-east-1'), table).save(
        scope_id(place), connection_id, BENCH_CASE, expected_version=0, case=own_case(BENCH_CASE),
        by=f'{place.word} admin')


def bench_cases(connection: Getter) -> dict[tuple[str, str], RouteCase]:
    """The routes' cases on each place's connection (``connection``: its id)."""
    ids = {'connection_id': connection}
    shared = {'case_id': BENCH_CASE}
    literals = {BENCH_CASE: "a case id, every connection names its own alike"}
    return {
        (BENCH_FILE, f'GET {_PATH}'): case(ids, echoes_its_ids=_NAMES_ITS_CONNECTION, refused_status=200),
        (BENCH_FILE, f'PUT {_PATH}/<case_id>'): case(
            ids, shared=shared, body={'expected_version': 1, 'retired': True, 'reason': 'No longer true.'},
            literals={**literals, '1': 'the version the screen showed', 'No longer true.': 'what the admin typed'}),
    }
