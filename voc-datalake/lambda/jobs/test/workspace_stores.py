"""What the workers' workspace suites share (3h-S8): the one workspace, project and job they run, the project's
partition in a scope, and the recorded stores' base, whose ``scopes()`` says which ``workspace`` each store was
handed (jobs/document_generator/test/test_document_jobs_workspace.py, jobs/document_merger/test/
test_merge_job_workspace.py, jobs/persona_importer/test/test_persona_import_workspace.py).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, ClassVar, Final
from unittest.mock import MagicMock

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
