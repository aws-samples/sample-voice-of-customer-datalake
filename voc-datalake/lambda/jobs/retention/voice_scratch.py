"""voc-retention: an erasure reaches the voice sessions' scratch that cites what it erased (the owner's "Fix it
first", 2026-12-13; voc-lead's 09:07 (a); TENETS.md D5 and D8; docs/voice-personas.md "Data and retention").

With the voice personas (on by default in the voice Regions; ``-c voicePersonas=false`` leaves them out) a voice
session's start writes the persona's evidence pack (its profile and up to 20
reviews, each its stored text, ``feedback_id`` and source) to the raw bucket as ``<place><session>/evidence.json``,
and the relay writes the conversation's transcript parts beside it (``<place><session>/transcript/part-NNNN.json``:
the persona's words, which may quote that evidence, and the person's, not yet redacted). The place is the
deployment's ``scratch/voice/`` or, since 7.587.00, the workspace's ``ws/{ws}/scratch/voice/`` (shared/voice_sessions.py
``scratch_prefix``); both expire after 2 days, and a saved session's are deleted when its transcript is filed. Until
then an erased review's text would stay quoted there, so the erasure reaches them, in every scope its lineage passes
walk (the deployment's pass: ``scratch/voice/``, default's before the move; each workspace's: its own place):

- the scope's place is listed, a page (``PAGE_SIZE`` keys, ``ListObjectsV2``) a step, at most ``MAX_PAGES`` pages
  (past them the job fails, named: ``VoiceScratchUnbounded``, never part-done in silence);
- of each session the page names, its ``evidence.json`` alone is read (one ``GetObject``, at most
  ``MAX_EVIDENCE_BYTES``), and its cited ids looked up in the scope's tombstones (lineage.py ``erased_ids``: the
  deployment's ``{id}``, a workspace's ``{ws}#{id}``, under the run's sources: lineage.py ``_review_sources``);
- a session that cites one is deleted whole, every version and delete marker under ``<place><session>/`` (its
  evidence and every transcript part: shared/s3_versions.py ``delete_every_version``), and counted
  (``voice_sessions_erased``); a session that cites none is left as it is (other people's conversations are not the
  erasure's to delete);
- evidence that cannot be read (any S3 error but a key gone since the listing) or that is not an evidence pack
  (``VoiceEvidenceUnreadable``) fails the job, named: never skipped. A session live then goes on (its relay read the
  evidence once, at its start), its later parts written again under its folder; its transcript job finds no evidence,
  files nothing and closes it failed, its files deleted (shared/voice_transcripts.py ``EvidenceGone``).

A session started after the erasure cannot cite the erased reviews: the start reads the evidence from the feedback,
where they are gone. IAM holds the worker to the two places (lib/stacks/retention-voice-scratch.ts) but cannot hold its
delete to the citing sessions: only this code does (tenet 6's row says so).
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable, Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import S3_MISSING_KEY_CODES
from shared.retention import VOICE_SCRATCH_COUNTER
from shared.s3_versions import delete_every_version
from shared.ws_repo import WorkspaceScope, s3_key

#: The deployment's voice scratch (shared/voice_sessions.py ``SCRATCH_PREFIX``, LOCKSTEP, its test
#: test_voice_scratch_erasure.py ``test_the_places``; not imported, so the retention worker does not load
#: voice_sessions.py's import graph at its cold start).
DEPLOYMENT_VOICE_PLACE: Final = 'scratch/voice/'
#: The worker's switch (lib/stacks/retention-voice-scratch.ts): set only with the voice personas, whose grants it
#: names; without it no step lists a place.
ENABLED_ENV: Final = 'VOICE_SCRATCH_ERASURE'
#: The keys one step lists (and so the evidence files it reads at most).
PAGE_SIZE: Final = 100
#: The pages one scope may take: 100,000 keys, a session's evidence and parts, far past what 2 days of sessions leave.
MAX_PAGES: Final = 1000
#: The most bytes of one evidence file read (a pack is a profile and at most 20 reviews, each a capped text).
MAX_EVIDENCE_BYTES: Final = 1_000_000
#: The cursor's keys, inside a lineage pass's own (lineage.py ``_projects_step``): where the listing resumes, the pages
#: it took, and whether the scope's place is done.
AFTER: Final = 'voice_after'
PAGES: Final = 'voice_pages'
DONE: Final = 'voice_done'
CURSOR_KEYS: Final = (AFTER, PAGES, DONE)

#: A session id (shared/voice_sessions.py: ``uuid.uuid4()``), the one segment between the place and ``evidence.json``.
_SESSION: Final = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')
_EVIDENCE: Final = 'evidence.json'


class VoiceScratchUnbounded(RuntimeError):
    """A scope's voice scratch took more than ``MAX_PAGES`` pages: the job stops there, named, before claiming it
    reached them all."""

    #: The failed job's next step (the handler shows a class's fixed text).
    what_to_do = ('the voice sessions\' scratch of one scope held more files than one erasure lists: the files expire '
                  'within 2 days; an administrator runs the erasure again after that')


class VoiceEvidenceUnreadable(RuntimeError):
    """A voice session's evidence could not be read, or is not an evidence pack: the erasure cannot tell whether it
    cites what was erased, so the job fails, named, never skipping it."""

    what_to_do = ('a voice session\'s evidence file could not be read: an administrator checks the raw bucket\'s '
                  'scratch/voice/ (or the workspace\'s) and the worker\'s access, then runs the erasure again')


def place(scope: WorkspaceScope | None) -> str:
    """The scope's voice scratch: the deployment's ``scratch/voice/``, or the workspace's ``ws/{ws}/scratch/voice/``
    (shared/voice_sessions.py ``scratch_prefix``, through ``ws_repo.s3_key``)."""
    return DEPLOYMENT_VOICE_PLACE if scope is None else s3_key(scope, 'scratch', 'voice') + '/'


def session_of(key: str, prefix: str) -> str | None:
    """The session whose evidence ``key`` is (``<prefix><session>/evidence.json``), else None (a transcript part, or a
    key of no session's shape)."""
    parts = key.removeprefix(prefix).split('/') if key.startswith(prefix) else []
    return parts[0] if len(parts) == 2 and parts[1] == _EVIDENCE and _SESSION.fullmatch(parts[0]) else None


def cited_ids(pack: object) -> list[str]:
    """The ids an evidence pack cites (its ``evidence`` entries' ``feedback_id``; a product interview's names none);
    ``VoiceEvidenceUnreadable`` for anything that is not a pack."""
    if not isinstance(pack, Mapping):
        raise VoiceEvidenceUnreadable('a voice evidence file is not an object')
    entries = pack.get('evidence', [])
    if not isinstance(entries, list):
        raise VoiceEvidenceUnreadable('a voice evidence file\'s evidence is not a list')
    ids = [entry.get('feedback_id') if isinstance(entry, Mapping) else None for entry in entries]
    if not all(isinstance(one, str) and one for one in ids):
        raise VoiceEvidenceUnreadable('a voice evidence entry names no review')
    return [str(one) for one in ids]


class VoiceScratch:
    """The voice scratch's erasure in the raw bucket: ``s3`` is boto3's S3 client, ``bucket`` the raw bucket's name."""

    def __init__(self, s3: Any, bucket: str) -> None:
        if not bucket:
            raise ValueError('the voice scratch is in the raw bucket')
        self._s3 = s3
        self._bucket = bucket

    def step(self, run: dict[str, Any], scope: WorkspaceScope | None, at: Mapping[str, Any],
             erased: Callable[[Iterable[str]], set[str]]) -> dict[str, Any]:
        """One page of the scope's place from ``at`` (a lineage pass's cursor), its citing sessions deleted (``erased``:
        the ids of those given that have a tombstone in the scope); the cursor after it, ``DONE`` once the place is."""
        prefix = place(scope)
        after, pages = _checked(at, prefix)
        if pages >= MAX_PAGES:
            raise VoiceScratchUnbounded(f'the voice scratch under {prefix} took more than {MAX_PAGES} pages')
        request: dict[str, Any] = {'Bucket': self._bucket, 'Prefix': prefix, 'MaxKeys': PAGE_SIZE}
        if after is not None:
            request['StartAfter'] = after
        page = self._s3.list_objects_v2(**request)
        keys = [str(entry.get('Key', '')) for entry in page.get('Contents') or []]
        if any(not key.startswith(prefix) for key in keys):
            raise ValueError('a voice scratch listing answered a key outside its place')
        sessions: list[tuple[str, list[str]]] = []
        for key in keys:
            session = session_of(key, prefix)
            ids = self._cited(key) if session is not None else None
            if session is not None and ids is not None:
                sessions.append((session, ids))
        hits = erased(one for _session, ids in sessions for one in ids)
        for session, ids in sessions:
            if hits.intersection(ids):
                self._delete(f'{prefix}{session}/')
                run[VOICE_SCRATCH_COUNTER] = int(run.get(VOICE_SCRATCH_COUNTER) or 0) + 1
        if page.get('IsTruncated') and keys:
            return {**at, AFTER: keys[-1], PAGES: pages + 1}
        return {**{name: value for name, value in at.items() if name not in CURSOR_KEYS}, DONE: True}

    def _cited(self, key: str) -> list[str] | None:
        """The ids one session's evidence cites; None when it is gone since the listing (its session filed)."""
        try:
            body = self._s3.get_object(Bucket=self._bucket, Key=key)['Body'].read(MAX_EVIDENCE_BYTES + 1)
        except ClientError as error:
            if str(error.response.get('Error', {}).get('Code')) in S3_MISSING_KEY_CODES:
                return None
            raise VoiceEvidenceUnreadable('a voice evidence file could not be read') from error
        if len(body) > MAX_EVIDENCE_BYTES:
            raise VoiceEvidenceUnreadable('a voice evidence file is larger than an evidence pack')
        try:
            pack: object = json.loads(body)
        except ValueError as error:
            raise VoiceEvidenceUnreadable('a voice evidence file is not JSON') from error
        return cited_ids(pack)

    def _delete(self, prefix: str) -> None:
        """Every version and delete marker of one session's files; a refused one fails the job."""
        refused = delete_every_version(self._s3, self._bucket, prefix)
        if refused:
            raise RuntimeError(f'{refused} voice scratch versions could not be deleted')


def _checked(at: Mapping[str, Any], prefix: str) -> tuple[str | None, int]:
    """The carried listing state (``AFTER``: a key under ``prefix`` or absent; ``PAGES``: a count), checked; ValueError
    otherwise."""
    after, pages = at.get(AFTER), at.get(PAGES, 0)
    if after is not None and (not isinstance(after, str) or not after.startswith(prefix)):
        raise ValueError('a carried voice scratch cursor is outside its place')
    if isinstance(pages, bool) or not isinstance(pages, int) or pages < 0:
        raise ValueError('a carried voice scratch page count is not one')
    return after, pages
