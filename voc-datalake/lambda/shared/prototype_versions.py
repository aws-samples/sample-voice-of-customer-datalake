"""A new prototype version from HTML (docs/prototype-builder.md, "Version from HTML").

A prototype is HTML in S3 (``prototypes/{project_id}/{doc_id}.html``, a workspace's under ``ws/{ws}/``, write-once) plus
a ``PROTOTYPE#`` row of its version series (the oldest kept their HTML inline in the
row's ``content``; a version made from one is written to S3 like any other). Every way of making a version from HTML
that already exists — Back to vN today; an applied draft and a walkthrough save
later — goes through ``version_from_html`` here, so each new version gets:

* its OWN pin form and widget: the given HTML's widget (which names the form of the
  version it came from) is stripped and the widget is re-injected for the new
  document's form, which is created first. A pin left on a restored version lands on
  that version, never on the one it was copied from (the duplicate route's copy gets its own the same way since
  G234, through ``page_with_own_form``; nothing here copies an object);
* the ``pin-submit-url`` metadata the prototype CSP function trusts, written only
  through ``prototype_object_metadata`` for the new document and the configured API
  base, never from a value in a request;
* a write-once object (``IfNoneMatch='*'``) at the new version's key, where a
  conditional conflict means an earlier attempt of the SAME allocation wrote it: the
  key is a pure function of the allocation id, so a retry after the row write failed
  finds its own object and finishes the row (``put_prototype_html``);
* one row through ``persist_versioned_document``, idempotent on the allocation id;
* the project's Validate card, carried with it (8.00.00, G185: shared/validation_card_carry.py): the new form is born
  with it, and once the row is written the card moves there and the version it left stops offering it.
"""
from __future__ import annotations

import json
import re
from collections.abc import Mapping
from typing import Any

from botocore.exceptions import ClientError

from shared.actor_stamp import stored_actor
from shared.aws import S3_CONDITIONAL_WRITE_CONFLICTS, is_missing_s3_object
from shared.document_history import (
    EDIT_KIND_EDIT,
    EDIT_KIND_RESTORE,
    restore_rows,
    series_base,
    validated_edit_id,
)
from shared.document_versions import (
    STALE_SERIES_MESSAGE,
    get_versioned_document_by_allocation,
    persist_versioned_document,
    series_head_version,
    versioned_document_id,
)
from shared.exceptions import ConfigurationError, ConflictError, NotFoundError, ValidationError
from shared.project_keys import document_listing
from shared.prototype_pins import (
    PIN_FORM_FIELD,
    ensure_pin_form,
    inject_pin_widget,
    pin_submit_url,
    prototype_object_metadata,
    scoped_pin_form_id,
    strip_pin_widget,
)
from shared.prototype_walkthrough import extract_steps, inject_walkthrough
from shared.prototypes import prototype_s3_key
from shared.validation_card_carry import CarriedCard, card_to_carry, carry
from shared.workspace_routing import Unroutable, hold_lookup
from shared.ws_repo import WorkspaceScope

PROTOTYPE_TYPE = 'prototype'
#: The 409 a save answers when its pin form's lookup row cannot be claimed (``hold_lookup``'s Unroutable: a row naming
#: another workspace, or one gone between the claim and its re-read), before it writes anything.
PIN_FORM_TAKEN_MESSAGE = 'This version\'s feedback form could not be saved; try again'

# Fields of a stored prototype row that describe THAT version (its object, the job
# that built it, how it was made), never a version made from its HTML. The sources
# and lineage (source_prd_id, derivation, methodology, prototype_format) carry.
_PROTOTYPE_ROW_FIELDS = frozenset({
    'pk', 'sk', 'document_id', 'title', 'base_title', 'version', 'version_allocation_id',
    'gsi1sk', 'created_at', 'updated_at', 'content', 'prototype_url',
    'prototype_etag', 'prototype_version_id', 'job_id',
    'edit_kind', 'edited_from_id', 'edited_by', 'restored_from_id', 'restored_from_version',
    'revised_from_id', 'revised_from_draft_id', 'revision_feedback', 'revise_job_id', 'llm_metadata',
    PIN_FORM_FIELD,
})


