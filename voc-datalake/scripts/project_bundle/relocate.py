"""Place one project's bundle rows and objects in a workspace (the import's `--workspace`, docs/project-export.md).

A bundle holds the deployment's rows and objects (exporter.py refuses a workspace). In a workspace every key a
project's rows and objects have is the deployment's key inside the workspace (docs/multi-workspace.md, phase 3;
shared/scoped_keys.py ``scoped_pk``, ``scoped_object_key``), and each is checked against the builder the platform's
own stores use for it, so a row or object of any other kind is refused while the import is planned, never written:

* voc-projects: the project's partition (shared/project_keys.py ``project_pk``), its document versions
  (``version_partition_key``) and each comment series' threads (``comments_pk``); ``gsi1pk`` the workspace's
  project index (``project_type_pk``) or the project's documents' or personas' (``document_listing``,
  ``personas_index_pk``);
* voc-aggregates: the workspace's forms partition (shared/prototype_pins.py ``pin_forms_pk``) and each of the
  project's pin forms' pins (``pins_pk``). A pin form's id is the one its document gets in the workspace
  (remap.py ``pin_form_ids``), and every prototype row names it (``PIN_FORM_FIELD``), as a version made there does;
* the raw bucket: a persona's avatar under the workspace's ``avatars/`` (shared/avatar.py ``avatar_prefix``; a legacy
  flat ``avatars/{persona}.{ext}`` goes into its persona's folder, the only place a workspace's deletes look), the
  product documents under the project's own folder (``product_docs_prefix``), a prototype's page at its key
  (shared/prototypes.py ``prototype_s3_key``). The rows that name an object (an ``s3://`` avatar URI, a product
  document's keys, any other mention of a carried object's key) are rewritten to name its new key.

Any other index partition (``ws_repo.PARTITION_ATTRIBUTES``) on a row refuses: the workspace layer would refuse to
write it. Nothing here writes; importer.py writes through the workspace layer (``ws_table``).
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

from project_bundle.remap import Rewriter, lambda_on_path

if TYPE_CHECKING:
    from shared.ws_repo import WorkspaceScope

#: The row attributes holding an object's key (shared/product_sources.py: a product document's two keys, bare).
DOCUMENT_KEY_ATTRIBUTES = ('s3_raw_key', 's3_extracted_key')
#: A persona's avatar (shared/avatar.py ``avatar_url``): an ``s3://{bucket}/…`` URI.
AVATAR_ATTRIBUTE = 'avatar_url'
#: The index partitions a project's rows may carry (voc-projects' one index); every other one refuses.
PLACED_PARTITIONS = frozenset({'pk', 'gsi1pk', 'source'})  # `source` is a plain attribute on a pk table
PROJECTS, AGGREGATES = 'projects', 'aggregates'


class UnplacedError(Exception):
    """A row or object of the bundle that has no place in the workspace (its reason, for the plan's refusal)."""


def _helpers() -> SimpleNamespace:
    lambda_on_path()
    from shared import avatar, project_keys, prototype_pins, prototypes, scoped_keys, ws_repo

    return SimpleNamespace(avatar=avatar, keys=project_keys, pins=prototype_pins, prototypes=prototypes,
                           scoped=scoped_keys, ws=ws_repo)


@dataclass
class Placement:
    """Where project ``project_id`` (its id on the target) goes in ``scope``."""

    scope: WorkspaceScope
    project_id: str
    bucket: str
    _h: SimpleNamespace = field(default_factory=_helpers)

    def _scoped(self, value: str) -> str:
        return self._h.scoped.scoped_pk(self.scope, value)

    def _projects_partition(self, pk: str) -> str:
        keys, pid, scope = self._h.keys, self.project_id, self.scope
        placed = {keys.project_pk(pid, workspace=scope), keys.version_partition_key(pid, workspace=scope)}
        series = keys.comment_partition_ids(pk)
        if series is not None and series[0] == pid:
            placed.add(keys.comments_pk(pid, series[1], workspace=scope))
        target = self._scoped(pk)
        if target not in placed:
            raise UnplacedError(f'a row in partition {pk} is not one of project {pid}\'s')
        return target

    def _index(self, item: dict[str, Any]) -> str:
        keys, pid, scope = self._h.keys, self.project_id, self.scope
        listed_at = str(item.get('gsi1sk') or '')
        placed = {keys.project_type_pk(workspace=scope), keys.personas_index_pk(pid, workspace=scope),
                  keys.document_listing(pid, listed_at, workspace=scope)['gsi1pk']}
        target = self._scoped(str(item['gsi1pk']))
        if target not in placed:
            raise UnplacedError(f'row {item.get("pk")} / {item.get("sk")} is listed in index partition '
                                f'{item["gsi1pk"]}, not one of project {pid}\'s')
        return target

    def _aggregates_partition(self, item: dict[str, Any], forms: set[str]) -> str:
        pins, scope = self._h.pins, self.scope
        target = self._scoped(str(item['pk']))
        if target == pins.pin_forms_pk(workspace=scope) or target in {
                pins.pins_pk(form, workspace=scope) for form in forms}:
            return target
        raise UnplacedError(f'an aggregates row in partition {item["pk"]} is not one of project '
                            f'{self.project_id}\'s pin forms')

    def _prototype_form(self, item: dict[str, Any]) -> dict[str, Any]:
        """A prototype row of the project's own partition names its pin form in the workspace, as a version made there
        does (a series' bookkeeping rows in the versions partition are not one)."""
        keys, pins = self._h.keys, self._h.pins
        sk, document_id = str(item.get('sk', '')), item.get('document_id')
        if (item['pk'] != keys.project_pk(self.project_id, workspace=self.scope)
                or not sk.startswith(keys.PROTOTYPE_SK_PREFIX) or not isinstance(document_id, str) or not document_id):
            return item
        return {**item, pins.PIN_FORM_FIELD: pins.scoped_pin_form_id(document_id, workspace=self.scope)}

    def form_ids(self, rows: list[tuple[str, dict[str, Any]]]) -> set[str]:
        """The project's pin forms, by the ids their rows in the forms partition carry."""
        forms_pk = self._h.pins.pin_forms_pk(workspace=self.scope)
        return {str(item['form_id']) for table, item in rows
                if table == AGGREGATES and item.get('form_id') and self._scoped(str(item.get('pk', ''))) == forms_pk}

    def rows(self, rows: list[tuple[str, dict[str, Any]]]) -> list[tuple[str, dict[str, Any]]]:
        """Every row's keys in the workspace, or UnplacedError."""
        forms = self.form_ids(rows)
        placed = []
        for table, item in rows:
            extra = sorted(set(self._h.ws.PARTITION_ATTRIBUTES) & item.keys() - PLACED_PARTITIONS)
            if extra:
                raise UnplacedError(f'row {item.get("pk")} / {item.get("sk")} carries index partitions {extra}')
            moved = dict(item)
            if table == PROJECTS:
                moved['pk'] = self._projects_partition(str(item['pk']))
                if 'gsi1pk' in item:
                    moved['gsi1pk'] = self._index(item)
                moved = self._prototype_form(moved)
            else:
                moved['pk'] = self._aggregates_partition(item, forms)
            placed.append((table, moved))
        return placed

    def object_key(self, key: str) -> str:
        """A carried object's key in the workspace, or UnplacedError."""
        avatar, keys, pid, scope = self._h.avatar, self._h.keys, self.project_id, self.scope
        if key.startswith(avatar.AVATAR_KEY_PREFIX):
            rest = key.removeprefix(avatar.AVATAR_KEY_PREFIX)
            if '/' not in rest:  # a legacy flat avatar: into its persona's folder
                rest = f'{rest.rsplit(".", 1)[0]}/{rest}'
            target = f'{avatar.avatar_prefix(workspace=scope)}{rest}'
        else:
            target = self._h.scoped.scoped_object_key(scope, key)
            page = key.rsplit('/', 1)[-1].removesuffix('.html')
            if not (target.startswith(keys.product_docs_prefix(pid, workspace=scope))
                    or target == self._h.prototypes.prototype_s3_key(pid, page, workspace=scope)):
                raise UnplacedError(f'object {key} is none of project {pid}\'s (a prototype page, a product '
                                    'document, an avatar)')
        if not self._h.ws.has_plain_segments(target):
            raise UnplacedError(f'object {key} is not a plain key')
        return target

    def _named_keys(self, rows: Iterable[dict[str, Any]]) -> set[str]:
        """The object keys the rows name in their own attributes (they may name an object the bundle lacks)."""
        uri = f's3://{self.bucket}/'
        named = set()
        for item in rows:
            avatar_url = item.get(AVATAR_ATTRIBUTE)
            if isinstance(avatar_url, str) and avatar_url.startswith(uri):
                named.add(avatar_url.removeprefix(uri))
            named.update(str(item[name]) for name in DOCUMENT_KEY_ATTRIBUTES if item.get(name))
        return named

    def key_rewrite(self, object_keys: Iterable[str], rows: Iterable[dict[str, Any]]) -> Rewriter:
        """Each carried object's key and each key a row names -> its key in the workspace, as whole tokens."""
        return Rewriter({key: self.object_key(key) for key in {*object_keys, *self._named_keys(rows)}})
