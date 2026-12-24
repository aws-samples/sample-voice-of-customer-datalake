"""Rewrite a project's rows and objects for another deployment.

Three kinds of reference change between deployments, and all are rewritten as whole TOKENS
(never inside a longer id: `persona_x_1` is not rewritten inside `persona_x_10`), in every
string value, every map key, every sort key and every S3 key:

* the raw bucket name (`s3://<bucket>/avatars/…` URIs);
* the owner's and members' Cognito subs (matched to the target user pool by email);
* with `--new-ids`, every id the project owns: the project id, persona ids, document ids, the
  comment series ids and prototype pin form ids derived from them.

`--new-ids` derives the new ids with the platform's own helpers (`lambda/shared`), so a
derived id (a versioned document id, a series id, a pin form id) is exactly what the
platform would compute for the new project; those helpers are imported only then. A legacy
version assignment's sort key is rebuilt by `shared/project_keys.py` (standard library only).
"""
from __future__ import annotations

import re
import sys
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from shared.ws_repo import WorkspaceScope

# Characters an id is made of: a match must not touch one on either side.
_ID_CHARS = r'A-Za-z0-9_\-'


class Rewriter:
    """Replace whole tokens by a fixed map, recursively through a DynamoDB item."""

    def __init__(self, mapping: Mapping[str, str]) -> None:
        self.mapping = {old: new for old, new in mapping.items() if old and old != new}
        alternatives = '|'.join(re.escape(old) for old in sorted(self.mapping, key=len, reverse=True))
        self._pattern = (re.compile(f'(?<![{_ID_CHARS}])(?:{alternatives})(?![{_ID_CHARS}])')
                         if alternatives else None)

    def text(self, value: str) -> str:
        if self._pattern is None:
            return value
        return self._pattern.sub(lambda match: self.mapping[match.group(0)], value)

    def value(self, value: Any) -> Any:
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, dict):
            return {self.text(key) if isinstance(key, str) else key: self.value(member)
                    for key, member in value.items()}
        if isinstance(value, list):
            return [self.value(member) for member in value]
        if isinstance(value, set):
            return {self.value(member) for member in value}
        return value


def fix_legacy_assignment(item: dict[str, Any]) -> dict[str, Any]:
    """Re-derive a legacy version assignment's sort key from its (rewritten) source sk.

    The key is `LEGACY_ASSIGNMENT#{counter sk}#{sha256(source_document_sk)}`
    (`shared/project_keys.py` `legacy_assignment_key`), so a new document id changes it.
    """
    sk, source = str(item.get('sk', '')), item.get('source_document_sk')
    # The counter's sk sits between the sk's first '#' and its last one.
    counter_key = {'pk': str(item.get('pk', '')), 'sk': sk.rpartition('#')[0].partition('#')[2]}
    keys = project_keys()
    if not isinstance(source, str) or not sk.startswith(keys.legacy_assignment_prefix(counter_key)):
        return item
    return {**item, **keys.legacy_assignment_key(counter_key, source)}


class WorkspaceRefusedError(ValueError):
    """The exporter was given a workspace: it reads the deployment's projects only."""


def deployment_only(workspace: object) -> None:
    """Refuse a workspace to the exporter (docs/multi-workspace.md, 3h: a bundle holds the deployment's projects, so a
    workspace's project is never read as if it were the deployment's; to move a workspace's data, use the workspace
    export). The importer writes into a workspace with ``--workspace`` (importer.py, target.py)."""
    if workspace is not None:
        raise WorkspaceRefusedError('a project bundle exports the deployment\'s projects only; '
                                    'a workspace is refused')


def lambda_on_path() -> None:
    lambda_dir = str(Path(__file__).resolve().parents[2] / 'lambda')
    if lambda_dir not in sys.path:
        sys.path.insert(0, lambda_dir)


def project_keys() -> Any:
    """`shared/project_keys.py`, the one builder of a project's keys (standard library only: no virtualenv); the
    exporter reads the versions partition through it too."""
    lambda_on_path()
    from shared import project_keys

    return project_keys


def _shared_helpers() -> SimpleNamespace:
    """`lambda/` on the path, then the id helpers (they need the repo's virtualenv)."""
    lambda_on_path()
    from shared import document_history, document_series, document_versions, ids, project_keys, prototype_pins

    return SimpleNamespace(history=document_history, series=document_series, versions=document_versions,
                           ids=ids, pins=prototype_pins, keys=project_keys)


