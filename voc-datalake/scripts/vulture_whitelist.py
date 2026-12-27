"""vulture's whitelist: seams production defines before the code that calls them lands, each named exactly.

vulture reads this file as one of its paths (pyproject.toml [tool.vulture] ``paths`` holds ``scripts``, and
scripts/lint-python.sh runs both of its passes over it), so every attribute named here counts as used. Nothing runs
it; pyright checks it, so an entry whose class or attribute is renamed or removed fails the type check instead of
going stale. Its lines are bare attribute reads, vulture's whitelist format (ruff.toml exempts this one file from
B018). vulture matches by name: an entry keeps every definition of that name, which is why the methods below have
names no other code defines (``propose_version``, not ``propose``). Each group says why it is here and when it
leaves.
"""
from __future__ import annotations

import tarfile

from engineering.agent_memory.recall import Recall
from engineering.agent_memory.store import AgentMemoryStore
from engineering.benchmark.candidate import SkillCandidate
from engineering.benchmark.cases import load_suite
from engineering.benchmark.runner import Scorecard, run_suite
from engineering.codekb.query import Reader
from engineering.knowledge.store import PackVersion
from engineering.knowledge.understand import understand_package
from engineering.learning.scorecard import ScorecardStore, VersionCard
from engineering.runtime import runs, unit_runner
from engineering.skills.store import Change, SkillStore, SkillVersion, VersionPage
from engineering.thread_items import is_thread_item
from shared import deployment_freeze_routes

# The Understand flow's entry, run by the mapper agent in its session; the agent lands in phase 4
# (docs/autonomous-engineering.md), its tests drive it until then.
understand_package.__name__

# PackVersion's D4 record of who wrote and approved a version, read back for the pack's admin REST reads (planned
# with the Understand flow).
PackVersion.author_kind
PackVersion.approved_by
PackVersion.approved_at

# The skills store, whose proposal the coach writes (the learning loop, wired), and whose acceptance, rejection,
# rollback, promotion and history are the administrators' routes (phase 5); its tests drive them until then.
# SkillVersion's D4 record of who proposed, accepted or rejected a version, the announcement each change returns for
# the bus, and the history's page cursor.
SkillStore.accept_version
SkillStore.reject_version
SkillStore.promote_version
SkillStore.roll_back_to
SkillStore.promotion_source
SkillVersion.proposed_by
SkillVersion.proposed_by_kind
SkillVersion.accepted_at
SkillVersion.rejected_by
SkillVersion.rejected_at
Change.announcement
VersionPage.next_after

# The benchmark (engineering/benchmark/): a suite loaded and a candidate scored on it, and the gate's verdict recorded
# on the version (SkillStore.record_benchmark), by the benchmark step the coach's proposals go through, which lands
# with the coach (phase 3) and its administrators' routes (phase 5); the benchmark's tests drive them on the shipped
# cases until then. Scorecard.total_cost_usd: a candidate's cost on the suite, for the scorecards (phase 5).
load_suite.__name__
run_suite.__name__
Scorecard.total_cost_usd
SkillStore.record_benchmark
# The pass rates a version's readers (the skill history, phase 5) show: the recorded benchmark's, else the claim.
SkillVersion.trusted_rates
# A role's skill version as a benchmark candidate on the harness's own loop (6.29.00), and the administrators' seed of
# a role's shared skill from its shipped record: the benchmark step and the administrators' routes that call them
# land later (phase 3 and phase 5); their tests drive them on the shipped cases and moto until then.
SkillCandidate.__name__
SkillStore.seed_shared

# The scorecards' reader (engineering/learning/scorecard.py): a skill version's card over its latest runs and a
# comparison of versions, for the scorecard screens and their administrators' routes (phase 5); the run's
# retrospective only writes rows. Its tests drive it on moto until then.
ScorecardStore.version_card
ScorecardStore.compare
VersionCard.pass_rate
VersionCard.latest_run
VersionCard.more
VersionCard.latest_written_by
VersionCard.latest_written_at

# The agents' memory store, written by the learning loop's lesson drafts (wired), read by the harness's recall for a
# task (phase 4's agents) and approved, edited, forgotten and restored through the people's and the administrators'
# routes (phase 5), and erased by the platform's erasure of a person (not wired yet); its tests drive it until then.
# Recall.left_out: how many applicable memories the bounds left out, for the run journal.
AgentMemoryStore.erase_person_memories
AgentMemoryStore.write_agent_memory
AgentMemoryStore.confirm_agent_memory
AgentMemoryStore.approve_agent_memory
AgentMemoryStore.edit_agent_memory
AgentMemoryStore.forget_agent_memory
AgentMemoryStore.restore_agent_memory
AgentMemoryStore.agent_memory_history
AgentMemoryStore.pending_agent_memories
AgentMemoryStore.recall_for_task
Recall.left_out

# Set and read by the standard library, never by name in this code: socketserver's per-request threads and its
# admission hook (unit_runner.UnixServer), and tarfile's member fields (the Kiro session state's archive, written
# with a fixed mtime; a spec builds a link member to see it refused).
unit_runner.UnixServer.daemon_threads
unit_runner.UnixServer.verify_request
tarfile.TarInfo.mtime
tarfile.TarInfo.linkname

# A person's Stop of the whole run (7.50.03): how it was asked, recorded on META and read back with the run; the
# stop's specs read it, and the overview reads META's own attribute.
runs.Run.stop_mode

# One shape check of a thread item (engineering/thread_items.py), the shared fixtures' and the views' specs' oracle
# for what the API answers.
is_thread_item.__name__

# The code knowledge base's reader (KB-2): what changed between a KB and a session's checkout, which the
# `kb_changed_since` tool answers from in KB-3; the reader's tests drive it until then.
Reader.changed_since

# The route split's placement tables (slice A, 7.566.00): the declaration test_route_split_inventory.py holds every
# governed route to. No production code reads them (slices C to E built: the middleware decides by
# SHARED_AFTER_THE_MOVE and MOVED_EVEN_WITH_A_HEADER, every other route moved, the fail-safe default).
deployment_freeze_routes.MOVED_HONOURING_THE_HEADER
deployment_freeze_routes.OUTSIDE_THE_ROWS
