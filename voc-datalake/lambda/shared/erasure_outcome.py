"""What an erasure job's row asks of an admin (8.00.00, TENETS.md D5 and tenet 4): its follow-ups, what a later job
resolved, whether every rerun it needed is done and the outcome its badge reads, computed by the API for every client
(``GET /settings/erasure`` ``report``, lambda/api/settings_handler.py; docs/source-policies.md).

The same rules as the web app's ``frontend/src/components/SourcesManager/erasureOutcome.ts`` ``jobReport``, which
its module docstring sets out rule by rule; both read one fixture (``shared/test/fixtures/erasure_reports.json``,
test_erasure_outcome.py and erasureOutcome.lockstep.test.ts), so they cannot drift. A job is read as the web app's
schema reads it (``sourceProfilesApi.ts`` ``ErasureJobSchema``): an absent or malformed counter is 0, a flag is
``True``, ``False`` or absent, an unknown status reads ``failed``. When in doubt it says something is still needed.

Beyond the web app's list (its newest 20 jobs), the API also proves owed lineage made from the deployment's owed row
(``JOB#retention`` / ``LINEAGE_OWED``, jobs/retention/registries.py ``owe``/``clear_owed``): a deployment job whose
owe was recorded (any code but ``owe_failed``) and that the row no longer lists, while the row keeps every run it
lists (no ``runs_more``), had its marks made by a later run, a daily retention window's included (``owed_runs``).
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from decimal import Decimal
from typing import Any, Final

from shared import lineage_owed

STATUSES: Final = ('queued', 'running', 'completed', 'failed')
JOB_FIELDS: Final = ('author', 'source_id', 'csv_row_id', 'email', 'source')
REGISTRIES: Final = ('complete', 'not_backfilled', 'incomplete')
_LIVE: Final = frozenset({'queued', 'running'})
_KEPT_LISTS: Final = ('files_needing_review', 'files_not_checked')

#: The steps a rerun of the same erasure finishes, an erasure by an account's verified address finishes, and the
#: operator's (rows, ids), as the badge ranks them.
RERUN_KINDS: Final = frozenset({'participants', 'deploymentProjects', 'agentMemory', 'boardBallots', 'engineeringRuns',
                                'engineeringRunsHeld'})
VERIFIED_ADDRESS_KINDS: Final = frozenset({'agentMemoryAccounts', 'boardBallotsAccounts', 'unverifiedAccounts'})
OPERATOR_KINDS: Final = frozenset({'malformedRows', 'indexRowsKeptAgain', 'malformedProjectIds'})
_RERUN_DONE_KINDS: Final = RERUN_KINDS | {'malformedRows', 'indexRowsKeptAgain'}


# ── A job as the web app reads it ─────────────────────────────────────────────────────────────────────────────────

def _count(job: Mapping[str, Any], name: str) -> int:
    value = job.get(name)
    if isinstance(value, bool) or not isinstance(value, int | Decimal):
        return 0
    number = int(value)
    return number if number >= 0 and number == value else 0


def _flag(job: Mapping[str, Any], name: str) -> bool | None:
    value = job.get(name)
    return value if isinstance(value, bool) else None


def _text(job: Mapping[str, Any], name: str) -> str | None:
    value = job.get(name)
    return value if isinstance(value, str) and value else None


def _string(job: Mapping[str, Any], name: str) -> str:
    value = job.get(name)
    return value if isinstance(value, str) else ''


def _status(job: Mapping[str, Any]) -> str:
    value = job.get('status')
    return value if value in STATUSES else 'failed'


def _field(job: Mapping[str, Any]) -> str:
    value = job.get('field')
    return value if value in JOB_FIELDS else 'author'


def _owed_reason(job: Mapping[str, Any]) -> str | None:
    value = job.get(lineage_owed.OWED_REASON)
    return value if value in lineage_owed.OWED_CODES else None


def _registries(job: Mapping[str, Any]) -> str | None:
    value = job.get('review_registries')
    return value if value in REGISTRIES else None


def _kept(job: Mapping[str, Any], name: str) -> tuple[list[str], bool] | None:
    """A kept-keys list (``{count, keys, more}``): its string keys and ``more``; None when the row has none."""
    listed = job.get(name)
    if not isinstance(listed, Mapping):
        return None
    keys = listed.get('keys')
    return ([key for key in keys if isinstance(key, str)] if isinstance(keys, list) else []), listed.get('more') is True


# ── Which jobs are the same erasure, and later ────────────────────────────────────────────────────────────────────

def _same_scope(job: Mapping[str, Any], other: Mapping[str, Any]) -> bool:
    return _text(job, 'workspace_id') == _text(other, 'workspace_id')


def _same_erasure(job: Mapping[str, Any], other: Mapping[str, Any]) -> bool:
    return (_string(other, 'value_hash') == _string(job, 'value_hash') and _field(other) == _field(job)
            and _text(other, 'source') == _text(job, 'source') and _same_scope(job, other))


def _is_later_completed(job: Mapping[str, Any], later: Mapping[str, Any]) -> bool:
    """Whether ``later`` is a completed job of ``job``'s scope started after ``job`` ended."""
    finished = _text(job, 'finished_at')
    return (_status(later) == 'completed' and finished is not None and _string(later, 'created_at') > finished
            and _same_scope(job, later))


