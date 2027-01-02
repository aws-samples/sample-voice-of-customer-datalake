"""What waits for its approver in one agent memory scope, read through the store's public reads, as the curation
list shows it (drafts first; shared/agents_engineering_memory_routes.py). 8.00.00, G204: the store's own
``pending_agent_memories`` was never routed, so the tests that look at a scope's drafts read them this way."""
from __future__ import annotations

from engineering.agent_memory.model import Scope
from engineering.agent_memory.store import ARCHIVED, AgentMemory, AgentMemoryStore, MemoryVersion
from engineering.knowledge.store import Actor


def pending_drafts(store: AgentMemoryStore, ws: str, scope: Scope, *,
                   by: Actor) -> list[tuple[AgentMemory, MemoryVersion]]:
    """Each live memory of ``scope`` whose latest version is a draft, with that version (its approver's read)."""
    return [(head, store.agent_memory_history(ws, scope, head.memory_id, by=by)[head.latest_version - 1])
            for head in store.agent_memories(ws, scope, by=by)
            if head.status != ARCHIVED and head.latest_version > head.approved_version]
