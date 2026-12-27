"""(8.00.00, the owner's decision of 2026-12-26) An engineering run's note in the person who started it's own memory
(docs/memory.md, "Who writes what"): the one write an ``agent:`` principal makes in the memory layer.

``POST /memory`` (api/memory_handler.py) takes it from ``agent:engineering-run-<run>`` (``is_run_note_caller``) acting
for a person (the delegated claims' acting subject), only into that person's own personal memory (in the request's
workspace with one), and only a note of a flow's memory step (``step``). ``write_run_note`` writes it:

- one note a run and step: its id is the hash of the two (``note_id``), and the write is create-only, so a second run of
  the same step answers the first note (``deduplicated``) and writes nothing;
- live (``active``) for a person working AI-driven, else ``proposed``: it waits in their Needs review until they keep
  or forget it (shared/ai_writing.py ``autonomous_write_is_live``), and nothing recalls it meanwhile;
- kind ``agents``, source ``agent`` (``memory_policy.SOURCE_AGENT``: an automated write, never ``user_explicit``),
  ``{type: agent_run, ref: <run>, step}``, supported by the agent principal's hash, never the person's; tagged only with
  the categories its statement names (no model call), embedded for recall as every memory is, with an audit row.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from shared import memory_policy as policy
from shared import memory_store as store
from shared.digests import sha256_hex
from shared.dynamodb_errors import is_conditional_check_failure
from shared.project_access import Caller
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

#: The principal of an engineering run (lambda/engineering/runtime/company_memory.py ``principal_claims``).
RUN_AGENT: Final = re.compile(r'engineering-run-[0-9A-HJKMNP-TV-Z]{26}\Z')
#: A flow step's id, as the note names it (shared/workflow_engineering.py's step ids).
STEP_ID: Final = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z')
KIND: Final = 'agents'


def is_run_note_caller(caller: Caller) -> bool:
    """Whether ``caller`` is an engineering run's principal: the one ``agent:`` principal that may write a memory."""
    return RUN_AGENT.fullmatch(caller.agent_id) is not None


def note_id(agent_id: str, step: str) -> str:
    """The note's id: one a run and step (the shape of ``memory_store.new_memory_id``)."""
    return f'mem_{sha256_hex(f"{agent_id}#{step}")[:16]}'


def write_run_note(table: Any, *, agent_id: str, owner_sub: str, step: str, statement: str, live: bool,
                   categories: list[str], workspace: WorkspaceScope | None, aggregates_table: Any,
                   now: datetime) -> tuple[dict, bool]:
    """The note written (the module's doc), and whether it was there already."""
    candidate = store.Candidate(
        statement=statement, kind=KIND, scope=policy.SCOPE_PERSONAL, confidence=1.0,
        source_kind=policy.SOURCE_AGENT,
        source={'type': 'agent_run', 'ref': agent_id.removeprefix('engineering-run-'), 'step': step,
                'at': now_iso(now)},
        supporter=store.supporter_hash(f'agent:{agent_id}'), owner_sub=owner_sub, categories=categories,
        workspace=workspace)
    memory_id = note_id(agent_id, step)
    key = store.memory_key(store.scope_pk(policy.SCOPE_PERSONAL, owner_sub, workspace=workspace), memory_id)
    # (a second run of the step: answered before any model call; the conditional put below holds a race)
    if (found := store.get_item(table, key)) is not None:
        return found, True
    vector = store.embed_text(statement)
    item = store.build_item(candidate, memory_id=memory_id,
                            status=policy.STATUS_ACTIVE if live else policy.STATUS_PROPOSED, vector=vector,
                            aligned_ids=store.aligned_objectives(
                                vector, store.objective_vectors(aggregates_table, workspace=workspace)), now=now)
    try:
        store.put_new(table, item)
    except ClientError as exc:
        if not is_conditional_check_failure(exc):
            raise
        found = store.get_item(table, key)
        return (found or store.strip_runtime(item)), True
    store.append_event(table, memory_id, 'created', actor=candidate.supporter,
                       detail={'status': item['status'], 'source_kind': candidate.source_kind}, now=now,
                       workspace=workspace)
    return item, False
