"""What the workers' workspace suites share (3h-S8): the one workspace, project and job they run, the project's
partition in a scope, the recorded stores' base, whose ``scopes()`` says which ``workspace`` each store was
handed, the boards' evidence loader and a recorded memory recall
(jobs/document_generator/test/test_document_jobs_workspace.py, jobs/document_merger/test/test_merge_job_workspace.py,
jobs/persona_importer/test/test_persona_import_workspace.py,
jobs/persona_generator/test/test_persona_generation_workspace.py, research/test/test_research_workspace.py).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, ClassVar, Final
from unittest.mock import MagicMock, patch

import pytest

from shared import job_knowledge
from shared.ws_repo import WorkspaceScope

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
PROJECT: Final = 'p1'
JOB: Final = 'job_1'


def scope_of(ws: str | None) -> WorkspaceScope | None:
    """``ws``'s scope; None for the deployment's."""
    return None if ws is None else WorkspaceScope(ws)


def project_partition(ws: str | None) -> str:
    """``PROJECT``'s partition in ``ws`` (the deployment's for None)."""
    return f'PROJECT#{PROJECT}' if ws is None else f'WS#{ws}#PROJECT#{PROJECT}'


#: One of the deployment's feedback-board requests, as the boards' evidence loader answers it, and its prompt line.
BOARD_REQUEST: Final = {'request_id': 'fr_dep1', 'title': 'Deployment board request', 'supporters': 3}
BOARD_REQUEST_LINE: Final = '[FR:fr_dep1] Deployment board request'


def board_requests(*, read: bool) -> Any:
    """The boards' evidence loader (shared/feature_request_context.py reads the boards' one table through it),
    patched: ``read`` answers ``BOARD_REQUEST``; otherwise any read fails the case (``AssertionError``)."""
    if read:
        return patch('shared.feature_request_context.load_feature_request_evidence',
                     return_value=MagicMock(items=[BOARD_REQUEST], total=1, truncated=False))
    return patch('shared.feature_request_context.load_feature_request_evidence',
                 side_effect=AssertionError('board requests read'))


def recorded_memory_recall(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """The real shared grounding's tables replaced: no company context (no aggregates table) and a memory store whose
    recall is recorded (it answers none), so a case sees whether its grounding recalled memories (shared/grounding.py
    recalls none in a workspace)."""
    retrieve = MagicMock(name='retrieve', return_value=[])
    monkeypatch.setattr(job_knowledge, 'get_aggregates_table', lambda: None)
    monkeypatch.setattr(job_knowledge.memory_store, 'get_memory_table', lambda: MagicMock(name='memory'))
    monkeypatch.setattr('shared.grounding.memory_store.retrieve', retrieve)
    return retrieve


@dataclass(kw_only=True)
class JobStores:
    """A worker's store calls, recorded: the job row's progress and outcome (shared/jobs.py) and its notice, and the
    worker's own stores, each a ``MagicMock`` field named in ``SCOPED``."""

    #: The stores ``scopes()`` reports, in its order.
    SCOPED: ClassVar[tuple[str, ...]] = ()

    status: MagicMock = field(default_factory=MagicMock)
    notice: MagicMock = field(default_factory=MagicMock)

    def scopes(self) -> dict[str, set[Any]]:
        """Each store called, with the set of ``workspace`` values its calls passed (``'MISSING'``: none passed)."""
        stores: dict[str, MagicMock] = {name: getattr(self, name) for name in (*self.SCOPED, 'status', 'notice')}
        return {name: {c.kwargs.get('workspace', 'MISSING') for c in mock.call_args_list}
                for name, mock in stores.items() if mock.call_args_list}
