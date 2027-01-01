"""The erased addresses' record's check (8.00.00, review retention-04 residual; shared/erased_addresses.py): which
erasure runs count against a plan approved at a given time, in a given scope (moto)."""
from __future__ import annotations

import json
import re
from collections.abc import Iterator
from datetime import UTC, datetime
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Final

import pytest
from moto import mock_aws

from shared import erased_addresses, pii_redaction
from shared.test.moto_tables import create_pk_sk_table

ADDRESS: Final = 'rhea@example.com'
APPROVED: Final = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)
BEFORE: Final = '2026-12-27T11:00:00+00:00'
AFTER: Final = '2026-12-27T13:00:00+00:00'
#: A run that started BEFORE and ended before the approval.
ENDED_BEFORE: Final = '2026-12-27T11:30:00+00:00'
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER_WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
CDK_ROOT: Final = Path(__file__).resolve().parents[3]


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

    @pytest.mark.parametrize(('text', 'address'), [
        pytest.param("mail O'Brien@X.com today", "o'brien@x.com", id='an_apostrophe'),
        pytest.param('to: a!b#c$d%e&f*g+h/i=j?k^l_m`n{o|p}q~r-s@x.com', 'a!b#c$d%e&f*g+h/i=j?k^l_m`n{o|p}q~r-s@x.com',
                     id='every_rfc_5322_atext_character'),
        pytest.param('https://x.com/?a=b&user=bo@x.org', 'bo@x.org', id='inside_a_url_query'),
        pytest.param("'rhea@example.com'", ADDRESS, id='between_quotes'),
        pytest.param("see https://x.example.com/u/o'brien@x.com", "o'brien@x.com", id='an_apostrophe_in_a_url_path'),
    ])
    def test_finds_an_address_whole_whatever_its_local_part_holds(self, text: str, address: str):
        # (REVIEW-3 retention-01) o'brien@x.com was read as brien@x.com, whose hash is not the erased one's
        assert address in erased_addresses.addresses_in(text)

    def test_reads_addresses_as_the_redaction_rule_does(self):
        # (stream R3D) one reading of an address, shared/pii_redaction.py's: each it finds is found here too
        text = "o'brien@x.com, https://x.example.com/?a=b&u=bo@x.org, 'rhea@example.com'"
        assert {found.lower() for found in pii_redaction.email_addresses(text)} <= erased_addresses.addresses_in(text)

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

    @pytest.mark.parametrize(('last', 'counts'), [
        pytest.param('2026-12-27T11:01:00+00:00', True, id='alive_within_the_bound_of_the_approval'),
        pytest.param('2026-12-27T10:59:00+00:00', False, id='last_row_more_than_the_bound_before_the_approval'),
    ])
    def test_a_run_that_never_wrote_its_end_counts_only_until_the_bound_after_its_last_row(
            self, table, last: str, counts: bool):
        # (REVIEW-3 retention-01) a killed run: it can delete nothing LIVENESS after its last row, so it no longer
        # refuses, for good, every plan approved later
        assert erased_addresses.LIVENESS.total_seconds() == 3600
        hashed = erased_addresses.address_key(ADDRESS)
        erased_addresses.record(table, hashed, 'run_1', erased_addresses.STARTED, '2026-12-27T09:00:00+00:00', None)
        erased_addresses.record(table, hashed, 'run_1', erased_addresses.ALIVE, last, None)
        assert erased_addresses.erased_since(table, {ADDRESS}, APPROVED, None) is counts

    def test_a_run_with_a_row_whose_time_cannot_be_read_counts(self, table):
        hashed = erased_addresses.address_key(ADDRESS)
        erased_addresses.record(table, hashed, 'run_1', erased_addresses.STARTED, '2026-12-27T09:00:00+00:00', None)
        erased_addresses.record(table, hashed, 'run_1', erased_addresses.ALIVE, 'not a time', None)
        assert erased_addresses.erased_since(table, {ADDRESS}, APPROVED, None) is True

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


def _grant() -> tuple[str | None, set[str], str | None]:
    """The conductor's grant as the stack builds it: the partition pattern and attributes
    (lib/utils/erased-addresses.ts) and the Select value projectedQuery requires (lib/utils/table-write-grants.ts)."""
    record_source = (CDK_ROOT / 'lib' / 'utils' / 'erased-addresses.ts').read_text(encoding='utf-8')
    partitions = re.search(r"ERASED_ADDRESS_PARTITIONS = '([^']+)'", record_source)
    attributes = re.search(r'ERASED_ADDRESS_ATTRIBUTES = \[([^\]]*)\]', record_source)
    grants_source = (CDK_ROOT / 'lib' / 'utils' / 'table-write-grants.ts').read_text(encoding='utf-8')
    projected = grants_source.split('export function projectedQuery', 1)[1].split('\n}\n', 1)[0]
    select = re.search(r"StringEquals: \{ 'dynamodb:Select': '([A-Z_]+)' \}", projected)
    names = set(re.findall(r"'([^']+)'", attributes[1])) if attributes else set()
    return (partitions[1] if partitions else None), names, (select[1] if select else None)


def test_the_check_query_is_the_one_the_conductors_grant_allows(table):
    # (8.00.00 REVIEW-3 agents-01) projectedQuery's plain StringEquals on dynamodb:Select refuses a Query that sends
    # no Select: every approved plan write naming an address then failed as unchecked.
    partitions, attributes, select = _grant()
    assert partitions is not None
    assert attributes
    assert select == 'SPECIFIC_ATTRIBUTES'
    requests: list[dict[str, Any]] = []

    def record(model: Any, params: dict[str, Any], **_kwargs: Any) -> None:
        if model.name == 'Query':
            requests.append(json.loads(params.get('body') or b'{}'))

    events = table.meta.client.meta.events
    events.register('before-call.dynamodb', record)
    try:
        _run(table, started=AFTER)
        assert erased_addresses.erased_since(table, {ADDRESS}, APPROVED, None) is True
    finally:
        events.unregister('before-call.dynamodb', record)
    assert len(requests) == 1
    request = requests[0]
    assert request.get('Select') == select
    assert set(request['ExpressionAttributeNames'].values()) <= attributes
    leading = request['ExpressionAttributeValues'][':pk']['S']
    assert fnmatchcase(leading, partitions)
