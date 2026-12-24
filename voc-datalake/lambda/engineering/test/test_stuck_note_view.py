"""The run monitor's agent view of a finished agent's row, which keeps the last note it had (a done agent once showed
"no progress for 29964849 minutes", ``last_progress_at`` 0): an agent no longer live shows no stuck note, and a progress
time of 0 or below is none."""
from __future__ import annotations

from dataclasses import replace

import pytest

from engineering.monitor import _agent_view
from engineering.runtime.sessions import LIVE_STATUSES
from engineering.test.run_fixture import FIXER

STORED = {'stuck_why': 'no progress for 29964849 minutes', 'last_progress_at': 0}


@pytest.mark.parametrize('status', ['done', 'failed', 'stopped', 'reposted', 'paused', 'needs_human'])
def test_a_finished_agent_shows_no_stuck_note_and_no_progress_time_of_0(status):
    view = _agent_view(replace(FIXER, status=status, inspect=STORED))
    assert (view['stuck_why'], view['last_progress_at']) == (None, None)


@pytest.mark.parametrize('status', sorted(LIVE_STATUSES))
def test_a_live_agent_s_progress_time_below_0_is_none_and_its_note_kept(status):
    view = _agent_view(replace(FIXER, status=status, inspect={'stuck_why': 'no progress for 3 minutes',
                                                              'last_progress_at': -5}))
    assert (view['stuck_why'], view['last_progress_at']) == ('no progress for 3 minutes', None)


def test_a_live_agent_keeps_its_stuck_note_and_its_progress_time():
    view = _agent_view(replace(FIXER, status='working',
                               inspect={'stuck_why': 'no progress for 30 minutes', 'last_progress_at': 1500}))
    assert (view['stuck_why'], view['last_progress_at']) == ('no progress for 30 minutes', 1500)