def _email_without_source(job: Mapping[str, Any]) -> bool:
    return _field(job) == 'email' and _text(job, 'source') is None


# ── The follow-ups ────────────────────────────────────────────────────────────────────────────────────────────────

def _kept_again(job: Mapping[str, Any], jobs: Sequence[Mapping[str, Any]]) -> bool:
    kept = _count(job, 'participant_index_rows_kept')
    return kept > 0 and any(
        _is_later_completed(earlier, job) and _status(earlier) == 'completed' and _same_erasure(job, earlier)
        and _count(earlier, 'participant_index_rows_kept') > 0 for earlier in jobs)


def _participant_steps(job: Mapping[str, Any], jobs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    malformed = _count(job, 'participant_guards_malformed')
    if malformed > 0:
        return [{'kind': 'malformedRows', 'malformed': malformed}]
    kept = _count(job, 'participant_index_rows_kept')
    if _kept_again(job, jobs):
        return [{'kind': 'indexRowsKeptAgain', 'kept': kept}]
    return [] if _flag(job, 'participants_complete') is True else [{'kind': 'participants', 'kept': kept}]


def _directory_step(walked: bool | None, complete: bool | None, accounts: int, rerun: str,
                    verified: str) -> dict[str, Any] | None:
    if complete is not False:
        return None
    if walked is True and accounts > 0:
        return {'kind': verified, 'accounts': accounts}
    return {'kind': rerun}


def _directory_steps(job: Mapping[str, Any]) -> list[dict[str, Any]]:
    memory = _directory_step(_flag(job, 'agent_memory_walked'), _flag(job, 'agent_memory_complete'),
                             _count(job, 'agent_memory_accounts_not_erased'), 'agentMemory', 'agentMemoryAccounts')
    ballots = _directory_step(_flag(job, 'board_ballots_walked'), _flag(job, 'board_ballots_complete'),
                              _count(job, 'board_ballots_accounts_not_erased'), 'boardBallots', 'boardBallotsAccounts')
    if (memory is not None and memory['kind'] == 'agentMemoryAccounts'
            and ballots is not None and ballots['kind'] == 'boardBallotsAccounts'):
        return [{'kind': 'unverifiedAccounts', 'accounts': max(memory['accounts'], ballots['accounts'])}]
    return [step for step in (memory, ballots) if step is not None]


def _run_steps(job: Mapping[str, Any]) -> list[dict[str, Any]]:
    if _flag(job, 'engineering_runs_complete') is not False:
        return []
    steps: list[dict[str, Any]] = []
    if (under_way := _count(job, 'engineering_runs_under_way')) > 0:
        steps.append({'kind': 'engineeringRuns', 'runs': under_way})
    if (held := _count(job, 'engineering_runs_held_by_child')) > 0:
        holding = _kept(job, 'engineering_runs_holding')
        steps.append({'kind': 'engineeringRunsHeld', 'runs': held, 'holding': holding[0] if holding else [],
                      'more': bool(holding and holding[1])})
    return steps


def _email_steps(job: Mapping[str, Any], jobs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    if not _email_without_source(job):
        return []
    projects = ([{'kind': 'deploymentProjects'}] if _text(job, 'workspace_id') is None and (
        _flag(job, 'deployment_projects_walked') is not True or _flag(job, 'pins_walked') is not True) else [])
    return [*_participant_steps(job, jobs), *projects, *_directory_steps(job), *_run_steps(job)]


def _has_files_to_review(job: Mapping[str, Any]) -> bool:
    lists = [listed for name in _KEPT_LISTS if (listed := _kept(job, name)) is not None]
    return any(keys or more for keys, more in lists) or _count(job, 'product_docs_not_checked') > 0


# ── What later jobs resolved ──────────────────────────────────────────────────────────────────────────────────────

def _participants_done(later: Mapping[str, Any]) -> bool:
    return (_flag(later, 'participants_complete') is True and _count(later, 'participant_guards_malformed') == 0
            and _count(later, 'participant_index_rows_kept') == 0)


def _true(name: str) -> Callable[[Mapping[str, Any]], bool]:
    return lambda later: _flag(later, name) is True


PROOF: Final[Mapping[str, Callable[[Mapping[str, Any]], bool]]] = {
    'malformedRows': _participants_done,
    'indexRowsKeptAgain': _participants_done,
    'participants': _participants_done,
    'deploymentProjects': lambda later: (_flag(later, 'deployment_projects_walked') is True
                                         and _flag(later, 'pins_walked') is True),
    'agentMemory': _true('agent_memory_complete'),
    'agentMemoryAccounts': _true('agent_memory_complete'),
    'boardBallots': _true('board_ballots_complete'),
    'boardBallotsAccounts': _true('board_ballots_complete'),
    'unverifiedAccounts': lambda later: (_flag(later, 'agent_memory_complete') is True
                                         and _flag(later, 'board_ballots_complete') is True),
    'engineeringRuns': _true('engineering_runs_complete'),
    'engineeringRunsHeld': _true('engineering_runs_complete'),
}


def _made_lineage(later: Mapping[str, Any]) -> bool:
    return (_flag(later, 'lineage_owed_replayed') is True
            or (_registries(later) == 'complete' and _flag(later, 'lineage_owed') is not True))


def _owed_to_operator(job: Mapping[str, Any]) -> bool:
    reason = _owed_reason(job)
    if reason is not None:
        return reason != lineage_owed.OWED_FAILED_BEFORE_MARKS
    return _registries(job) != 'complete'


def _off_the_owed_row(job: Mapping[str, Any], owed_runs: Collection[str] | None) -> bool:
    """The deployment's owed row (read whole, ``owed_runs``) no longer lists this deployment job: a later run made
    its marks. Never proof for a workspace's job, nor without the row."""
    return owed_runs is not None and _text(job, 'workspace_id') is None and _string(job, 'job_id') not in owed_runs


def _resolve(job: Mapping[str, Any], jobs: Sequence[Mapping[str, Any]], email: Sequence[Mapping[str, Any]],
             owed_runs: Collection[str] | None) -> list[str]:
    if _status(job) in _LIVE:
        return []
    later = [other for other in jobs if _is_later_completed(job, other)]
    code = _owed_reason(job)
    out: list[str] = []
    if (_flag(job, 'lineage_owed') is True and code is not None and code != lineage_owed.OWED_OWE_FAILED
            and (any(_made_lineage(other) for other in later) or _off_the_owed_row(job, owed_runs))):
        out.append('lineage')
    if _status(job) != 'completed':
        return out
    again = [other for other in later if _same_erasure(job, other)]
    for step in email:
        proof = PROOF.get(str(step['kind']))
        if proof is not None and any(proof(other) for other in again):
            out.append(str(step['kind']))
    return out


# ── The report ────────────────────────────────────────────────────────────────────────────────────────────────────

def _outcome(job: Mapping[str, Any], steps: Sequence[Mapping[str, Any]]) -> str:
    status = _status(job)
    if status != 'completed':
        return status
    kinds = {str(step['kind']) for step in steps}
    if kinds & OPERATOR_KINDS or ('lineageOwed' in kinds and _owed_to_operator(job)):
        return 'operator'
    if kinds & RERUN_KINDS:
        return 'rerun'
    if kinds & VERIFIED_ADDRESS_KINDS:
        return 'verifiedAddress'
    if 'filesToReview' in kinds:
        return 'filesToReview'
    return 'lineageOwed' if 'lineageOwed' in kinds else 'completed'


def _completed_steps(job: Mapping[str, Any], email: Sequence[dict[str, Any]],
                     resolved: Sequence[str]) -> list[dict[str, Any]]:
    malformed_ids = _count(job, 'project_ids_malformed')
    ids = [{'kind': 'malformedProjectIds', 'ids': malformed_ids}] if malformed_ids > 0 else []
    open_steps = [step for step in email if step['kind'] not in resolved]
    files = [{'kind': 'filesToReview'}] if _has_files_to_review(job) else []
    return [*ids, *open_steps, *files]


def _owed_step(job: Mapping[str, Any]) -> dict[str, Any]:
    code = _owed_reason(job)
    return {'kind': 'lineageOwed', **({'code': code} if code is not None else {}),
            'reason': _text(job, 'incomplete_reason') or ''}


def job_report(job: Mapping[str, Any], jobs: Sequence[Mapping[str, Any]] = (),
               owed_runs: Collection[str] | None = None) -> dict[str, Any]:
    """``job``'s report among ``jobs`` (its scope's, ``job`` included or not): ``steps`` (in the order the panel lists
    them), ``resolved`` (what a later job, or the owed row, proved done), ``rerun_done`` and ``outcome``.
    ``owed_runs``: the runs the deployment's owed row lists, when it was read whole (``owed_row_runs``)."""
    status = _status(job)
    if status in _LIVE:
        return {'steps': [], 'resolved': [], 'rerun_done': False, 'outcome': status}
    email = _email_steps(job, jobs) if status == 'completed' else []
    resolved = _resolve(job, jobs, email, owed_runs)
    owed = [_owed_step(job)] if _flag(job, 'lineage_owed') is True and 'lineage' not in resolved else []
    done = _completed_steps(job, email, resolved) if status == 'completed' else []
    steps = [*owed, *done] if owed and _owed_to_operator(job) else [*done, *owed]
    rerun_done = (any(kind != 'lineage' and kind in _RERUN_DONE_KINDS for kind in resolved)
                  and not any(step['kind'] in _RERUN_DONE_KINDS for step in steps))
    return {'steps': steps, 'resolved': resolved, 'rerun_done': rerun_done, 'outcome': _outcome(job, steps)}


def owed_row_runs(row: Mapping[str, Any] | None) -> frozenset[str] | None:
    """The runs the deployment's owed row lists, when it is complete proof of who still owes: none listed when the row
    is absent (nothing ever owed), the list when it keeps every run (no ``runs_more``), else None (no proof)."""
    if row is None:
        return frozenset()
    if row.get('runs_more') is True:
        return None
    runs = row.get('runs')
    return frozenset(str(run) for run in runs) if isinstance(runs, list) else frozenset()


def owed_lineage_view(row: Mapping[str, Any] | None) -> dict[str, Any]:
    """What ``GET /settings/erasure`` says of the deployment's owed lineage (8.00.00): whether a run owes it, how many
    sources and runs are owed, whether the row dropped older runs, and when it last changed (a replay empties it)."""
    row = row or {}
    sources, runs = row.get('sources'), row.get('runs')
    updated = row.get('updated_at')
    return {'owing': isinstance(sources, list) and bool(sources),
            'sources': len(sources) if isinstance(sources, list) else 0,
            'runs': len(runs) if isinstance(runs, list) else 0,
            'runs_more': row.get('runs_more') is True,
            'updated_at': updated if isinstance(updated, str) else None}
