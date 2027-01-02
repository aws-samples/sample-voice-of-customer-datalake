"""Give each persona avatar made before 8.00.00 its 256 px thumbnail (docs/project-workspace.md, "Thumbnails").

Since 8.00.00 the generator stores a 256 px WebP beside each new avatar and the persona row names that copy
(lambda/shared/avatar.py ``store_thumbnail``, shared/avatar_thumbnail.py). A persona whose avatar was made earlier
still names its 1536 px original, which every page downloads. For each such persona row (a project's and a company
persona's, the deployment's and every workspace's), this script makes the thumbnail with the generator's own function,
beside the original under the persona's prefix, stamped with the original's owner, then points the row at it.

It reads voc-projects with one paged Scan (``PERSONA#`` rows: their keys and ``avatar_url``) and HEADs each original.
A row is a candidate only when its ``avatar_url`` names an original in the row's own scope (shared/avatar.py
``avatar_key_from_uri``: the deployment's ``avatars/``, a workspace's ``ws/{ws}/avatars/``) under the persona's own
prefix (``…/{persona_id}/``, the one every sweep lists), and the original carries the owner stamp of the row's
container. It leaves, counted: a row already naming a thumbnail, an avatar the row names elsewhere (another bucket,
another scope, a link), a legacy flat key (``avatars/{id}.png``: its thumbnail would sit outside the prefix the
deletes list), an original gone or without an owner stamp (a persona delete removes an unstamped original only while
the row names it), or stamped with another container.

With ``--apply`` (and ``--operator``, named in the summary) each candidate's original is read, its thumbnail stored (one
already there from an interrupted run is reused, not written again), and the row's ``avatar_url`` set to it only if
the row is there and still names that original (conditional UpdateItem): a persona regenerated or edited meanwhile is
left as it is, and the thumbnail made for it stays beside its original, removed with it by the next regeneration's or
the persona's sweep. The original is never overwritten or deleted (TENETS.md D1), and nothing is deleted.

DRY RUN BY DEFAULT: the counts, never an id. Idempotent and resumable: a row pointed at its thumbnail is not a
candidate again. ``--workspace ws_…`` takes one workspace's rows only; without it every scope. Cost: the Scan, one HEAD
per candidate (plus up to two for an existing thumbnail with --apply), one GetObject of the original (1-2 MB), one
PutObject of about 10 KB and one UpdateItem.

Usage (from voc-datalake/, after the 8.00.00 deploy): ``.venv/bin/python scripts/projects/backfill_avatar_thumbnails.py``
(the dry run), then ``--apply --operator ID``. The table is named as scripts/projects/one_off_cli.py names it; the
bucket is ``--bucket``, else the core stack's RawDataBucketName output. Needs Pillow (the signing-deps layer's pin).
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

# one_off_cli (beside this script), which puts `scripts/` and `lambda/` on the path for the imports below.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import one_off_cli
from botocore.exceptions import ClientError

from operator_common import scan_all, stack_output, workspace_arg
from shared.avatar import (
    AVATAR_OWNER_METADATA_KEY,
    avatar_key_from_uri,
    avatar_prefix,
    read_avatar_owner,
    store_thumbnail,
)
from shared.avatar_thumbnail import THUMBNAIL_MARK, thumbnail_key
from shared.aws import is_conditional_check_failure
from shared.project_keys import project_id_of
from shared.ws_repo import WorkspaceScope, partition_scope

DESCRIPTION: Final = 'Store a 256 px thumbnail for each persona avatar made before 8.00.00 (a dry run unless --apply)'
PERSONA_PREFIX: Final = 'PERSONA#'
FIELD: Final = 'avatar_url'
BUCKET_OUTPUT: Final = 'RawDataBucketName'
#: The formats ``make_thumbnail`` writes, the first one where Pillow has WebP.
THUMBNAIL_FORMATS: Final = ('webp', 'jpeg')

#: Why a persona row with an avatar is left (the summary's words, in its order).
ALREADY: Final = 'already naming a thumbnail'
ELSEWHERE: Final = 'naming an avatar outside its scope or bucket'
FLAT: Final = 'on a legacy flat key'
UNSTAMPED: Final = 'with its original gone or without an owner stamp'
FOREIGN: Final = 'with an original stamped for another container'
MALFORMED: Final = 'in a malformed partition'
LEFT_REASONS: Final = (ALREADY, ELSEWHERE, FLAT, UNSTAMPED, FOREIGN, MALFORMED)


@dataclass(frozen=True)
class Candidate:
    """A persona row to point at its thumbnail: its key, the original it names and that original's owner stamp."""

    key: dict[str, str]
    avatar_url: str
    original_key: str
    owner: str


