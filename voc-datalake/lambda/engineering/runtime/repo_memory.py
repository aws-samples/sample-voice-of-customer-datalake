"""(8.00.00, the owner's decision of 2026-12-26) A flow's memory write of scope ``repo``: what the run learned of its
repository, saved as the connection's repository memory (``agent_memory/repository.py``,
``store.AgentMemoryStore.remember_repository``), which the next run on that repository recalls in its ``repo`` read.

What the run learned is taken from what it recorded, as the run's end reads it for the knowledge pack
(runtime/understand_end.py): the packages its map steps fanned out, and each done mapper's own notes on them
(``mapped_packages``, ``read_notes``: a notes object the task recorded, parsed again as data, a note about another
package moved or dropped). In the Understand flow as 7.47.00 stored it, its "Remember the repository" step follows the
understander, after the mappers and the reduce: the knowledge pack's draft is made only at the run's end, from those
same notes, so the step reads the notes the draft will be made of. Any other flow's write takes the same sources: a
flow whose steps before it recorded no notes and fanned out no package saves nothing, and says so.

The write is voc-engineering-proposals' (8.00.00, G155: its op ``repo_memory``, proposals/writer.py): the runtime's role
reads the repositories' memories only (``FlowMemoryReads``), so nothing it runs writes them directly. The provenance of
each version: the run, the step and the run's commit. A notes object that cannot be read is named in
the step's record (its package's notes are left out). No repository content is logged.
"""
from __future__ import annotations

import os
from collections.abc import Sequence
from typing import Any

from engineering.agent_memory.repository import repository_entries
from engineering.agent_memory.store import AgentMemoryStore
from engineering.flow.conductor import Plan
from engineering.flow.step_memory import Saved
from engineering.runtime.flow_steps import RunFacts, Written
from engineering.runtime.triage_end import run_tasks
from engineering.runtime.understand_end import fanned_packages, mapped_packages, read_notes
from engineering.workspace.layout import SHA

NO_CONNECTION = 'the run names no repository connection'
NO_COMMIT = "the run's commit is not recorded, and every version names the commit it was learned at"
NOTHING = ('no step before this one recorded notes on the repository (a mapper\'s) and no map fanned out a '
           'package')
MAX_NAMED = 5


def _unreadable(packages: Sequence[str]) -> str:
    """The note naming the packages whose notes could not be read (the first ``MAX_NAMED``, then how many more)."""
    more = len(packages) - MAX_NAMED
    return (f'not read: the notes of {", ".join(packages[:MAX_NAMED])}{f" and {more} more" if more > 0 else ""} '
            '(missing, too large or refused), so what they hold is not saved')


def remember_repository(ws: str, run_id: str, step: str, facts: RunFacts, *, client: Any, table: str,
                        workspace: Any, store: AgentMemoryStore) -> Written:
    """The run's repository memory saved (the module's doc), and what it saved; nothing, with why, when there is
    nothing to save."""
    if not facts.connection:
        return Written(notes=(NO_CONNECTION,))
    if not SHA.fullmatch(facts.commit):
        return Written(notes=(NO_COMMIT,))
    packages = fanned_packages(client, table, run_id)
    mapped = mapped_packages(run_tasks(client, table, run_id), packages, run_id, facts.commit)
    notes, unreadable, _logged_at_the_end = read_notes(workspace, mapped, run_id)
    said = (_unreadable(unreadable),) if unreadable else ()
    entries = repository_entries(notes, packages)
    if not entries:
        return Written(notes=(NOTHING, *said))
    kept = store.remember_repository(ws, facts.connection, entries, run_id=run_id, step=step, commit=facts.commit,
                                     review_hashes=facts.review_hashes)
    return Written(saved=tuple(Saved('repository', item.memory_id, item.version, item.subject, item.outcome)
                               for item in kept), notes=said)


def repository_at_step(ws: str, run_id: str, step: str, facts: RunFacts, _plan: Plan) -> Written:
    """``remember_repository`` on this function's clients (voc-engineering-runtime: its table and its workspace
    bucket), its write through the proposal writer: the ``repo`` writer of ``flow_steps.PlatformSteps``."""
    from engineering.proposals.stores import ProposingMemoryStore, proposal_writer
    from engineering.workspace.store import WorkspaceStore
    from shared.aws import get_dynamodb_client, get_s3_client
    client, table = get_dynamodb_client(), os.environ['ENGINEERING_TABLE']
    # (no ListBucket: a notes object never written answers 403, read as missing, and named)
    workspace = WorkspaceStore(get_s3_client(), os.environ['ENGINEERING_WORKSPACE_BUCKET'], denied_is_missing=True)
    store = ProposingMemoryStore(client, table, is_user=lambda _user: False, writer=proposal_writer(client, table))
    return remember_repository(ws, run_id, step, facts, client=client, table=table, workspace=workspace, store=store)
