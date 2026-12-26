"""A persona generation writes its personas and their avatars in parallel, in the job's workspace (8.00.00): each
worker runs in a copy of the job's context (``contextvars.copy_context``), so its model calls read that workspace's
picks and are counted to it. A bare ``pool.submit`` starts each worker in an empty context."""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import projects
from shared import usage_meter
from shared.test.attribution_recorder import AttributionRecorder

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: More personas than either pool's workers, so the calls span several threads.
COUNT = 4


def test_each_persona_write_is_counted_to_the_jobs_workspace():
    seen = AttributionRecorder()
    planned = [projects._PlannedPersona(name=f'Persona {n}', archetype='a', segment='s', evidence='e')
               for n in range(COUNT)]

    def write(_step: dict, _analysis: str, entry: Any, _planned: list) -> Any:
        seen.note()
        return projects._PersonaWrite(entry, failure='call', error=RuntimeError('stubbed'))

    with patch.object(projects, '_write_one_persona', side_effect=write), usage_meter.attributed(WS):
        projects._write_personas({}, 'analysis', planned, MagicMock())

    assert seen.attributions == [WS] * COUNT


def test_each_avatar_is_counted_to_the_jobs_workspace():
    seen = AttributionRecorder()
    items = [(f'p{n}', {'name': f'Persona {n}'}, {'persona_id': f'p{n}'}) for n in range(COUNT)]

    with patch.object(projects, '_avatar_for', side_effect=seen.answering({})), \
            patch.object(projects, '_record_avatar'), usage_meter.attributed(WS):
        projects._attach_avatars('proj-1', items, MagicMock(), workspace=None)

    assert seen.attributions == [WS] * COUNT