@dataclass
class Backfill:
    #: Persona rows with an avatar, the candidates among them and why the others are left.
    personas: int = 0
    candidates: list[Candidate] = field(default_factory=list)
    left: Counter[str] = field(default_factory=Counter)
    #: With --apply: rows pointed at their thumbnail (of which with a thumbnail an earlier run stored), rows changed
    #: or gone meanwhile, and originals no thumbnail could be made of.
    pointed: int = 0
    reused: int = 0
    changed: int = 0
    failed: int = 0


def _rows(table: Any) -> Iterator[dict[str, Any]]:
    """Every persona row's key and avatar, one Scan page at a time."""
    return scan_all(table, ProjectionExpression='pk, sk, #avatar', ExpressionAttributeNames={'#avatar': FIELD},
                    FilterExpression='begins_with(sk, :persona) AND attribute_exists(#avatar)',
                    ExpressionAttributeValues={':persona': PERSONA_PREFIX})


def _is_thumbnail(key: str) -> bool:
    return THUMBNAIL_MARK in key.rsplit('/', 1)[-1]


@dataclass(frozen=True)
class PersonaAvatar:
    """A persona row of a project's partition (or a company personas container's) with the avatar it names."""

    key: dict[str, str]
    scope: WorkspaceScope | None
    container: str
    persona_id: str
    avatar_url: str


def _persona_avatar(row: Mapping[str, Any], only: WorkspaceScope | None) -> PersonaAvatar | str | None:
    """The row as a persona's avatar, ``MALFORMED`` for a ``WS#`` key naming no workspace, or None for a row the run
    does not take (another workspace's with ``--workspace``, not a project's persona, no avatar)."""
    pk, sk, avatar_url = row.get('pk'), str(row.get('sk', '')), row.get(FIELD)
    try:
        scope = partition_scope(pk)
    except ValueError:
        return MALFORMED
    if only is not None and scope != only:
        return None
    container = project_id_of(pk, workspace=scope)
    persona_id = sk.removeprefix(PERSONA_PREFIX)
    if container is None or not persona_id or '#' in persona_id or not isinstance(avatar_url, str) or not avatar_url:
        return None
    return PersonaAvatar({'pk': str(pk), 'sk': sk}, scope, container, persona_id, avatar_url)


def _classify(s3: Any, bucket: str, row: Mapping[str, Any], only: WorkspaceScope | None) -> Candidate | str | None:
    """The row's candidate, the reason it is left (``LEFT_REASONS``), or None for a row the run does not take."""
    persona = _persona_avatar(row, only)
    if not isinstance(persona, PersonaAvatar):
        return persona
    original = avatar_key_from_uri(persona.avatar_url, bucket, workspace=persona.scope)
    if original is None:
        return ELSEWHERE
    if _is_thumbnail(original):
        return ALREADY
    if not original.startswith(f'{avatar_prefix(workspace=persona.scope)}{persona.persona_id}/'):
        return FLAT
    return _owned_original(s3, bucket, persona, original)


def _owned_original(s3: Any, bucket: str, persona: PersonaAvatar, original: str) -> Candidate | str:
    """The candidate when ``original`` carries the owner stamp of the persona's container, else why it is left."""
    owner = read_avatar_owner(s3, bucket, original)
    if owner.refused:
        raise SystemExit(f'the bucket refused a HEAD of an avatar under {avatar_prefix(workspace=persona.scope)}: '
                         'run with credentials that may read it')
    if owner.owner is None:
        return UNSTAMPED
    if owner.owner != persona.container:
        return FOREIGN
    return Candidate(persona.key, persona.avatar_url, original, owner.owner)


def find(table: Any, s3: Any, bucket: str, *, workspace: WorkspaceScope | None = None) -> Backfill:
    """The persona rows a run would point at a thumbnail, and why the others are left (the module docstring)."""
    backfill = Backfill()
    for row in _rows(table):
        outcome = _classify(s3, bucket, row, workspace)
        if outcome is None:
            continue
        backfill.personas += 1
        if isinstance(outcome, Candidate):
            backfill.candidates.append(outcome)
        else:
            backfill.left[outcome] += 1
    return backfill


