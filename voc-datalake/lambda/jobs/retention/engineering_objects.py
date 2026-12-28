"""voc-retention: an erasure by email deletes the engineering runs' objects that hold the person (the owner's "Build it
first", 2026-12-12; the Mac's answers of 2026-12-13 03:22 under the owner's "decide as recommended"; TENETS.md D5).

With the engineering agents (on by default; ``-c engineeringAgents=false`` leaves them out) the engineering agents
keep, in the voc-eng-workspace bucket
(``ENGINEERING_WORKSPACE_BUCKET``), what each run's agents were told, did and were answered: under
``ws/<scope>/runs/<run>/`` the transcripts (an issue's text and its authors' logins, a steerer's own words and id), the
Kiro sessions, the checkpoints, the triage, review and tenets records, the findings, patches and gate records, and a
child run's restart seeds (``_seed/``: its parent's steering, who and when, and transcript excerpts); under
``ws/<scope>/reports/<run>/`` the run's reports (its typed goal, its tasks' ``human:<sub>`` actors). No object holds an
email address. The bucket is versioned and create-only (core-buckets.ts ``denyWritesWithoutIfNoneMatch``), and no
version expires, so an object cannot be rewritten without its person; it is deleted, every version and delete marker
(the Mac's Q1: whole, no redacted copies).

The erasure's engineering actors walk (engineering_actors.py) decides which runs: an ended run that names one of the
person's subs, or (7.589.00, part B, engineering_citations.py) whose META's ``feedback.ids`` cite one of the
person's erased reviews. Of such a run, this module deletes (``run_prefixes``):

- everything under its run prefix but ``_manifest/`` (the run's ids, numbers and keys, no text of the run's: kept, as
  its DynamoDB history is, de-identified);
- everything under its reports prefix;
- each ended child run's ``_seed/`` (its parent's steering): the children named by the run's ``CHILD#<child>`` rows.

Listed by ``ListObjectVersions`` on one prefix, a page (``MAX_VERSIONS``) a step, deleted by ``DeleteObjects`` naming
each version id, delete markers too; counted by the versions that held data (``engineering_objects_erased``). A failed
delete fails the job, named, and a rerun finishes (each delete is idempotent). A page that deleted lists from the
same start again (what it deleted is gone); one that deleted nothing, under a run prefix, listed its kept manifest
only, never deleted, so the next page resumes at S3's own markers past it.

Not reached here (named in D5): the rest of an issue's text and its authors' logins (the Mac's Q3: reached only
through an erased feedback id, part B; the rest keeping 3g3-b-text's name); a run an earlier erasure (7.499.00 to
this one) already cleared, whose values no longer name the person; a knowledge pack's ``pack.json`` in this bucket,
which keeps the sub of a claim the person edited (``Note.author``, written once, D1: the owner's decision of
2026-12-27; the pack's rows in voc-engineering take the erased marker in place, engineering_knowledge.py, and the
person's account is erased, so the sub names no one the deployment can reach); the learn records (per flow and week,
built from manifests: they hold no sub); and a run started before the runs list (7.47.00 to 7.50.00), which has no
list row, so the actors walk never names it here (a named gap, the owner's of 2026-12-28: those builds were
pre-release and never published).
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from shared.engineering_scope import ENGINEERING_WORKSPACE_BUCKET_ENV

#: The bucket's variable on voc-retention (lib/stacks/retention-worker.ts, with the engineering agents only).
BUCKET_ENV: Final = ENGINEERING_WORKSPACE_BUCKET_ENV
#: The run prefix's one kept part (the Mac's Q1: the run's manifest stays).
KEPT: Final = '_manifest/'
#: The most versions one step lists and deletes (DeleteObjects' own limit).
MAX_VERSIONS: Final = 1000
#: The most prefixes one run's erasure carries: its two own, or a page of its children's seeds.
MAX_PREFIXES: Final = 2 + 100


class ObjectsKeptChanging(RuntimeError):
    """A listing answered with the place it started from: the walk would never end (a bug, or a bucket that changed
    shape under it); the job fails, named, and a rerun starts the run's objects again."""


def run_prefix(scope: str, run_id: str) -> str:
    """A run's objects (``ws/<scope>/runs/<run>/``, engineering/workspace/layout.py)."""
    return f'ws/{scope}/runs/{run_id}/'


def reports_prefix(scope: str, run_id: str) -> str:
    """A run's reports (``ws/<scope>/reports/<run>/``, engineering/reports/store.py)."""
    return f'ws/{scope}/reports/{run_id}/'


def seed_prefix(scope: str, child_id: str) -> str:
    """A child run's restart seeds (``ws/<scope>/runs/<child>/_seed/``, runtime/harness/seed.py ``seed_prefix``)."""
    return f'{run_prefix(scope, child_id)}_seed/'


