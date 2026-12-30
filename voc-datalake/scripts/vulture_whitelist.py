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
from engineering.benchmark.runner import Scorecard
from engineering.knowledge.store import PackVersion
from engineering.learning.scorecard import ScorecardStore, VersionCard
from engineering.runtime import runs, unit_runner
from engineering.skills.store import Change, SkillStore, SkillVersion, VersionPage
from engineering.thread_items import is_thread_item
from shared import deployment_freeze_routes

# PackVersion's D4 record of who wrote and approved a version, read back for the pack's admin REST reads (planned
# with the Understand flow).
PackVersion.author_kind
PackVersion.approved_by
PackVersion.approved_at

# (8.00.00, G204) The skills, scorecard and agent memory stores' administrators' routes are wired
# (shared/agents_engineering_curation_routes.py, _memory_routes.py, skills/views.py), and the "phase 5" entries they
# needed are gone with SkillStore.seed_shared and AgentMemoryStore.pending_agent_memories. What no route reads yet:
# the promoted version's source (the promotion route writes it; the history never shows it, as the shared skill names
# no connection) and the trusted pair of pass rates (the history gives the claimed and the measured rates apart).
SkillStore.promotion_source
SkillVersion.trusted_rates
# A candidate's cost on the benchmark suite, and who wrote a version's newest scorecard and when (its D4 record): kept
# on the scorecard, not in the scorecards route's answer (skills/views.py card_view).
Scorecard.total_cost_usd
VersionCard.latest_written_by
VersionCard.latest_written_at
# The agents' memory: a source's explicit confirmation and the store's own erasure of a person, no route by design (an
# administrator's "still true" is the edit route's; the platform's erasure by email, POST /settings/erasure, erases
# through agent_memory/erasure.py in voc-retention). Driven by agent_memory/test and the retention erasure tests
# (jobs/retention/test/test_engineering_erasure.py builds a person's confirmation with it).
AgentMemoryStore.confirm_agent_memory
AgentMemoryStore.erase_person_memories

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

# The route split's placement tables (slice A, 7.566.00): the declaration test_route_split_inventory.py holds every
# governed route to. No production code reads them (slices C to E built: the middleware decides by
# SHARED_AFTER_THE_MOVE and MOVED_EVEN_WITH_A_HEADER, every other route moved, the fail-safe default).
deployment_freeze_routes.MOVED_HONOURING_THE_HEADER
deployment_freeze_routes.OUTSIDE_THE_ROWS
