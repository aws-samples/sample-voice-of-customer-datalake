"""How a route writes the deployment's shared plugin secret without losing another save (8.00.00, G157).

The integrations and scrapers APIs keep the deployment's plugin settings (credentials, app connectors, scrapers) in
one Secrets Manager secret, read whole and written whole (shared/workspace_plugin_store.py ``SharedSecretStore``).
Secrets Manager has no conditional write, so two saves that read the same version would each put back what they read
and the second would drop the first's change. A save now:

1. holds the shared secret's lease (shared/leases.py ``LEASE#shared_secret``) for its write, so the two APIs' saves
   never interleave (a second save meanwhile answers 409: try again);
2. checks the secret's current version (``DescribeSecret``: version ids only, no value) against the one it read. When
   another save landed since (outside the lease: the engineering issues config, engineering/connectors/issues_config.py,
   which follows a repository's issues), it reads the secret again and applies its own changes, key by key, over
   that save (``merged``); a key both saves changed is a 409, nothing written;
3. writes, then checks that the version it replaced is the one it checked: when the issues config's save landed in
   between (its own write then the previous version), it writes both changes again over it, or, when both changed
   the same key, puts that save back and answers 409. The issues config does the same on its side (it re-applies
   its change when a save lands between its check and its write), so neither save is lost.

Keys only: every value of the secret is a plugin's ``<plugin>_<key>`` string (a list is stored as its JSON text).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Final

from shared.aws import secret_object, secret_version
from shared.exceptions import ConflictError

__all__ = ['BUSY', 'LEASE_NAME', 'SecretRead', 'merged', 'write']

#: The shared secret's lease (shared/leases.py): one save of it at a time, across the integrations and scrapers APIs.
LEASE_NAME: Final = 'shared_secret'
BUSY: Final = "Another save of the data sources' settings is under way; nothing was saved. Try again in a moment."
CHANGED: Final = ("The data sources' settings were changed by another save since they were read; nothing was saved. "
                  'Read them again.')
KEPT_CHANGING: Final = "The data sources' settings kept changing during the save; nothing was saved. Try again."
CURRENT: Final = 'AWSCURRENT'
PREVIOUS: Final = 'AWSPREVIOUS'
#: The writes one save makes at most when a save outside the lease keeps landing between its check and its write.
ATTEMPTS: Final = 3
_ABSENT: Final = object()


@dataclass(frozen=True)
class SecretRead:
    """What a store read: the version (None when the answer named none) and the whole object as read."""
    version: str | None
    values: Mapping[str, Any]


def merged(base: Mapping[str, Any], ours: Mapping[str, Any], theirs: Mapping[str, Any]) -> dict[str, Any]:
    """``theirs`` (what another save stored over ``base``) with our changes to ``base`` applied: each key ``ours``
    sets, changes or removes. ``ConflictError(CHANGED)`` when a key we changed was changed there to something else."""
    result = dict(theirs)
    for key in {*base, *ours, *theirs}:
        before, mine, other = base.get(key, _ABSENT), ours.get(key, _ABSENT), theirs.get(key, _ABSENT)
        if mine == before:
            continue   # (not ours to change: theirs stands)
        if other not in (before, mine):
            raise ConflictError(CHANGED)
        if mine is _ABSENT:
            result.pop(key, None)
        else:
            result[key] = mine
    return result


def _stages(client: Any, secret_id: str) -> dict[str, str]:
    """The current and previous versions' ids (``AWSCURRENT``, ``AWSPREVIOUS``) as ``DescribeSecret`` names them; {}
    when the answer names none."""
    described = client.describe_secret(SecretId=secret_id)
    versions = described.get('VersionIdsToStages') if isinstance(described, Mapping) else None
    found: dict[str, str] = {}
    if not isinstance(versions, Mapping):
        return found
    for version, labels in versions.items():
        if isinstance(version, str) and isinstance(labels, list):
            found.update({label: version for label in labels if label in (CURRENT, PREVIOUS)})
    return found


def write(client: Any, secret_id: str, put: Callable[[Any, str, dict], str | None], read: SecretRead,
          secrets: Mapping[str, Any]) -> SecretRead:
    """Write ``secrets`` (the object ``read`` returned, edited) over the secret, never over another save (the module's
    steps 2 and 3; the caller holds the lease): what is stored now. ``put`` is shared/aws.py ``put_secret_json`` (its
    size check, then the write; the new version's id)."""
    base = dict(read.values)
    replaced, values = read.version, dict(secrets)
    current = _stages(client, secret_id).get(CURRENT)
    if current is not None and replaced is not None and current != replaced:
        fresh = client.get_secret_value(SecretId=secret_id)
        replaced, values = secret_version(fresh), merged(base, secrets, secret_object(fresh))
    theirs: dict[str, Any] = {}
    for _ in range(ATTEMPTS):
        written = put(client, secret_id, values)
        after = _stages(client, secret_id)
        # (a later save than ours is current: it based itself on ours, or re-applies its change over it)
        if written is None or after.get(CURRENT) != written or after.get(PREVIOUS) in (None, replaced):
            return SecretRead(written, values)
        # A save outside the lease landed between the check and this write: it is the previous version now, and this
        # write replaced it. Both are written again, or that save is put back when it changed a key this one did.
        landed = client.get_secret_value(SecretId=secret_id, VersionStage=PREVIOUS)
        theirs = secret_object(landed)
        # (the next write replaces this one's own: the version the next check expects before it)
        replaced = written
        try:
            values = merged(base, secrets, theirs)
        except ConflictError:
            put(client, secret_id, theirs)
            raise
    # (still landing between each check and write: that save is put back, and this one refused, nothing of it kept)
    put(client, secret_id, theirs)
    raise ConflictError(KEPT_CHANGING)
