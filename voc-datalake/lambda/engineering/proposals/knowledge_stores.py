"""The runtime's side of a run's knowledge drafts (8.00.00, the PR #606 review, cdk-04): the tenets and pack stores,
their reads direct and their writes asked of voc-engineering-proposals (proposals/knowledge_writes.py).

``ProposingTenetsStore.draft`` and ``ProposingPackStore``'s ``next_version``, ``put_version``, ``claim_run`` and
``record_outcome`` send one request each through ``ProposalWriter`` (proposals/stores.py: a synchronous invoke, or the
writer's own code with no function named) and read back what was written with the runtime's own ``GetItem`` on the
repository's partition, so each answers the value the store answers; a refusal comes back as the store's own class.
A pack's objects are still the runtime's (its create-only writes to the workspace bucket, ``publish``). The run's id
travels with each request: the writer checks the run is this workspace's and of the request's connection.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from engineering.knowledge.store import Actor, PackStore, PackVersion
from engineering.knowledge.tenets import TenetsStore, TenetsVersion
from engineering.proposals import wire
from engineering.proposals.knowledge_writes import knowledge_request
from engineering.proposals.stores import ProposalWriter


def _number(found: Mapping[str, Any], name: str) -> int:
    value = found.get(name)
    if isinstance(value, bool) or not isinstance(value, int):
        raise wire.ProposalWriterFailed(f'the proposal writer answered no {name}')
    return value


@dataclass(frozen=True, kw_only=True)
class ProposingTenetsStore(TenetsStore):
    """The tenets store, a run's draft written by the writer (an acceptance is the Agents API's)."""

    writer: ProposalWriter = field(compare=False)

    def draft(self, ws: str, connection: str, record: Mapping[str, Any], *, author: Actor,
              run_id: str = '') -> TenetsVersion | None:
        found = self.writer(knowledge_request(wire.TENETS_DRAFT, ws, connection, run_id, record=dict(record),
                                              author=author))
        if found.get('version') is None:
            return None
        return self.version(ws, connection, _number(found, 'version'))


@dataclass(frozen=True, kw_only=True)
class ProposingPackStore(PackStore):
    """The knowledge packs' store, a run's drafts' rows written by the writer (an approval is the Agents API's).
    ``run_id``: the run whose end drafts them (every request names it)."""

    writer: ProposalWriter = field(compare=False)
    run_id: str

    def next_version(self, ws: str, connection: str, package: str) -> int:
        return _number(self.writer(knowledge_request(wire.PACK_COUNT, ws, connection, self.run_id, package=package)),
                       'version')

    def put_version(self, ws: str, connection: str, package: str, version: int, *, author: Actor,
                    reason: Literal['refresh', 'edit'], built_from: str, base_version: int, flagged: int) -> PackVersion:
        self.writer(knowledge_request(wire.PACK_VERSION, ws, connection, self.run_id, package=package, version=version,
                                      author=author, reason=reason, built_from=built_from, base_version=base_version,
                                      flagged=flagged))
        return self.version(ws, connection, package, version)

    def claim_run(self, ws: str, connection: str, run_id: str, *, packages: Sequence[str],
                  unreadable: Sequence[str]) -> bool:
        found = self.writer(knowledge_request(wire.PACK_CLAIM, ws, connection, run_id, packages=list(packages),
                                              unreadable=list(unreadable)))
        written = found.get('written')
        if not isinstance(written, bool):
            raise wire.ProposalWriterFailed('the proposal writer answered no outcome')
        return written

    def record_outcome(self, ws: str, connection: str, run_id: str, package: str, *, drafted: bool) -> None:
        self.writer(knowledge_request(wire.PACK_OUTCOME, ws, connection, run_id, package=package, drafted=drafted))