def _fresh(ids: Any, old: str) -> str:
    prefix = old.split('_', 1)[0] if '_' in old else 'doc'
    return ids.timestamped_id(prefix)


def _is_document_row(item: dict[str, Any], pk: str) -> bool:
    document_id = item.get('document_id')
    return (item.get('pk') == pk and isinstance(document_id, str) and bool(document_id)
            and str(item.get('sk', '')).endswith(f'#{document_id}') and item.get('sk') != 'META')


def _allocated_ids(helpers: SimpleNamespace, rows: list[dict[str, Any]], old_pid: str,
                   new_pid: str) -> dict[str, str]:
    """A versioned document's id is derived from the project id and its allocation."""
    found = {}
    versions_pk = helpers.keys.version_partition_key(old_pid, workspace=None)
    for item in rows:
        allocation, document_type, document_id = (item.get('allocation_id'), item.get('document_type'),
                                                  item.get('document_id'))
        if item.get('pk') == versions_pk and allocation and document_id:
            found[str(document_id)] = helpers.versions.versioned_document_id(new_pid, str(document_type),
                                                                             str(allocation))
    return found


def _series_ids(helpers: SimpleNamespace, documents: list[dict[str, Any]], old_pid: str, new_pid: str,
                rewrite: Rewriter) -> dict[str, str]:
    history, series, versions = helpers.history, helpers.series, helpers.versions
    mapped = {}
    for document in documents:
        document_type = versions.managed_document_type(document)
        if document_type in series.COMMENTABLE_TYPES:
            base_old = history.series_base(document)
            base_new = history.series_base(rewrite.value(document))
            mapped[series.series_id(old_pid, document_type, base_old)] = series.series_id(new_pid, document_type, base_new)
    return mapped


def _documents(rows: list[dict[str, Any]], old_pid: str) -> list[dict[str, Any]]:
    """The project's document rows (in its own partition, the bundle's deployment-shaped ``PROJECT#{id}``)."""
    pk = f'PROJECT#{old_pid}'
    return [item for item in rows if _is_document_row(item, pk)]


def pin_form_ids(rows: list[dict[str, Any]], old_pid: str, mapping: Mapping[str, str], *,
                 workspace: WorkspaceScope | None) -> dict[str, str]:
    """Each document's pin form id in the bundle (the deployment's ``pin_form_id``) -> the one its document (its new
    id when ``mapping`` gives one) gets in ``workspace`` (shared/prototype_pins.py ``scoped_pin_form_id``: the
    deployment's own formula when None, a hash that also takes the workspace id in one)."""
    pins = _shared_helpers().pins
    found = {}
    for document in _documents(rows, old_pid):
        old_doc = str(document['document_id'])
        new_doc = mapping.get(old_doc, old_doc)
        found[pins.pin_form_id(old_doc)] = pins.scoped_pin_form_id(new_doc, workspace=workspace)
    return found


def new_id_map(rows: list[dict[str, Any]], old_pid: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    """Every id the project owns -> a fresh one (the `--new-ids` map), its pin forms' as ``workspace`` (the target's
    scope, a ``WorkspaceScope`` or None) names them (``pin_form_ids``)."""
    helpers = _shared_helpers()
    ids = helpers.ids
    new_pid = _fresh(ids, old_pid)
    pk = f'PROJECT#{old_pid}'
    mapping = {old_pid: new_pid}
    for item in rows:
        sk = str(item.get('sk', ''))
        persona_id = sk.removeprefix('PERSONA#')
        if item.get('pk') == pk and persona_id != sk and persona_id and '#' not in persona_id:
            mapping[persona_id] = _fresh(ids, persona_id)
    documents = _documents(rows, old_pid)
    allocated = _allocated_ids(helpers, rows, old_pid, new_pid)
    for document in documents:
        old_doc = str(document['document_id'])
        mapping[old_doc] = allocated.get(old_doc) or _fresh(ids, old_doc)
    mapping.update(pin_form_ids(rows, old_pid, mapping, workspace=workspace))
    mapping.update(_series_ids(helpers, documents, old_pid, new_pid, Rewriter(mapping)))
    return mapping
