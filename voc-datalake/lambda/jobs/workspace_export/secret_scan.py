"""The engineering data an export writes, scanned for secrets first (8.00.00, W7d; "never export a credential").

The engineering agents keep no credential in their rows (the connections' secrets are SSM parameters, never read
here), and a session redacts its transcript as it writes it (engineering/runtime/harness/transcript.py). The export
scans again, before anything is written to the zip, with the same patterns (engineering/quality_gate/text.py
``redact``: cloud access key ids, GitHub and GitLab tokens, private key blocks, a quoted or bare value under a
secret-like name, a bearer token), so a transcript written before that redaction, or a row a model's text reached,
carries none either:

* every engineering row (voc-engineering's, engineering.py, and the agents' own rows in voc-agents,
  engineering_agents.py): every text value redacted (``scanned_row``); the voc-agents rows, which describe the
  repositories' credentials (a connection's, a GitHub App's), also lose each nested key whose name looks like a
  secret's (project_fields.py ``scrubbed``, the projects' rule: ``secret_names``);
* every transcript among the engineering objects (a key under a ``/_transcripts/`` folder, transcript.py's
  ``voc-transcript/1`` JSONL chunks): read whole, decoded as UTF-8 and redacted (``scanned_transcript``). One that is
  not UTF-8, or larger than ``MAX_SCANNED_BYTES``, cannot be scanned and is not exported (listed, ``NOT_SCANNED``).

What was redacted is counted, never quoted: ``REDACTED_COUNT`` (a text value or a transcript's match each) and
``REFUSED_NAMES_COUNT`` (a key left out), in the manifest's ``engineering.secret_scan``.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from engineering.quality_gate.text import REDACTED, redact
from jobs.workspace_export.project_fields import scrubbed

__all__ = ['MAX_SCANNED_BYTES', 'NOT_SCANNED', 'REDACTED_COUNT', 'TRANSCRIPT_NOT_SCANNED', 'is_transcript',
           'scanned_row', 'scanned_transcript', 'secret_scan_section']

#: The counts' names in the run's counts (the manifest's ``engineering.secret_scan``).
REDACTED_COUNT: Final = 'engineering_secrets_redacted'
REFUSED_NAMES_COUNT: Final = 'engineering_secret_named_fields_refused'
#: Why a transcript is listed as not included (beside objects.py's ``not_included`` reasons), and what it says.
NOT_SCANNED: Final = 'not_scanned'
TRANSCRIPT_NOT_SCANNED: Final = ('A session transcript that could not be scanned for credentials (not UTF-8, or over '
                                 '64 MiB) is not exported.')
#: The largest transcript read whole to be scanned (a session's chunk is far smaller: transcript.py cuts each text).
MAX_SCANNED_BYTES: Final = 64 * 1024 * 1024
#: A transcript's folder, as runtime/checkpoints.py ``artifact_prefix`` names it.
_TRANSCRIPTS: Final = '/_transcripts/'


def is_transcript(key: str) -> bool:
    """Whether an engineering object's key is a session transcript's."""
    return _TRANSCRIPTS in key


def _redacted(value: Any) -> tuple[Any, int]:
    """``value`` with every text in it redacted, and how many texts changed."""
    if isinstance(value, str):
        cleaned = redact(value)
        return cleaned, int(cleaned != value)
    if isinstance(value, Mapping):
        shown = {name: _redacted(inner) for name, inner in value.items()}
        return {name: inner for name, (inner, _) in shown.items()}, sum(count for _, count in shown.values())
    if isinstance(value, list | tuple):
        listed = [_redacted(inner) for inner in value]
        return [inner for inner, _ in listed], sum(count for _, count in listed)
    return value, 0


def scanned_row(row: Mapping[str, Any], *, secret_names: bool = False) -> tuple[dict[str, Any], dict[str, int]]:
    """``row`` as the export writes it: every text redacted and, with ``secret_names``, the keys named like a
    secret's left out at any depth; and the counts it adds (only the ones above zero)."""
    kept, refused = scrubbed(dict(row)) if secret_names else (dict(row), 0)
    cleaned, redacted = _redacted(kept)
    tally = {name: count for name, count in ((REDACTED_COUNT, redacted), (REFUSED_NAMES_COUNT, refused)) if count}
    return cleaned, tally


def scanned_transcript(body: bytes) -> tuple[bytes, int] | None:
    """A transcript's bytes redacted, and how many matches were; None when it is not UTF-8 (it cannot be scanned)."""
    try:
        text = body.decode('utf-8')
    except UnicodeDecodeError:
        return None
    cleaned = redact(text)
    return cleaned.encode('utf-8'), cleaned.count(REDACTED) - text.count(REDACTED)


def secret_scan_section(counts: Mapping[str, int]) -> dict[str, Any]:
    """The manifest's ``engineering.secret_scan``: what the scan changed, counted, and what it means."""
    return {'secrets_redacted': int(counts.get(REDACTED_COUNT, 0)),
            'secret_named_fields_refused': int(counts.get(REFUSED_NAMES_COUNT, 0)),
            'note': ('Every engineering row and session transcript was scanned for credentials before it was written: '
                     'each match replaced by <redacted>, each key named like a secret left out. A transcript that '
                     'could not be scanned is listed in engineering.objects.not_included (not_scanned) and is not '
                     'in the export.')}
