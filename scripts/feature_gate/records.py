"""A reviewed record: an item's decision.md (a change the base branch's registry would refuse) or exemption.md; and
an item's live-verdict.md (the live check that closes a reviewed live-only exemption's e2e layer, below).

The two reviewed records live in the item's verdict folder and are written like a verdict (verdict.py): front matter ``item``, ``change``,
``proposed_by``, ``reviewer``, ``sha``, ``tree``, then a ``## Reasons`` section. The reviewer is another session than
the one that proposed the change (no shared root), and the sha a commit HEAD descends from (gitio.py); a decision
that covers a change against the base branch also descends from the base branch's commit, so a record never carries
over to a later change of the same words. ``tree`` is informational (the staged tree the reviewer saw). The
``change`` is the program's own words for it, so a record holds for exactly one change:

  decision   ``kind feature -> plumbing``, ``status done -> planned`` (joined by ``; `` when both),
             ``removed``, ``refine -> 7.44.01/a (feature), 7.44.01/b (plumbing)``
  exemption  ``exemption <layer> <kind> <first 12 hex digits of sha256 of its reason>``

``propose-change`` writes a decision record with its proposer and reasons; ``review-change`` fills in its reviewer,
sha and tree (cli.py).

THE LIVE VERDICT (live-verdict.md, beside them; ``live-verdict`` writes it) names the live check that ran the item's
flow on a deployment: front matter ``item``, ``change`` (the exemption's words above, so the record holds for exactly
that exemption: an exemption edited after it is a new one), ``run`` (the live run's id), ``sha`` (the 40 hex digits of
the deployed commit: a commit of the repository that holds the item's release, not only on HEAD's line, since the deploy
may be of another branch), ``time`` (``YYYY-MM-DDTHH:MM:SSZ``, UTC), ``evidence`` (a repository path to the run's
output, a file git holds in its index, tracked or staged), ``result`` (``pass``: nothing else closes anything) and
``recorded_by`` (a session id, never one sharing its root with the exemption's proposer), then a ``## Reasons`` section
(the rules against the repository and the exemption are checks.live_verdict_problems). It closes only the e2e layer, and only of a reviewed live-only exemption of the e2e layer or
all (ratchet.py); a record that does not hold, or one beside any other exemption, is a problem on the item.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path

from . import registry, verdict

DECISION = 'decision.md'
EXEMPTION = 'exemption.md'
LIVE_VERDICT = 'live-verdict.md'
FRONT = ('item', 'change', 'proposed_by', 'reviewer', 'sha', 'tree')
LIVE_FRONT = ('item', 'change', 'run', 'sha', 'time', 'evidence', 'result', 'recorded_by')
LIVE_RESULT = 'pass'   # the one result that closes anything
TIME_RE = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z')


def exemption_change(ex: dict[str, object]) -> str:
    reason = hashlib.sha256(str(ex.get('reason', '')).encode('utf-8')).hexdigest()[:12]
    return f'exemption {ex.get("layer")} {ex.get("kind")} {reason}'


def retire_name(test_id: str) -> str:
    """The record that lets a rejected test leave the registry (its change: ``retire <test id>``)."""
    return f'retire-{hashlib.sha256(test_id.encode("utf-8")).hexdigest()[:12]}.md'


def rewrite_name(test_id: str) -> str:
    """The record that clears the rewrite bar after two REJECTs (its change: ``rewrite <test id>``)."""
    return f'rewrite-{hashlib.sha256(test_id.encode("utf-8")).hexdigest()[:12]}.md'


def _write(root: Path, rel: str, keys: tuple[str, ...], front: dict[str, str], reasons: str) -> None:
    lines = ['---', *[f'{key}: {front.get(key, "")}' for key in keys], '---', '', '## Reasons', '', reasons.strip(), '']
    registry.write_file(root / rel, '\n'.join(lines), root=root)


def write(root: Path, rel: str, front: dict[str, str], reasons: str) -> None:
    _write(root, rel, FRONT, front, reasons)


def sign(root: Path, rel: str, front: dict[str, str]) -> str:
    """Write ``front`` as the record's front matter and leave every line after it exactly as it was (a reviewer's own
    ``## Review`` beside the proposer's ``## Reasons``, say), so signing a record never drops or moves a section. The
    front matter ends where verdict.parse ends it (the first line after the opening one that is ``---`` once
    stripped, so a closing ``--- `` too), never at a later ``---`` rule in the body. Returns the record's text as it
    was read, for a refused review to put back (``restore``). The text is read and written with LF line endings, as
    the gate always wrote its records: a CRLF record comes back LF."""
    old = (root / rel).read_text(encoding='utf-8')
    lines = old.split('\n')
    stripped = [ln.strip() for ln in lines]
    if not lines or stripped[0] != '---' or '---' not in stripped[1:]:
        raise ValueError(f'{rel}: no front matter to sign')
    end = 1 + stripped[1:].index('---')
    block = ['---', *[f'{key}: {front.get(key, "")}' for key in FRONT], '---']
    registry.write_file(root / rel, '\n'.join([*block, *lines[end + 1:]]), root=root)
    return old


def restore(root: Path, rel: str, text: str) -> None:
    """Put a record back as ``sign`` read it (LF line endings)."""
    registry.write_file(root / rel, text, root=root)


def write_live(root: Path, rel: str, front: dict[str, str], reasons: str) -> None:
    _write(root, rel, LIVE_FRONT, front, reasons)


def read(root: Path, rel: str) -> verdict.Verdict | None:
    v, _ = _read(root, rel)
    return v


def _read(root: Path, rel: str) -> tuple[verdict.Verdict | None, list[str]]:
    v, error = verdict.read_file(root, rel, 'record')
    return v, [error] if error else []


def _who(front: dict[str, str], proposer: str | None, reviewer: str | None) -> list[str]:
    out = []
    got_proposer, got_reviewer = front.get('proposed_by', ''), front.get('reviewer', '')
    if proposer is not None and got_proposer != proposer:
        out.append(f"the record's proposer {got_proposer} is not {proposer}")
    if reviewer is not None and got_reviewer != reviewer:
        out.append(f"the record's reviewer {got_reviewer} is not the session {reviewer}")
    if not registry.is_session(got_proposer) or not registry.is_session(got_reviewer):
        out.append('the record names its proposer and its reviewer by session id')
    elif registry.session_root(got_reviewer) == registry.session_root(got_proposer):
        out.append(f"the reviewer {got_reviewer} shares the proposer {got_proposer}'s root: another session reviews it")
    return out


def problems(root: Path, rel: str, *, item_id: str, change: str, proposer: str | None = None,
             reviewer: str | None = None) -> tuple[list[str], dict[str, str]]:
    """Why the record does not hold for this item and change, and its front matter."""
    v, out = _read(root, rel)
    if v is None:
        return out, {}
    front = v.front
    out = [f'{rel}: missing {key}' for key in FRONT if not front.get(key)]
    if front.get('item') != item_id:
        out.append(f'the record {rel} names {front.get("item")}, not {item_id}')
    if front.get('change') != change:
        out.append(f'the record {rel} says {front.get("change")!r}, not {change!r}')
    out += _who(front, proposer, reviewer)
    if 'sha' in front and not registry.is_sha(front['sha']):
        out.append(f"the record's sha {front['sha']!r} is not a commit sha")
    if 'tree' in front and not registry.TREE_RE.fullmatch(front['tree']):
        out.append(f"the record's tree {front['tree']!r} is not a tree id (git write-tree)")
    if not v.sections.get('Reasons'):
        out.append(f'{rel}: Reasons: empty')
    return out, front


# ---- the live verdict ----

def read_live(root: Path, rel: str) -> tuple[dict[str, str], str, str | None]:
    """(the live verdict's front matter, its reasons, why it cannot be read: a link, not a file, malformed)."""
    v, error = verdict.read_file(root, rel, 'live verdict')
    return (v.front, v.sections.get('Reasons', ''), None) if v is not None else ({}, '', error)


def is_utc_time(value: str) -> bool:
    """``YYYY-MM-DDTHH:MM:SSZ``, a real date and time (``2026-13-01T00:00:00Z`` is none)."""
    if not TIME_RE.fullmatch(value):
        return False
    try:
        datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return False
    return True


def _live_format(front: dict[str, str]) -> list[str]:
    out = []
    sha, time, evidence = front.get('sha', ''), front.get('time', ''), front.get('evidence', '')
    if sha and not registry.TREE_RE.fullmatch(sha):
        out.append(f'the sha {sha!r} is not a full commit sha (40 hex digits: the deployed commit)')
    if time and not is_utc_time(time):
        out.append(f'the time {time!r} is not an ISO-8601 UTC time (YYYY-MM-DDTHH:MM:SSZ)')
    if evidence and not verdict.normal_path(evidence):
        out.append(f'the evidence {evidence!r} is not a repository path (relative, no .., ./, // or leading /)')
    if front.get('result') and front['result'] != LIVE_RESULT:
        out.append(f"the result is {front['result']!r}: only a passing live check (result: {LIVE_RESULT}) closes the "
                   'e2e layer')
    if front.get('recorded_by') and not registry.is_session(front['recorded_by']):
        out.append(f"recorded_by {front['recorded_by']!r} is not a session id")
    return out


def live_problems(front: dict[str, str], reasons: str, *, rel: str, item_id: str, change: str) -> list[str]:
    """Why a live verdict's own words do not hold for this item and exemption (its sha and evidence are checked
    against the repository by checks.live_verdict_problems)."""
    out = [f'{rel}: missing {key}' for key in LIVE_FRONT if not front.get(key)]
    if front.get('item') != item_id:
        out.append(f'the record {rel} names {front.get("item")}, not {item_id}')
    if front.get('change') != change:
        out.append(f'the record {rel} says {front.get("change")!r}, not {change!r}: it holds for the exemption it '
                   'was recorded for (run the live check again and record it)')
    out += _live_format(front)
    if not reasons.strip():
        out.append(f'{rel}: Reasons: empty')
    return out
