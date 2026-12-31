"""3h-M3, the cut-over's checks composed (7.603.00, pieces 5d-1 and 5d-2; docs/multi-workspace.md, "The cut-over
mark", steps 3 and 7): the verify ``run_step`` is given (``verify``), and step 7's last check and the participants'
re-read ``OpeningSteps`` are given (``last_check``, ``reread``), each from the parts that exist, each run on the held store under the run's one hold (its renewal the
run's, as ``holder``), read-only but for the objects' read-back's own checkpoints (a stopped read resumes) and the last
check's own carries.

**The verify** (step 3, before the mark): default's rows (migration_verify.py ``verify_rows``), its projects
(``verify_projects``), its members (``verify_members``), its one-record steps (``verify_settings``), the copies whose
source is gone (``verify_objects_gone``), then the objects' bytes (migration_readback.py ``verify_objects``), in that
order. Ready, its summary is the parts' summaries merged as the mark keeps it (migrate_mark.py ``summary_of``): a
part's count by family (``objects_expired``) as its total, any other value as it is (one that is no count nor digest
refuses the mark by name, ``summary_invalid``, never a nought in its place); a name two parts both answer refuses
(``summary_collides``), never one count over another in a mark kept for good. The first part not ready is the
verify's answer, named by ``verify_step``.

**The last check** (step 7, after the mark, before ``open_writes``): the deployment's rows again (migration_last_check.py
``last_check_rows``: an unsubscribe since carried), its members (``last_check_members``), then the MCP tokens and
grants (migration_last_check_tokens.py ``last_check_tokens``: a revoke since carried), in that order. Ready, the
parts' notes and carries are kept in its answer, each under its part (the close takes its status; the run's
report keeps codes only); the first part not ready is the answer, named by ``last_check_step``, a name the opening's
stop keeps.

An AWS error in a part (a ClientError or a BotoCoreError) is that check's ``error`` answer, its code and part named:
the run's own error (exit 2), never a refusal."""
from __future__ import annotations

import sys
from collections.abc import Callable, Mapping
from functools import partial
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))   # this folder

import migrate_copy as m2  # this folder: M2's steps, their store
import migration_last_check as last_check  # this folder: step 7's rows and members
import migration_last_check_tokens as last_tokens  # this folder: step 7's tokens and grants
import migration_readback as readback  # this folder: the objects' bytes
import migration_routes as routes  # this folder: the routes' store
import migration_verify as verify  # this folder: the verify's parts
from botocore.exceptions import BotoCoreError, ClientError

#: A part: the held store, default's id and the hold's renewal given, its answer (``status`` ready or not).
Part = Callable[[m2.Store, str, Callable[[], bool]], Mapping[str, Any]]

ERROR: Final = m2.m1.ERROR
SUMMARY_COLLIDES: Final = 'summary_collides'
#: The last check's parts' answers kept beside ``ready`` (their notes and carries), each under its part.
KEPT: Final = ('carried', 'matched_in_default', 'gone_both_sides', 'members_removed_in_default')


def verify_parts(*, at: str) -> tuple[tuple[str, Part], ...]:
    """The verify's parts, in order (the module docstring), at the run's time ``at``."""
    return (('rows', partial(verify.verify_rows, at=at)), ('projects', verify.verify_projects),
            ('members', verify.verify_members), ('settings', verify.verify_settings),
            ('objects_gone', verify.verify_objects_gone), ('objects', partial(readback.verify_objects, at=at)))


def last_check_parts(routes_store: routes.Store, key: Callable[[str], bytes], *, at: str,
                     max_pages: int = routes.MAX_PAGES) -> tuple[tuple[str, Part], ...]:
    """Step 7's last check's parts, in order (the module docstring), at the run's time ``at``; the tokens' on the
    routes' store with default's migration key (``key``, step 5's) and (8.00.00 review) the page cap step 5's routes
    walked the same partition with (``max_pages``, M1's ``--max-pages``), so a check never stops short of a route."""
    def tokens(_held: m2.Store, ws: str, renew: Callable[[], bool]) -> Mapping[str, Any]:
        return last_tokens.last_check_tokens(routes_store, ws, key(ws), renew, max_pages=max_pages)

    return (('rows', partial(last_check.last_check_rows, at=at)), ('members', last_check.last_check_members),
            ('tokens', tokens))