def run_prefixes(scope: str, run_id: str) -> list[str]:
    """A reached run's own prefixes, in the order walked (its children's seeds follow, once read)."""
    return [run_prefix(scope, run_id), reports_prefix(scope, run_id)]


@dataclass(frozen=True)
class EngineeringObjects:
    """The bucket's object erasure: ``s3`` is boto3's S3 client, ``bucket`` voc-eng-workspace's name."""

    s3: Any
    bucket: str

    def step(self, prefix: str, after: Mapping[str, str] | None) -> tuple[int, dict[str, str] | None, bool]:
        """One page under ``prefix`` from ``after`` (``{key, version}``, the markers past a page of kept versions; None:
        the start): ``(versions deleted that held data, where the next page resumes, more left)``. A run prefix keeps
        its ``_manifest/``, any other prefix nothing; a delete marker goes too, never counted. A page that deleted
        lists from the same start again (what it deleted is gone); one that deleted nothing listed kept versions
        only, which are never deleted, so S3's own markers past it are a reliable place to resume."""
        kept_at = _kept_root(prefix)
        request: dict[str, Any] = {'Bucket': self.bucket, 'Prefix': prefix, 'MaxKeys': MAX_VERSIONS}
        if after is not None:
            request['KeyMarker'], request['VersionIdMarker'] = after['key'], after['version']
        page = self.s3.list_object_versions(**request)
        versions = [entry for entry in page.get('Versions', []) if _listed(entry, prefix, kept_at)]
        gone = [*versions, *(entry for entry in page.get('DeleteMarkers', []) if _listed(entry, prefix, kept_at))]
        if gone:
            response = self.s3.delete_objects(Bucket=self.bucket, Delete={
                'Objects': [{'Key': entry['Key'], 'VersionId': entry['VersionId']} for entry in gone], 'Quiet': True})
            if response.get('Errors'):
                raise RuntimeError(f'{len(response["Errors"])} engineering object versions could not be deleted')
        more = bool(page.get('IsTruncated'))
        resume = dict(after) if after is not None else None
        if more and not gone:
            key, version = page.get('NextKeyMarker'), page.get('NextVersionIdMarker')
            resume = {'key': key, 'version': version} if isinstance(key, str) and isinstance(version, str) else None
            if resume is None or resume == after:
                raise ObjectsKeptChanging(f'an engineering object listing under {prefix} answered where it started')
        return len(versions), resume if more else None, more


def _listed(entry: Mapping[str, Any], prefix: str, kept_at: str | None) -> bool:
    """A listed version or marker under ``prefix``, named by its version id, outside the kept part."""
    key = str(entry.get('Key', ''))
    return key.startswith(prefix) and bool(entry.get('VersionId')) and not (kept_at and key.startswith(kept_at))


def _kept_root(prefix: str) -> str | None:
    """The kept part of ``prefix`` when it is a run prefix (``ws/<scope>/runs/<run>/``), else None."""
    parts = prefix.split('/')
    if len(parts) == 5 and parts[0] == 'ws' and parts[2] == 'runs' and parts[4] == '':
        return f'{prefix}{KEPT}'
    return None


def checked_objects(carried: object, bad: str, *, scope: str, run_id: str) -> dict[str, Any]:
    """A carried objects state (``{prefixes: [str, …], after: {key, version} | None}``) of the run ``run_id`` of
    ``scope``, checked; ValueError(``bad``) otherwise. Each prefix is one of that run's own (``run_prefixes``) or a seed
    prefix of a run of the same scope (``seed_prefix``), never another (engineering_actors.py deletes a seed prefix only
    for a child the run's ``CHILD#`` row names)."""
    if not isinstance(carried, Mapping) or frozenset(carried) != frozenset({'prefixes', 'after'}):
        raise ValueError(bad)
    prefixes, after = carried['prefixes'], carried['after']
    allowed = run_prefixes(scope, run_id)
    seed = re.compile(rf'\A{re.escape(f"ws/{scope}/runs/")}[0-9A-HJKMNP-TV-Z]{{26}}/_seed/\Z')
    if not isinstance(prefixes, list) or len(prefixes) > MAX_PREFIXES or not all(
            isinstance(prefix, str) and (prefix in allowed or seed.fullmatch(prefix)) for prefix in prefixes):
        raise ValueError(bad)
    if after is not None and (not prefixes or not isinstance(after, Mapping) or frozenset(after) != frozenset({'key', 'version'})
                              or not isinstance(after['key'], str) or not after['key'].startswith(prefixes[0])
                              or not isinstance(after['version'], str) or not after['version']):
        raise ValueError(bad)
    return {'prefixes': list(prefixes), 'after': None if after is None else dict(after)}
