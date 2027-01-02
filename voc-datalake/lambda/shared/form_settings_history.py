"""A feedback form's settings history (TENETS.md D1, 8.00.00; docs/feedback-forms.md "Revisions").

A form's definition keeps every earlier revision (``FORMREV#``). Its other fields (name, enabled, theme, category
routing, links, labels, dimension defaults, tags and the test settings) are changed in place by a save, so before a
save that changes any of them, the values it replaces are kept as a row of their own, write-once, beside the form in
its forms partition:

    FORMSETTINGS#{form_id}#{replaced_at}#{random}
        form_id, replaced_at, replaced_by (the saver's sub), changed (the field names the save changed),
        fields (every kept field as it was: the ones the form had), test ({link_enabled, record}: never the token),
        updated_at / updated_by (who had set them, and when), revision, write_count

The row is written before the save, like a revision snapshot, so a save that fails or loses the race afterwards
leaves a copy of a state the form really held (still its state), never a gap. The form's delete removes these rows
with its other rows; a workspace's export carries its forms partition whole, and its hard delete sweeps it whole.
"""
from __future__ import annotations

import secrets
from collections.abc import Mapping, Sequence
from typing import Any, Final

from shared import forms_v2 as fv2

__all__ = ['SETTINGS_HISTORY_PREFIX', 'changed_settings', 'settings_snapshot']

#: A kept settings row's sort key starts ``FORMSETTINGS#{form_id}#``: never ``FORM#``, so the form list skips it.
SETTINGS_HISTORY_PREFIX: Final = 'FORMSETTINGS#'
#: The test settings a row keeps (the token and who issued it are a credential's, never history).
_KEPT_TEST_FIELDS: Final = ('link_enabled', 'record')
_RANDOM_BYTES: Final = 4


def _test_settings(test: Mapping[str, Any]) -> dict[str, Any]:
    return {name: test[name] for name in _KEPT_TEST_FIELDS if name in test}


def changed_settings(stored: Mapping[str, Any], sets: Mapping[str, Any], test_after: Mapping[str, Any],
                     fields: Sequence[str]) -> list[str]:
    """The settings a save changes: each of ``fields`` it sets to another value than ``stored`` holds, and
    ``settings`` when the test settings it leaves (``test_after``) differ from the stored ones."""
    changed = [name for name in fields if name in sets and fv2.plain(sets[name]) != fv2.plain(stored.get(name))]
    if _test_settings(test_after) != _test_settings(fv2.test_settings_of(stored)):
        changed.append('settings')
    return changed


def settings_snapshot(partition: str, form_id: str, stored: Mapping[str, Any], *, fields: Sequence[str],
                      changed: Sequence[str], actor: str, at: str) -> dict[str, Any]:
    """The row keeping ``stored``'s settings before a save by ``actor`` at ``at`` changes ``changed``."""
    # As stored (DynamoDB's own numbers): ``plain`` would hand floats back, which a put refuses.
    kept = {name: stored[name] for name in fields if name in stored}
    return {
        'pk': partition, 'sk': f'{SETTINGS_HISTORY_PREFIX}{form_id}#{at}#{secrets.token_hex(_RANDOM_BYTES)}',
        'form_id': form_id, 'replaced_at': at, 'replaced_by': actor, 'changed': list(changed), 'fields': kept,
        'test': _test_settings(fv2.test_settings_of(stored)),
        'updated_at': str(stored.get('updated_at') or ''), 'updated_by': str(stored.get('updated_by') or ''),
        'revision': fv2.revision_of(stored), 'write_count': fv2.write_count(stored),
    }
