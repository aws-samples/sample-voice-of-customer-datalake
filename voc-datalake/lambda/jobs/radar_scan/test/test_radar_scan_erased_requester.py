"""voc-radar-scan: a "Scan now" whose requester an erasure removes while it runs never writes them back (8.00.00, G71;
TENETS.md D5; jobs/radar_scan/handler.py ``_put_last``, jobs/retention/person_fields.py ``_RADAR_ROWS``).

Before 8.00.00 the scan put ``LAST`` whole when it ended, ``requested_by`` included, so an erasure that passed the scope
while the scan ran left the person on the page's "last scan" row. Now the lock names the requester while the scan runs,
the erasure clears the lock before ``LAST``, and the scan puts ``LAST`` with its requester only in one transaction that
checks the lock still names them:

- while it runs, the lock names the requester; a scheduled scan's lock names no one;
- a scan whose lock still names its requester at the end keeps them on ``LAST`` (as before);
- a scan whose lock lost its requester meanwhile (the erasure's REMOVE) writes ``LAST`` without ``requested_by``, every
  other field of its outcome kept.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any
from unittest.mock import patch

from jobs.radar_scan import handler
from jobs.radar_scan.test.test_radar_scan import _context, world  # noqa: F401 (the fixture)
from shared.radar_keys import scan_key

REQUESTER = 'sub-admin'
TOTALS = {'brands': 1, 'added': 0, 'queries': 1}


def _row(radar: Any, sort_key: str) -> dict[str, Any]:
    return radar.get_item(Key=scan_key(sort_key, workspace=None), ConsistentRead=True).get('Item') or {}


def _scanning(radar: Any, erase: bool) -> tuple[Callable[..., dict[str, Any]], dict[str, Any]]:
    """A stand-in for the brands' scan that reads the lock as it runs and, with ``erase``, removes its requester as an
    erasure by email does (person_fields.py ``cleared``: a REMOVE while it still names them)."""
    seen: dict[str, Any] = {}

    def scan(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        seen.update(_row(radar, 'LOCK'))
        if erase:
            radar.update_item(Key=scan_key('LOCK', workspace=None), UpdateExpression='REMOVE requested_by',
                              ConditionExpression='requested_by = :by', ExpressionAttributeValues={':by': REQUESTER})
        return dict(TOTALS)
    return scan, seen


def test_the_lock_names_the_requester_and_the_outcome_keeps_them(world):  # noqa: F811
    radar = world[0]
    scan, seen = _scanning(radar, erase=False)
    with patch.object(handler, '_scan', scan):
        outcome = handler.handle_event({'mode': 'manual', 'requested_by': REQUESTER}, _context())

    assert outcome['status'] == 'completed'
    assert seen['requested_by'] == REQUESTER
    assert _row(radar, 'LAST')['requested_by'] == REQUESTER
    assert 'requested_by' not in _row(radar, 'LOCK')   # (released: the lock put whole, expired)


def test_a_requester_erased_while_the_scan_ran_is_not_written_back(world):  # noqa: F811
    radar = world[0]
    scan, _ = _scanning(radar, erase=True)
    with patch.object(handler, '_scan', scan):
        assert handler.handle_event({'mode': 'manual', 'requested_by': REQUESTER}, _context())['status'] == 'completed'

    last = _row(radar, 'LAST')
    assert 'requested_by' not in last
    assert (last['mode'], last['status'], last['brands'], last['queries']) == ('manual', 'completed', 1, 1)


def test_a_scheduled_scan_s_lock_names_no_one(world):  # noqa: F811
    radar = world[0]
    scan, seen = _scanning(radar, erase=False)
    with patch.object(handler, '_scan', scan), patch.object(handler, '_deployment_frozen', return_value=None):
        handler.handle_event({'mode': 'scheduled'}, _context())

    assert 'requested_by' not in seen
    assert _row(radar, 'LAST')['requested_by'] == ''