#: The participants' copy step (migrate_copy.py ``COPY_STEPS``): the one one-click unsubscribe writes.
PARTICIPANTS_STEP: Final = 'participants'


def reread_participants(held: m2.Store, holder: str, default: str, *, at: str) -> dict[str, Any]:
    """The participants read again right before step 7 marks itself begun (voc-lead's 17:24 of 12-15): step 7's rows
    check on the participants' table alone (migration_last_check.py ``last_check_rows``: an unsubscribe since the
    last check carried and named, any other difference a stop), the hold renewed as ``holder``; an AWS error the
    run's own."""
    renew = partial(held.renew_lock, holder)
    try:
        return last_check.last_check_rows(held, default, renew, at=at,
                                          steps={PARTICIPANTS_STEP: m2.COPY_STEPS[PARTICIPANTS_STEP]})
    except (ClientError, BotoCoreError) as error:
        return {'status': ERROR, 'error_code': str(m2.m1.s0.error_code(error))}


def _run(parts: tuple[tuple[str, Part], ...], held: m2.Store, holder: str, default: str,
         step_name: str) -> tuple[dict[str, Any] | None, list[tuple[str, Mapping[str, Any]]]]:
    """Each part in order on the held store, the hold renewed as ``holder``: the first answer not ready (named by
    ``step_name``) or None, and every ready answer by its part."""
    renew = partial(held.renew_lock, holder)
    ready: list[tuple[str, Mapping[str, Any]]] = []
    for name, part in parts:
        answer = verify.part_answer(part, held, default, renew, field=step_name, name=name)
        if answer.get('status') != verify.READY:
            return {**answer, step_name: name}, ready
        ready.append((name, answer))
    return None, ready


def verify_all(held: m2.Store, holder: str, default: str, *, at: str,
               parts: tuple[tuple[str, Part], ...] | None = None) -> dict[str, Any]:
    """The module docstring's verify of default ``default``: ready with the parts' summaries merged (the mark's
    summary), or the first part's answer, named by ``verify_step``."""
    stopped, ready = _run(parts if parts is not None else verify_parts(at=at), held, holder, default, 'verify_step')
    if stopped is not None:
        return stopped
    summary: dict[str, object] = {}
    for name, answer in ready:
        for entry, value in (answer.get('summary') or {}).items():
            if entry in summary:
                return {'status': verify.REFUSED, 'reason': SUMMARY_COLLIDES, 'verify_step': name}
            summary[entry] = _count(value)
    return {'status': verify.READY, 'summary': summary}


def _is_count(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _count(value: object) -> object:
    """A part's summary entry as the mark keeps it: a count by family (every value a count) as its total; anything
    else as it is, for the mark's own rule to judge (migrate_mark.py ``summary_of``: a value that is no count nor
    digest refuses the mark by name, ``summary_invalid``, never a silent nought in a mark kept for good)."""
    if isinstance(value, Mapping) and all(_is_count(each) for each in value.values()):
        return sum(value.values())
    return value


def last_check_all(held: m2.Store, holder: str, default: str, *, parts: tuple[tuple[str, Part], ...]) -> dict[str, Any]:
    """The module docstring's last check of default ``default``: ready with each part's summary and its notes and
    carries, or the first part's answer, named by ``last_check_step``."""
    stopped, ready = _run(parts, held, holder, default, 'last_check_step')
    if stopped is not None:
        return stopped
    return {'status': verify.READY,
            'summary': {name: answer.get('summary', {}) for name, answer in ready},
            **{name: {kept: answer[kept] for kept in KEPT if kept in answer}
               for name, answer in ready if any(kept in answer for kept in KEPT)}}