def _existing_thumbnail(s3: Any, bucket: str, candidate: Candidate) -> str | None:
    """The key of a thumbnail an earlier, interrupted run stored for the original (the same owner stamp), else None."""
    for image_format in THUMBNAIL_FORMATS:
        key = thumbnail_key(candidate.original_key, image_format)
        if read_avatar_owner(s3, bucket, key).owner == candidate.owner:
            return key
    return None


def _make_thumbnail(s3: Any, bucket: str, candidate: Candidate) -> str | None:
    """The generator's thumbnail of the original (shared/avatar.py ``store_thumbnail``: the same key, type, cache
    control and owner stamp), stored beside it; None when the original is gone or no thumbnail could be made."""
    try:
        image = s3.get_object(Bucket=bucket, Key=candidate.original_key)['Body'].read()
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') in ('NoSuchKey', '404'):
            return None
        raise
    return store_thumbnail(s3, image, candidate.original_key, bucket, {AVATAR_OWNER_METADATA_KEY: candidate.owner})


def _point(table: Any, candidate: Candidate, thumbnail_uri: str) -> bool:
    """The row's ``avatar_url`` set to the thumbnail, only while the row is there and still names the original."""
    try:
        table.update_item(
            Key=candidate.key, UpdateExpression='SET #avatar = :thumbnail',
            ConditionExpression='attribute_exists(pk) AND #avatar = :original',
            ExpressionAttributeNames={'#avatar': FIELD},
            ExpressionAttributeValues={':thumbnail': thumbnail_uri, ':original': candidate.avatar_url})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        return False
    return True


def backfill_thumbnails(table: Any, s3: Any, bucket: str, backfill: Backfill) -> None:
    """Each candidate's thumbnail (an earlier run's, else made now), then its row pointed at it (the module
    docstring)."""
    for candidate in backfill.candidates:
        key = _existing_thumbnail(s3, bucket, candidate)
        if key is not None:
            backfill.reused += 1
        else:
            key = _make_thumbnail(s3, bucket, candidate)
        if key is None:
            backfill.failed += 1
        elif _point(table, candidate, f's3://{bucket}/{key}'):
            backfill.pointed += 1
        else:
            backfill.changed += 1


def summary(backfill: Backfill, *, operator: str | None) -> str:
    left = '; '.join(f'{backfill.left[reason]} {reason}' for reason in LEFT_REASONS if backfill.left[reason])
    found = (f'{backfill.personas} personas with an avatar; {len(backfill.candidates)} without a thumbnail'
             f'; left: {left or "none"}')
    if operator is None:
        return f'{found}; dry run, nothing written'
    return (f'{found}; {backfill.pointed} pointed at their thumbnail ({backfill.reused} stored by an earlier run), '
            f'{backfill.changed} changed meanwhile (left), {backfill.failed} without a thumbnail (original gone or '
            f'unreadable as an image); run by {operator}')


def run(table: Any, s3: Any, bucket: str, args: argparse.Namespace) -> str:
    """One run: found, and with --apply the thumbnails stored and the rows pointed at them."""
    backfill = find(table, s3, bucket, workspace=args.workspace)
    if not args.apply:
        return summary(backfill, operator=None)
    backfill_thumbnails(table, s3, bucket, backfill)
    return summary(backfill, operator=str(args.operator))


OPTIONS: Final = (
    one_off_cli.apply_option('store the thumbnails and point the rows at them (default: dry run)'),
    ('--workspace', {'type': workspace_arg, 'help': 'one workspace id (default: every scope)'}),
    ('--bucket', {'help': f'the raw data bucket (else the core stack\'s {BUCKET_OUTPUT} output)'}),
)


def main(argv: list[str] | None = None) -> int:
    args = one_off_cli.parse(DESCRIPTION, OPTIONS, argv)
    import boto3  # deferred: the module imports, and its tests run, with no AWS configuration
    from botocore.config import Config

    session = boto3.session.Session(region_name=args.region)
    cloudformation = session.client('cloudformation')
    table = session.resource('dynamodb').Table(one_off_cli.table_name(args, cloudformation))
    bucket = args.bucket or stack_output(cloudformation, args.stack, BUCKET_OUTPUT, 'pass --bucket')
    # s3v4: the raw data bucket is KMS-encrypted (shared/aws.py get_s3_client pins the same).
    s3 = session.client('s3', config=Config(signature_version='s3v4'))
    print(run(table, s3, bucket, args))
    return 0


if __name__ == '__main__':
    sys.exit(main())
