"""G233: ``GET …/pins`` lists at most ``MAX_PINS_LISTED`` pins a page and says when the list was cut, with the cursor
that reads on (``prototype_pins.list_pins_page``). Against moto's aggregates table."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any, Final

import pytest
from moto import mock_aws

from shared import prototype_pins
from shared.prototype_pins import MAX_PINS_LISTED, list_pins, list_pins_page, new_pin_id, pin_key
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

FORM: Final = prototype_pins.pin_form_id('proto_1')
WS: Final = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
START: Final = datetime(2026, 12, 1, tzinfo=UTC)


@pytest.fixture
def aggregates() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('aggregates')


def _stored(table: Any, count: int, *, workspace: WorkspaceScope | None = None, status: str = 'open') -> list[str]:
    """``count`` pins of ``FORM`` in ``workspace``, a second apart (ids sort by time), all ``status``; their ids."""
    ids = [new_pin_id(START + timedelta(seconds=n)) for n in range(count)]
    with table.batch_writer() as writer:
        for pin_id in ids:
            writer.put_item(Item={**pin_key(FORM, pin_id, workspace=workspace), 'pin_id': pin_id, 'form_id': FORM,
                                  'status': status, 'comment': 'c'})
    return ids


def test_a_list_that_fits_is_one_page_with_no_cursor(aggregates):
    ids = _stored(aggregates, 3)
    pins, following = list_pins_page(aggregates, FORM, workspace=None)
    assert ([pin['pin_id'] for pin in pins], following) == (ids, None)


def test_a_list_of_exactly_the_cap_is_not_cut(aggregates):
    _stored(aggregates, MAX_PINS_LISTED)
    pins, following = list_pins_page(aggregates, FORM, workspace=None)
    assert (len(pins), following) == (MAX_PINS_LISTED, None)


def test_one_past_the_cap_is_cut_and_the_cursor_reads_the_rest(aggregates):
    ids = _stored(aggregates, MAX_PINS_LISTED + 1)
    first, cursor = list_pins_page(aggregates, FORM, workspace=None)
    rest, last = list_pins_page(aggregates, FORM, workspace=None, after=cursor)
    assert (len(first), cursor, [pin['pin_id'] for pin in rest], last) == (
        MAX_PINS_LISTED, ids[MAX_PINS_LISTED - 1], [ids[-1]], None)


def test_a_status_filter_counts_only_its_own_pins_toward_the_cap(aggregates):
    _stored(aggregates, 2, status='resolved')
    ids = _stored(aggregates, 1)
    pins, following = list_pins_page(aggregates, FORM, 'open', workspace=None)
    assert ([pin['pin_id'] for pin in pins], following) == (ids, None)


def test_a_workspaces_pins_are_its_own_and_list_pins_is_the_first_page(aggregates):
    _stored(aggregates, 2)
    ids = _stored(aggregates, MAX_PINS_LISTED + 1, workspace=WS)
    assert [pin['pin_id'] for pin in list_pins(aggregates, FORM, workspace=WS)] == ids[:MAX_PINS_LISTED]
