"""3g3-c Option A, M2's engineering objects (E2): the rules for copying the engineering workspace bucket's objects
(``ws/default/…``) into default's id (``ws/{d}/…``) in the same bucket. migrate_copy.py's ``engineering-objects``
step walks the bucket with the object copy's engine (migration_objects.py, the walk the raw data bucket's ``objects``
step takes, given these rules as its target and its rewrite); this module holds the decisions, with no AWS in it.

- **The key:** ``ws/default/…`` to ``ws/{d}/…`` (``moved_key``); any other key is not this step's (``None``).
- **The body:** most objects are copied byte for byte. A JSON object whose readers follow the keys it names (a run's
  manifest, a transcripts index entry, a seed record, an agent's checkpoint, a report's ``"ws"``, a learn record) has
  each reference under the old scope re-keyed (migrate_copy.py's anchored rule, passed in: text that only quotes
  ``ws/default/`` mid-text is never rewritten) and is written back in its writer's own JSON form, found by
  re-encoding the source in each of the writers' forms (``JSON_FORMS``). A body in none of them that would change is
  refused (``unknown_json_form``), never written in another form. A transcript chunk (``.jsonl``) is a record of what
  was said: copied as it is.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, Final

#: The engineering agents' objects under their literal scope (lambda/engineering/connectors/identity.py ``WORKSPACE``).
SOURCE_PREFIX: Final = 'ws/default/'
#: The JSON objects whose contents name keys (lambda/engineering/runtime/manifest.py, harness/seed.py,
#: harness/interface.py, reports/store.py, learning/cross_run.py): by name, every ``.json`` object; a ``.jsonl``
#: transcript or finding is not one.
JSON_SUFFIX: Final = '.json'
#: The writers' JSON forms, each as ``json.dumps`` keywords: compact and sorted (the seed records), sorted with the
#: default separators (the manifests, the transcripts index, the learn records, the gate records), sorted and
#: indented by one (the reports, the knowledge packs), and as written (an agent's checkpoint: ``json.dumps(state)``).
_FORMS: Final[tuple[Mapping[str, Any], ...]] = (
    {'separators': (',', ':'), 'sort_keys': True},
    {'sort_keys': True},
    {'sort_keys': True, 'indent': 1},
    {},
)
#: Each form as written with escaped non-ASCII (``json.dumps``' default) and as written with it kept (the writers
#: that pass ``ensure_ascii=False``: skills/model.py, registry/cards.py, orchestration/compile.py), the escaped first.
JSON_FORMS: Final[tuple[Mapping[str, Any], ...]] = (*_FORMS, *({**form, 'ensure_ascii': False} for form in _FORMS))
UNKNOWN_JSON_FORM: Final = 'unknown_json_form'
#: A report's field naming its scope (reports/build.py): the one plain ``default`` a body holds that is the scope,
#: rewritten only in a report (``REPORTS_PREFIX``, reports/store.py ``report_key``).
SCOPE_FIELD: Final = 'ws'
SCOPE: Final = 'default'
REPORTS_PREFIX: Final = f'{SOURCE_PREFIX}reports/'


class ObjectRefused(ValueError):
    """An object the step cannot copy as its readers need it (``reason``, a fixed code): the step stops, named."""

    def __init__(self, reason: str) -> None:
        super().__init__(f'an engineering object cannot be copied: {reason}')
        self.reason = reason


def moved_key(key: str, ws: str) -> str | None:
    """Where ``key`` goes in default (``ws/{d}/…``), or None for a key not under the old scope. ValueError for a key
    with a ``//``, ``.`` or ``..`` segment, as the raw copy's (migration_objects.py ``copy_key``): a reader or an
    erasure that tidies a path would place its copy outside ``ws/{d}/``."""
    if not key.startswith(SOURCE_PREFIX):
        return None
    if any(part in ('.', '..') for part in key.split('/')) or '//' in key:
        raise ValueError('an object key with a //, . or .. segment is never copied')
    return f'ws/{ws}/{key[len(SOURCE_PREFIX):]}'


def rewritten(key: str) -> bool:
    """Whether the object at ``key`` is one whose body the rules read (a ``.json`` object): every other object is
    copied as it is, streamed, never read whole."""
    return key.endswith(JSON_SUFFIX)


def _form_of(text: str, parsed: Any) -> Mapping[str, Any] | None:
    """The writers' form ``text`` is written in (``JSON_FORMS``, the first that gives it back byte for byte), or None."""
    return next((form for form in JSON_FORMS if json.dumps(parsed, **form) == text), None)


def _scope_named(key: str, value: Any, ws: str) -> Any:
    """A report's top-level ``"ws": "default"`` naming ``ws``; any other value, and any other object's, as it is."""
    if key.startswith(REPORTS_PREFIX) and isinstance(value, dict) and value.get(SCOPE_FIELD) == SCOPE:
        return {**value, SCOPE_FIELD: ws}
    return value


def moved_body(key: str, body: bytes, ws: str, rescoped: Callable[[Any, str], Any]) -> bytes:
    """The object's body as default holds it: a ``.json`` object's references re-keyed by ``rescoped`` (and a
    report's scope field), in the form its writer wrote; any other object, and a JSON one with nothing to re-key, as
    it is. ObjectRefused (``unknown_json_form``) for a body that would change and is in none of the writers' forms."""
    if not rewritten(key):
        return body
    try:
        text = body.decode('utf-8')
        parsed = json.loads(text)
    except ValueError:  # not UTF-8 or not JSON: not a body any reader parses, so nothing in it is followed
        return body
    moved = _scope_named(key, rescoped(parsed, ws), ws)
    if moved == parsed:
        return body
    form = _form_of(text, parsed)
    if form is None:
        raise ObjectRefused(UNKNOWN_JSON_FORM)
    return json.dumps(moved, **form).encode('utf-8')