def put_prototype_html(s3: Any, bucket: str, project_id: str, doc_id: str, html: str,
                       api_base: str | None, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    """Create the write-once prototype object and return the winning S3 identity.

    A conditional conflict reads the existing winner instead of assuming the attempted
    content won: the key belongs to one allocation, so the object there is an earlier
    attempt of this same version (a replayed job, a retried request). In a workspace the
    object is under ``ws/{ws}/`` (``prototype_s3_key``, since 3h-S7's store).
    """
    key = prototype_s3_key(project_id, doc_id, workspace=workspace)
    try:
        response = s3.put_object(
            Bucket=bucket, Key=key, Body=html.encode('utf-8'),
            ContentType='text/html; charset=utf-8', IfNoneMatch='*',
            Metadata=prototype_object_metadata(doc_id, html, api_base, workspace=workspace),
        )
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') not in S3_CONDITIONAL_WRITE_CONFLICTS:
            raise
        response = s3.head_object(Bucket=bucket, Key=key)
    etag = response.get('ETag')
    if not etag:
        raise RuntimeError('S3 did not identify the winning prototype object.')
    identity = {'prototype_etag': etag}
    version_id = response.get('VersionId')
    if version_id:
        identity['prototype_version_id'] = version_id
    return identity


def read_prototype_html(s3: Any, bucket: str, project_id: str, doc_id: str, *,
                        workspace: WorkspaceScope | None) -> str:
    """A stored prototype version's HTML, ``workspace``'s object under ``ws/{ws}/`` (the deployment's when None)."""
    obj = s3.get_object(Bucket=bucket, Key=prototype_s3_key(project_id, doc_id, workspace=workspace))
    return obj['Body'].read().decode('utf-8')


class PrototypeStore:
    """Where prototype versions live: the projects table, the pins table, the bucket, in one scope.

    The store keeps its scope (``workspace``, since 3h-S7's store) and every function that takes a store passes
    ``store.workspace`` on: the rows in that scope's project partition, the objects under its prefix, a new version's
    pin form in its forms partition, and (in a workspace) that form's public lookup row in voc-workspaces
    (``lookups``), so the public submit routes its testers' pins to the workspace. A draft's start
    (shared/prototype_drafts.py ``draft_config``) and its Apply take the store's scope too (3h-S7's drafts).
    """

    def __init__(self, *, table: Any, pins_table: Any, s3: Any, bucket: str, api_base: str | None,
                 workspace: WorkspaceScope | None, lookups: Any = None) -> None:
        if not bucket:
            raise ConfigurationError('Prototype storage not configured')
        if workspace is not None and lookups is None:
            raise ConfigurationError("A workspace's prototype store needs the workspaces table (its pin forms' lookups)")
        self.lookups = lookups
        self.table = table
        self.pins_table = pins_table
        self.s3 = s3
        self.bucket = bucket
        self.api_base = api_base
        self.workspace = workspace


def version_from_html(store: PrototypeStore, project_id: str, source: Mapping[str, Any], html: str, *,
                      allocation_id: str, now: str, provenance: Mapping[str, Any],
                      expected_last_version: int | None = None, steps: list[dict] | None = None) -> dict:
    """``html`` as the next version of ``source``'s series; its row.

    A replay of an allocation that already landed returns that version and writes
    nothing. ``provenance`` (``edit_kind`` and its fields) is the caller's; the row
    keeps ``source``'s sources and lineage. ``expected_last_version`` (an applied
    draft: the version it was drafted on) makes a series that moved past it the
    stale-series ConflictError, checked before the form and the object are written
    and again, atomically, by ``persist_versioned_document``.

    The walkthrough (Part 1): ``steps`` None keeps the one ``html`` carries (Back to vN: the
    restored version's own), re-validated and re-injected; a list replaces it (a walkthrough
    save; an applied draft: its base's steps, the draft's model HTML having none); ``[]`` none.
    """
    existing = get_versioned_document_by_allocation(store.table, project_id, PROTOTYPE_TYPE, allocation_id,
                                                    workspace=store.workspace)
    if existing is not None:
        return existing
    base = series_base(dict(source))
    if expected_last_version is not None and \
            series_head_version(store.table, project_id, PROTOTYPE_TYPE, base, workspace=store.workspace) != expected_last_version:
        raise ConflictError(STALE_SERIES_MESSAGE)
    doc_id = versioned_document_id(project_id, PROTOTYPE_TYPE, allocation_id)
    card = card_to_carry(store.table, project_id, workspace=store.workspace)
    own = page_with_own_form(store, project_id, doc_id, base, html, now=now, steps=steps, card=card)
    fields = {key: value for key, value in source.items() if key not in _PROTOTYPE_ROW_FIELDS}
    fields.update({
        **own, 'content': '', 'prototype_format': 'html',
        **document_listing(project_id, now, workspace=store.workspace),
        'created_at': now, 'updated_at': now, **provenance,
    })
    item = persist_versioned_document(store.table, project_id, PROTOTYPE_TYPE, base, allocation_id, fields,
                                      expected_last_version=expected_last_version, workspace=store.workspace)
    carry(card, project_id, tables=(store.table, store.pins_table), document_id=str(item['document_id']),
          form_id=scoped_pin_form_id(doc_id, workspace=store.workspace),
          actor=stored_actor(provenance.get('edited_by')) or {}, workspace=store.workspace)
    return item


def page_with_own_form(store: PrototypeStore, project_id: str, doc_id: str, title: str, html: str, *, now: str,
                       steps: list[dict] | None = None, card: CarriedCard | None = None) -> dict[str, str]:
    """``html`` written as document ``doc_id``'s own page, and the row fields that name it: its S3 identity and, in a
    workspace, its own pin form (``PIN_FORM_FIELD``; a deployment row keeps none and is read with the deployment's
    formula, ``form_id_of``).

    The document's pin form first (in a workspace its public lookup row before it, so its testers' pins route there;
    a row naming another workspace is the 409 ``PIN_FORM_TAKEN_MESSAGE``), then ``html`` without the widget it
    carried (which names the form it came from), its walkthrough re-validated (``steps`` None keeps the one it holds,
    a list replaces it), the widget for THIS form with its standalone submit URL, and the write-once object with its
    ``pin-submit-url`` metadata (``put_prototype_html``). A new version and a duplicated prototype (G234: projects.py
    ``duplicate_document``) both go through here, so no copy's pins reach its source's form. ``card``: a new version's
    form is born carrying the project's Validate card (G185); a duplicate passes none."""
    if store.workspace is not None:
        try:
            hold_lookup(store.lookups, scoped_pin_form_id(doc_id, workspace=store.workspace), store.workspace, now)
        except Unroutable as error:
            raise ConflictError(PIN_FORM_TAKEN_MESSAGE) from error
    form_id = ensure_pin_form(store.pins_table, project_id, doc_id, title, workspace=store.workspace,
                              shape=card.born_with if card is not None else None)
    body = strip_pin_widget(html)
    body = inject_walkthrough(body, extract_steps(body) if steps is None else steps)
    page = inject_pin_widget(body, form_id, pin_submit_url(form_id, store.api_base))
    identity = put_prototype_html(store.s3, store.bucket, project_id, doc_id, page, store.api_base,
                                  workspace=store.workspace)
    return {**identity, **({PIN_FORM_FIELD: form_id} if store.workspace is not None else {})}


# What JavaScript's ``trimStart`` drops and Python's ``str.lstrip`` keeps: a byte-order mark (U+FEFF is
# not whitespace to Python). The SPA trims it before its own test, so this does too.
_LEADING_SPACE_OR_BOM = re.compile(r'^[\s\N{ZERO WIDTH NO-BREAK SPACE}]*')


def _is_inline_html(row: Mapping[str, Any], content: str) -> bool:
    """Inline ``content`` that is HTML: marked so, or starting like an HTML document.

    The SPA's rule for the same rows (``looksLikeHtmlDocument`` in frontend/src/components/prototypeSpec.ts,
    read by its Back to vN through ``backTarget``), so the button is offered exactly where this accepts:
    leading whitespace and a byte-order mark are skipped, as its ``trimStart`` skips them.
    """
    lead = _LEADING_SPACE_OR_BOM.match(content)
    start = lead.end() if lead else 0  # pragma: no mutate  the pattern matches every string (``*``)
    head = content[start:start + 200].lower()
    return row.get('prototype_format') == 'html' or head.startswith(('<!doctype html', '<html'))


# Neutral words: Back to vN, a draft's start and the outline all read a version's HTML here.
_EARLY_SPEC = 'This prototype is an early screen spec, not HTML. Build a new prototype instead.'
_HTML_GONE = "This version's HTML is no longer stored, so it cannot be read"


def version_html(s3: Any, bucket: str, project_id: str, row: Mapping[str, Any], *,
                 workspace: WorkspaceScope | None) -> str:
    """The HTML of a stored version: its object, or the HTML the oldest prototypes kept inline in ``content``.

    The same discriminator as the read path (``_with_signed_prototype_url`` in api/projects.py): a row
    with ``content`` has no object. Inline content that is not HTML (an early JSON screen spec) is a 400;
    an object that is gone is a 404. Back to vN reads its version's HTML here, and a draft job its base's.
    ``workspace``: the row's scope, whose object is read (under ``ws/{ws}/`` in a workspace).
    """
    content = row.get('content')
    if isinstance(content, str) and content:
        if not _is_inline_html(row, content):
            raise ValidationError(_EARLY_SPEC)
        return content
    try:
        return read_prototype_html(s3, bucket, project_id, str(row['document_id']), workspace=workspace)
    except ClientError as error:
        if is_missing_s3_object(error):
            raise NotFoundError(_HTML_GONE) from error
        raise


def restore_prototype_version(store: PrototypeStore, project_id: str, document: Mapping[str, Any],
                              version_id: str, body: Mapping[str, Any], *, now: str,
                              actor: Mapping[str, str]) -> dict:
    """Back to vN: a NEW version of the series carrying ``version_id``'s HTML.

    The prose restore's no-op check compares ``content``, which is empty on every
    S3-backed prototype row, so a prototype skips it: restoring a version whose HTML
    matches the newest writes one more version (D1 keeps it; nothing is lost).
    ``edit_id`` makes a retried request the same version.
    """
    source, latest = restore_rows(store.table, project_id, dict(document), version_id, workspace=store.workspace)
    allocation_id = f"restore:{version_id}:{validated_edit_id(body.get('edit_id'), version_id)}"
    html = version_html(store.s3, store.bucket, project_id, source, workspace=store.workspace)
    item = version_from_html(store, project_id, source, html, allocation_id=allocation_id, now=now, provenance={
        'edit_kind': EDIT_KIND_RESTORE, 'edited_from_id': latest['document_id'], 'edited_by': dict(actor),
        'restored_from_id': version_id, 'restored_from_version': source['version'],
    })
    return {'success': True, 'document': item}


def save_walkthrough(store: PrototypeStore, project_id: str, document: Mapping[str, Any], steps: list[dict],
                     edit_id: object, *, now: str, actor: Mapping[str, str]) -> tuple[dict, bool]:
    """``(the version, whether THIS call created it)``: ``document``'s HTML with ``steps`` (already valid) as the
    next version of its series; ``[]`` removes the walkthrough (docs/prototype-builder.md, Part 1).

    ``edit_kind: edit``, ``edited_by`` the saver, ``edited_from_id`` the version it came from. The series must
    still be at ``document``'s version (409 otherwise), and the same ``edit_id`` (else a digest of the steps)
    answers the version it already made. As Apply, a stale refusal whose own allocation landed meanwhile (two
    saves of one edit at once) answers that version.
    """
    key = validated_edit_id(edit_id, json.dumps(steps, sort_keys=True))
    allocation_id = f"walkthrough:{document['document_id']}:{key}"
    existing = get_versioned_document_by_allocation(store.table, project_id, PROTOTYPE_TYPE, allocation_id,
                                                    workspace=store.workspace)
    if existing is not None:
        return existing, False
    html = version_html(store.s3, store.bucket, project_id, document, workspace=store.workspace)
    try:
        item = version_from_html(store, project_id, document, html, allocation_id=allocation_id, now=now, provenance={
            'edit_kind': EDIT_KIND_EDIT, 'edited_by': dict(actor), 'edited_from_id': document['document_id'],
        }, expected_last_version=int(document['version']), steps=steps)
    except ConflictError:
        landed = get_versioned_document_by_allocation(store.table, project_id, PROTOTYPE_TYPE, allocation_id,
                                                      workspace=store.workspace)
        if landed is None:
            raise
        return landed, False
    return item, True
