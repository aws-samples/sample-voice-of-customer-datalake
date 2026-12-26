"""People's reactions to a run's pull request as failures the coach learns from (8.00.00; docs/autonomous-
engineering.md, "People's reactions on the host"). Pure: a recorded read and the run's record in, failures out.

**The verdict** (``verdict``) of the run's latest recorded read (``reactions.Recorded``, the broker's
``voc-reactions/1`` as ``reactions.checked`` keeps it), by rule, no model:

- ``pr_rejected``: people closed the pull request without merging it, or merged it and then reverted the merge (the
  read's ``reverted``: a commit on the default branch naming "Revert" and the merge's commit id);
- ``heavy_edit``: merged, not reverted, and people's commits within ``EDIT_WINDOW_DAYS`` (14) of the merge (no bot's,
  no agent's: the read's ``edits_after_merge``) changed at least ``HEAVY_EDIT_PERCENT`` (50) % of the pull request's
  files the read covers (its first ``MAX_EDIT_PATHS``, 20, by name), with at least one such commit. The bound is the
  read's own: it lists the pull request's files and, per file, people's commits after the merge, never a diff or a
  line count, so the share is of files;
- nothing for an open pull request, one merged and left alone, or one lightly edited (people changed fewer than half
  of its files).

**Who it is charged to** (``writer_failures``): the role whose work the pull request carries, read from the run's
records: each done committer task names the submitted patch it pushed (its spec's ``patch``,
``ws/<ws>/runs/<run>/<agent>/commits/<sha>/_patches/…``), and that patch's agent is the fixer or builder that wrote it
(its session row's role). Newest push first, one failure per role, on that agent's last attempt that ended done (its
own task: the lesson's provenance). A push of no fixer's or builder's patch, or an agent with no done attempt, charges
no one. The failure is the run's like any other: ``with_reaction_failures`` adds it to the retrospective's failures,
most severe first, so the coach rule (the first per role and kind, at most three per run, ``RETRO#coach``) holds.
"""
from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Final, Literal

from engineering.board.model import DONE
from engineering.connectors.reactions import EDIT_WINDOW_DAYS
from engineering.learning.reactions import Recorded
from engineering.learning.retrospective import (
    MAX_LISTED,
    Attempt,
    FailedAttempt,
    FailureHow,
    Retrospective,
    RunRecord,
    pick_to_coach,
    run_attempts,
)
from engineering.workspace.layout import parse_agent_key

#: The share of the pull request's read files people's commits after the merge changed, from which it was heavily
#: edited (a percentage, compared in whole numbers).
HEAVY_EDIT_PERCENT: Final = 50
#: The roles whose submitted patch the committer pushes (runtime/outputs.py ``submitted_patch``).
WRITER_ROLES: Final = frozenset({'fixer', 'builder'})
#: The role that pushes the run's commits, and the artifact kind of a submitted patch.
COMMITTER: Final = 'committer'
PATCHES: Final = 'patches'
ReactionHow = Literal['pr_rejected', 'heavy_edit']
REACTION_HOWS: Final[frozenset[FailureHow]] = frozenset({'pr_rejected', 'heavy_edit'})


@dataclass(frozen=True)
class Verdict:
    """What a read says people did with the pull request, as a failure kind and a sentence made by rule (counts and
    states only: no handle, no body)."""

    how: ReactionHow
    why: str
    #: The read it is of (``REACTIONS#<read_at>``).
    read_at: str = ''


def heavily_edited(people_commits: int, files_changed: int, files_read: int) -> bool:
    """People's commits after the merge changed at least ``HEAVY_EDIT_PERCENT`` % of the files read (and there was
    at least one such commit)."""
    return people_commits > 0 and files_read > 0 and files_changed * 100 >= HEAVY_EDIT_PERCENT * files_read


def verdict(recorded: Recorded | None) -> Verdict | None:
    """The read's verdict (see the module's doc); None for none, an open pull request or one not heavily edited."""
    if recorded is None:
        return None
    found = recorded.found
    if found['state'] == 'closed':
        return Verdict('pr_rejected', 'People closed the pull request without merging it.', recorded.read_at)
    if found['state'] != 'merged':
        return None
    if found['reverted']:
        return Verdict('pr_rejected', f"People merged the pull request, then reverted its merge (commit "
                                      f"{found['revert_commit']}).", recorded.read_at)
    edits = found['edits_after_merge']
    changed, read, commits = len(edits['files']), edits['paths_read'], edits['people_commits']
    if not heavily_edited(commits, changed, read):
        return None
    return Verdict('heavy_edit', f'{commits} commit(s) by people changed {changed} of the {read} pull request files '
                                 f'read within {EDIT_WINDOW_DAYS} days of its merge.', recorded.read_at)


def _pushed_agent(run: RunRecord, spec: str) -> str:
    """The agent whose submitted patch a committer task names (its spec's ``patch``), '' for none of this run's."""
    try:
        parsed = json.loads(spec or '{}')
    except ValueError:
        return ''
    patch = parsed.get('patch') if isinstance(parsed, dict) else None
    key = parse_agent_key(patch) if isinstance(patch, str) else None
    if key is None or (key.ws, key.run_id, key.kind) != (run.ws, run.run_id, PATCHES):
        return ''
    return key.agent


def writer_agents(run: RunRecord) -> tuple[str, ...]:
    """The fixers and builders whose patches the run's committer pushed, newest push first, each once."""
    roles = {agent.agent: agent.role for agent in run.agents}
    pushes = sorted((task for task in run.tasks if task.role == COMMITTER and task.state == DONE),
                    key=lambda task: (task.updated_at, task.task_id), reverse=True)
    found: list[str] = []
    for task in pushes:
        agent = _pushed_agent(run, task.spec)
        if agent and agent not in found and roles.get(agent) in WRITER_ROLES:
            found.append(agent)
    return tuple(found)


def _last_done(attempts: Sequence[Attempt], agent: str) -> Attempt | None:
    return next((attempt for attempt in reversed(attempts) if attempt.agent == agent and attempt.ending == 'done'),
                None)


def writer_failures(run: RunRecord, found: Verdict | None) -> tuple[FailedAttempt, ...]:
    """``found`` as a failure of each role whose work the pull request carries (see the module's doc); none for no
    verdict."""
    if found is None:
        return ()
    attempts = run_attempts(run)
    failures: list[FailedAttempt] = []
    roles: set[str] = set()
    for agent in writer_agents(run):
        attempt = _last_done(attempts, agent)
        if attempt is None or attempt.role in roles:
            continue
        roles.add(attempt.role)
        failures.append(FailedAttempt(attempt, found.how, why=found.why))
    return tuple(failures)


def with_reaction_failures(retro: Retrospective, found: Verdict | None) -> Retrospective:
    """``retro`` with the read's failures among its own, most severe first (``FailedAttempt.order``), its count and
    the failures it takes to the coach chosen again from all of them."""
    added = writer_failures(retro.run, found)
    if not added:
        return retro
    failures = sorted((*added, *retro.failures), key=FailedAttempt.order)
    return replace(retro, failures=tuple(failures[:MAX_LISTED]), failure_count=retro.failure_count + len(added),
                   to_coach=pick_to_coach(failures))
