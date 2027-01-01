"""The erased addresses' record's check (8.00.00, review retention-04 residual; shared/erased_addresses.py): which
erasure runs count against a plan approved at a given time, in a given scope (moto)."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any, Final

import pytest
from moto import mock_aws

from shared import erased_addresses
from shared.test.moto_tables import create_pk_sk_table

ADDRESS: Final = 'rhea@example.com'
APPROVED: Final = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)
BEFORE: Final = '2026-12-27T11:00:00+00:00'
AFTER: Final = '2026-12-27T13:00:00+00:00'
#: A run that started BEFORE and ended before the approval.
ENDED_BEFORE: Final = '2026-12-27T11:30:00+00:00'
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER_WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('aggregates')


def _run(table: Any, *, started: str, finished: str | None = None, workspace: str | None = None,
         address: str = ADDRESS) -> None:
    hashed = erased_addresses.address_key(address)
    erased_addresses.record(table, hashed, 'run_1', erased_addresses.STARTED, started, workspace)
    if finished is not None:
        erased_addresses.record(table, hashed, 'run_1', erased_addresses.FINISHED, finished, workspace)


class TestAddressesIn:
    def test_finds_every_address_in_nested_values_lower_cased(self):
        value = {'args': {'emails': ['Rhea@Example.com', 'note: mail bo@x.org.'], 'n': 3}, 'Ann@Y.io': 'key'}
        assert erased_addresses.addresses_in(value) == {ADDRESS, 'bo@x.org', 'ann@y.io'}

    def test_text_without_an_address_has_none(self):
        assert erased_addresses.addresses_in({'name': 'Checkout', 'count': 2, 'at': '@home'}) == set()


class TestWhichRunsCount:
    @pytest.mark.parametrize(('started', 'finished', 'counts'), [
        pytest.param(AFTER, None, True, id='started_after_the_approval'),
        pytest.param(BEFORE, None, True, id='still_running_since_before'),
        pytest.param(BEFORE, AFTER, True, id='ended_after_the_approval'),
        pytest.param(BEFORE, ENDED_BEFORE, False, id='ended_before_the_approval'),
    ])
    def test_a_run_of_the_deployment(self, table, started: str, finished: str | None, counts: bool):
        _run(table, started=started, finished=finished)
        assert erased_addresses.erased_since(table, {'Rhea@Example.com '}, APPROVED, None) is counts

    def test_a_workspaces_run_counts_for_its_own_plans_only(self, table):
        _run(table, started=AFTER, workspace=WS)
        assert erased_addresses.erased_since(table, {ADDRESS}, APPROVED, WS) is True
        assert erased_addresses.erased_since(table, {ADDRESS}, APPROVED, OTHER_WS) is False
        assert erased_addresses.erased_since(table, {ADDRESS}, APPROVED, None) is False

    def test_the_deployments_run_counts_for_a_workspaces_plan(self, table):
        _run(table, started=AFTER)
        assert erased_addresses.erased_since(table, {ADDRESS}, APPROVED, WS) is True

    def test_another_address_is_not_erased(self, table):
        _run(table, started=AFTER, address='bo@x.org')
        assert erased_addresses.erased_since(table, {ADDRESS}, APPROVED, None) is False
