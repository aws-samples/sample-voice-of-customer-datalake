"""A reviewed operator run (M4, docs/multi-workspace.md "Rollback, the 30 days, the cleanup and the discard"): a dry
run's report, a second person's review, then an apply of exactly what was reviewed.

The discard (migrate_discard.py) uses it; M4's cleanup and expire_processed.py (7.478.00, which defers its review to this
gate) are to import it, so each reviewed command checks the same way:

1. its dry run writes the report (``write_report``): JSON, sorted keys, and the report's sha256 beside it in the file
   ``<report>.sha256``, so the reviewer reviews one fixed text;
2. its apply is refused (``check_apply``, ``ApplyRefused`` naming why) unless the report given with ``--report`` still
   hashes to the sha256 its dry run wrote and to the one the reviewer recorded in the review's ticket
   (``--report-sha256``), the dry run it records is for the same command and target, ``--reviewer``
   is the review's ticket id (``CR-1234``: shared/legal_basis.py ``required_review_ticket``; never a person's name,
   since the record is kept for good) and not the operator, and ``--legal-basis`` says why (TENETS.md D5: the run
   states its basis, kept on its record; ``required_legal_basis``'s rule and limit). That a second person reviewed is
   the ticket's to show: the code cannot tell two people apart;
3. the run's record (``run_record``) keeps the report's sha256, the reviewer, the operator and the basis, never the
   report's content (its counts may name partitions).

The maintainers' approval of a first real run is the runbook's, not this module's.
"""
from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

# lambda/ is on sys.path: the entry script's script_paths puts it there, and the tests run in it.
from shared.legal_basis import required_legal_basis, required_review_ticket

__all__ = ['ApplyRefused', 'ReviewedApply', 'check_apply', 'report_digest', 'run_record', 'write_report']

#: The suffix of the file holding a report's sha256, beside the report.
DIGEST_SUFFIX: Final = '.sha256'
#: The report's own fields this module reads back: what command and target it was the dry run of.
COMMAND_FIELD: Final = 'command'
TARGET_FIELD: Final = 'target'


class ApplyRefused(Exception):
    """An apply that does not match its reviewed dry run; its message says what to do."""


@dataclass(frozen=True)
class ReviewedApply:
    """An apply's reviewed inputs, as checked: the report's sha256, the people and the basis."""

    report_sha256: str
    reviewer: str
    operator: str
    legal_basis: str


def _canonical(report: Mapping[str, Any]) -> bytes:
    return json.dumps(report, sort_keys=True, indent=2, ensure_ascii=False, default=str).encode('utf-8') + b'\n'


def report_digest(text: bytes) -> str:
    """The sha256 of a report's exact bytes, hex."""
    return hashlib.sha256(text).hexdigest()


def _new_file(path: Path, data: bytes) -> None:
    """``data`` in a new file readable by its operator alone (0600), as M1's reports: a file or a link already there
    is refused (``FileExistsError``, an OSError), never written through or over."""
    handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(handle, 'wb') as out:
        out.write(data)


def write_report(path: Path, report: Mapping[str, Any], *, command: str, target: str) -> str:
    """Write a dry run's ``report`` (naming its ``command`` and ``target``) to ``path`` and its sha256 to
    ``<path>.sha256``, each a new file (``_new_file``); the sha256. The report first, then its sha256: a run refused at
    either removes the report it wrote (8.00.00 review), so no file of its own blocks the next dry run."""
    text = _canonical({**report, COMMAND_FIELD: command, TARGET_FIELD: target})
    digest = report_digest(text)
    _new_file(path, text)
    try:
        _new_file(path.with_name(path.name + DIGEST_SUFFIX), (digest + '\n').encode('utf-8'))
    except OSError:
        path.unlink(missing_ok=True)
        raise
    return digest


def _person(name: object) -> str:
    return ' '.join(str(name or '').split()).casefold()


def check_apply(report_path: Path, *, command: str, target: str, reviewer: str | None, operator: str | None,
                legal_basis: str | None, reviewed_sha256: str | None) -> ReviewedApply:
    """The apply's reviewed inputs, or ``ApplyRefused``: the report and its sha256 file exist and agree, the sha256
    the reviewer recorded in the review's ticket (``reviewed_sha256``, ``--report-sha256``) is the report's own (the
    file beside it only proves the report unchanged since its dry run; this ties the apply to what was reviewed), it
    is the dry run of this ``command`` on this ``target``, a reviewer other than the operator, and a legal basis."""
    digest_path = report_path.with_name(report_path.name + DIGEST_SUFFIX)
    if not report_path.is_file() or not digest_path.is_file():
        raise ApplyRefused(f'no reviewed dry run at {report_path}: run the dry run first, then have it reviewed')
    text = report_path.read_bytes()
    # Hex in either case on both sides (the ticket's and the file's), compared folded: one rule for the two.
    written = digest_path.read_text(encoding='utf-8').strip().casefold()
    if report_digest(text) != written:
        raise ApplyRefused('the report changed since its dry run wrote it: run the dry run again and have the new '
                           'report reviewed')
    if str(reviewed_sha256 or '').strip().casefold() != written:
        raise ApplyRefused("--report-sha256 is the sha256 the review's ticket records, and it is not this report's: "
                           'apply the report that was reviewed, or have this one reviewed')
    try:
        report = json.loads(text)
    except ValueError as error:
        raise ApplyRefused('the report is not a dry run report: run the dry run again') from error
    if not isinstance(report, dict) or report.get(COMMAND_FIELD) != command or report.get(TARGET_FIELD) != target:
        raise ApplyRefused(f'the report is not the dry run of {command} on {target}: run that dry run and have it '
                           'reviewed')
    if not _person(operator):
        raise ApplyRefused("the caller's identity could not be read (STS): check the AWS session and run it again")
    if not _person(reviewer) or _person(reviewer) == _person(operator):
        raise ApplyRefused("--reviewer is the review's ticket id: the second person's review of the report, not the "
                           'operator')
    try:
        ticket = required_review_ticket(reviewer, '--reviewer')
    except ValueError as error:
        raise ApplyRefused(str(error)) from error
    basis = ' '.join(str(legal_basis or '').split())
    if not basis:
        raise ApplyRefused('--legal-basis says why this run deletes what it deletes (TENETS.md D5)')
    try:
        basis = required_legal_basis(basis, '--legal-basis')
    except ValueError as error:
        raise ApplyRefused(str(error)) from error
    return ReviewedApply(report_sha256=written, reviewer=ticket, operator=' '.join(str(operator).split()),
                         legal_basis=basis)


def run_record(applied: ReviewedApply) -> dict[str, str]:
    """What a reviewed apply keeps on its run's record: the report's sha256, the people and the basis, never the
    report's content."""
    return {'report_sha256': applied.report_sha256, 'reviewer': applied.reviewer, 'operator': applied.operator,
            'legal_basis': applied.legal_basis}
