"""M2's ``engineering-audit`` step, the people on the copies (8.00.00, stream R3A; TENETS.md D1, D4, D5).

The step copies the deployment's engineering audit trails of voc-agents into default's audit partitions
(``WS#{d}#AUDIT#engineering…``), which the audit-row guard covers: no role, voc-retention included, may change a row
there, so no erasure by email can take a person out of a copy once it is written. So a copy names a person by their
Cognito ``sub`` alone, as every writer of those partitions does since 8.00.00 (shared/engineering_settings_rows.py
``history_put``), never by a username (the pool signs in by email too, so a username can be an address), a display
name or an address:

- the settings' history (``SETTINGS#engineering`` / ``SETTINGS#engineering_setup`` / ``LOG#…``, written before
  8.00.00, and ``AUDIT#engineering#settings#…``): its ``by``, the saver's username or, when the request named none,
  their sub;
- the engineering writes' audit (``AUDIT#engineering``): its ``actor``, a curation's sub, or the Kiro key's and the
  judgement seats' saver's username (shared/engineering_gate.py ``require_engineering_admin_name``, before 8.00.00);
- the repository connections' audit (``AUDIT#engineering#connections``): its ``by``, the sub (checked all the same);
- on any row of the family, ``by_name`` and ``username`` are never copied.

``by`` and ``actor`` are replaced by the account's sub (``person_sub``: the pool's account whose sub or username the
value is), or left off the copy when no account has it (an account deleted since, or a label such as ``unknown``):
the copy then says a change was made and when, by nobody named. The original row stays where it was written, in the
deployment's partition, for good (the copy never changes or removes a source): the settings' history of before 8.00.00
is no audit partition there, so an erasure can still reach it (no walk rewrites its ``by`` yet), while the deployment's
``AUDIT#engineering…`` rows hold what they were written with. A value is resolved once a run (``cached_lookup``) and the same way by M3's last check,
which digests a source by the copy rules (migrate_copy.py ``copy_transforms``): an account deleted between the copy
and that check shows as a copy that differs, which the check names.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Final

from shared.engineering_settings_rows import setting_partition
from shared.migration_writes import MIGRATED_FROM

#: The family this rule is for (migration_families.py ``engineering_audit``).
FAMILY: Final = 'engineering_audit'
#: Each source partition's attribute that names who made the change, by the source's ``pk`` (exact, or a prefix
#: ending in ``#``): the settings' history before and since 8.00.00, and the engineering writes' audit.
PERSON_FIELD: Final[tuple[tuple[str, str], ...]] = (
    (setting_partition('engineering', None), 'by'), (setting_partition('engineering_setup', None), 'by'),
    ('AUDIT#engineering#settings#', 'by'),
    ('AUDIT#engineering#connections', 'by'), ('AUDIT#engineering', 'actor'))
#: Never copied, on any row of the family: a person's name as a row held it.
NAME_FIELDS: Final = frozenset({'by_name', 'username'})

#: A name (a username or a sub) to the sub of the account that has it, None for none.
PersonSub = Callable[[str], 'str | None']


def person_field(source_pk: str) -> str | None:
    """The attribute of a row of the source partition ``source_pk`` that names who made the change, None for none."""
    for partition, name in PERSON_FIELD:
        if source_pk == partition or (partition.endswith('#') and source_pk.startswith(partition)):
            return name
    return None


def audit_item(item: dict[str, Any], *, person_sub: PersonSub) -> dict[str, Any]:
    """The family's rule on a copy (after the keys' rewrite): its person by their sub, or left off (the module's
    doc), and no name."""
    source = item.get(MIGRATED_FROM)
    source_pk = str(source.get('pk', '')) if isinstance(source, Mapping) else ''
    copied = {name: value for name, value in item.items() if name not in NAME_FIELDS}
    field = person_field(source_pk)
    if field is None or field not in copied:
        return copied
    value = copied.pop(field)
    sub = person_sub(value) if isinstance(value, str) and value else None
    return {**copied, field: sub} if sub else copied


def cached_lookup(lookup: PersonSub) -> PersonSub:
    """``lookup``, each value asked once (the run's people are a handful of administrators)."""
    seen: dict[str, str | None] = {}

    def person_sub(value: str) -> str | None:
        if value not in seen:
            seen[value] = lookup(value)
        return seen[value]
    return person_sub


def cognito_person_sub(cognito: Any, pool: str) -> PersonSub:
    """The pool's account whose ``sub``, else whose username, is the value: its sub (``ListUsers`` with a filter, at
    most two calls a value); None for none. A value holding a double quote is no account's (and never reaches a
    filter)."""
    def person_sub(value: str) -> str | None:
        if '"' in value or '\\' in value:
            return None
        for attribute in ('sub', 'username'):
            users = cognito.list_users(UserPoolId=pool, Filter=f'{attribute} = "{value}"', Limit=1,
                                       AttributesToGet=['sub']).get('Users', [])
            for user in users:
                sub = next((str(found.get('Value')) for found in user.get('Attributes', [])
                            if found.get('Name') == 'sub' and found.get('Value')), None)
                if sub:
                    return sub
        return None
    return person_sub
