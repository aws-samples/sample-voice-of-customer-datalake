"""Plan, then write, a bundle's projects into a target deployment (the import half).

The target is the deployment's own projects, or one workspace's with `--workspace` (target.py decides which, before
anything is planned: a deployment on workspaces takes an import into a workspace only, one that is not, into its own
scope only). Every project is PLANNED before anything is written, and one refusal stops the whole import:

* the project id already exists on the target (any META, a tombstone too; in a workspace, also an id another
  workspace claimed), unless `--new-ids`;
* the project id has the verification fixture provider's reserved shape (`proj_vf_` and 24 hex), unless `--new-ids`
  (7.93.00: the retention worker's gap check passes such a project);
* the owner's email matches no single user in the target pool (in a workspace: no editor or admin of it), and
  `--owner-email` does not either (or was not given) (people.py);
* in a workspace, a row or object with no place there (relocate.py).

A member whose email is not in the target pool (in a workspace: who is not a member of it) is dropped from `members`
and reported. The agent that created a project (`created_by_agent`) is deployment-local and dropped. The registry
rows go first: in the deployment, the project in its project registry and each comment partition's series in its
series registry (each put if absent, with boto3 alone, 7.48.00: an erasure by email finds the project and the threads
there); in a workspace, the id's claim and the workspace's registry row, the series' list rows and the pin forms'
lookup rows (workspace_writes.py). Then the objects, the aggregates rows, the project's other rows, and META last with
a condition (`attribute_not_exists`), so a half-written import never lists as a project and a race with another writer
is refused rather than overwritten. In a workspace every row goes through the workspace layer (`ws_table`).
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from botocore.exceptions import ClientError

from project_bundle import workspace_writes
from project_bundle.bundle import ObjectRecord, ProjectBundle, object_path
from project_bundle.deployment import Deployment
from project_bundle.people import resolve_members, resolve_owner
from project_bundle.relocate import Placement, UnplacedError
from project_bundle.remap import (
    Rewriter,
    fix_legacy_assignment,
    lambda_on_path,
    new_id_map,
    pin_form_ids,
    project_keys,
)
from project_bundle.target import DEPLOYMENT, Target
from project_bundle.users import TargetUser, UserDirectory

if TYPE_CHECKING:
    from shared.ws_repo import WorkspaceScope

NEW_ROW = workspace_writes.NEW_ROW


def _now() -> str:
    return datetime.now(UTC).isoformat()


def reserved_id_refusal(project_id: str) -> str | None:
    """Why a project id may not be imported as it is: the verification fixture provider's exact id shape (7.93.00;
    the retention worker's gap check passes such a project, live and never listed, so an import must never write one:
    shared/project_writes.py ``is_verification_fixture_project``); `--new-ids` mints a create's id instead."""
    lambda_on_path()
    from shared.project_writes import is_verification_fixture_project

    if is_verification_fixture_project(project_id):
        return f'project id {project_id} is reserved for the verification fixture; pass --new-ids'
    return None


def _put_if_absent(table: Any, item: dict[str, Any]) -> None:
    """Put a registry row only if its key is free (a row the stores, the backfill or an earlier import wrote is kept).
    boto3 and botocore only, so a plain import needs no Lambda dependency (docs/project-export.md)."""
    try:
        table.put_item(Item=item, ConditionExpression=NEW_ROW)
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') != 'ConditionalCheckFailedException':
            raise


def list_copied_series(table: Any, rows: list[dict[str, Any]], listed_at: str | None = None) -> None:
    """List each comment partition the rows hold (``DCOMMENTS#{project}#{series}``) in the deployment's series
    registry, put if absent, before anything of the project is written (7.48.00, projects 3g-d: an erasure by email
    finds a deployment's comment partitions there, so an imported reviewer's thread must be listed like one a store
    wrote). The row is shared/project_keys.py ``deployment_series_item``'s, the one a series' first thread puts
    (shared/document_comments.py ``list_deployment_series``; a test holds the two equal)."""
    lambda_on_path()
    keys = project_keys()
    series = dict.fromkeys(ids for ids in (keys.comment_partition_ids(row.get('pk')) for row in rows) if ids)
    for project_id, series_id in series:
        _put_if_absent(table, keys.deployment_series_item(project_id, series_id, listed_at or _now()))


def list_imported_project(table: Any, project_id: str, created_at: str) -> None:
    """List the imported project in the deployment's project registry (``PROJECT_IDS`` / ``{id}``, put if absent,
    7.48.00, projects 3g-d), before anything of the project is written, as a create does: the row is
    shared/project_keys.py ``deployment_project_item``'s, the one shared/project_writes.py
    ``register_deployment_project`` puts. An erasure by email finds a deleted project's rows through it."""
    lambda_on_path()
    _put_if_absent(table, project_keys().deployment_project_item(project_id, created_at))


PIN_SUBMIT_URL_METADATA_KEY = 'pin-submit-url'
DROPPED_META_ATTRIBUTES = ('created_by_agent',)


@dataclass
class ImportOptions:
    owner_email: str | None = None
    new_ids: bool = False


@dataclass
class PlannedObject:
    source: ObjectRecord
    key: str
    metadata: dict[str, str]
    rewrite_body: bool


@dataclass
class ProjectPlan:
    source_id: str
    project_id: str
    name: str
    owner: TargetUser | None = None
    rows: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    objects: list[PlannedObject] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    refusals: list[str] = field(default_factory=list)
    rewrite: Rewriter = field(default_factory=lambda: Rewriter({}))
    # In a workspace: the comment series the rows hold and the pin forms, listed before the rows (workspace_writes.py).
    series: list[str] = field(default_factory=list)
    forms: list[str] = field(default_factory=list)

    def lines(self) -> list[str]:
        kinds = Counter(f'{table} {str(item.get("sk", "")).split("#", 1)[0]}' for table, item in self.rows)
        owner = f'  owner: {self.owner.email} ({self.owner.sub})' if self.owner else '  owner: UNRESOLVED'
        return [
            f'{self.source_id} -> {self.project_id}  "{self.name}"', owner,
            *(f'  rows {kind}: {count}' for kind, count in sorted(kinds.items())),
            f'  S3 objects: {len(self.objects)}',
            *(f'  note: {note}' for note in self.notes),
            *(f'  REFUSED: {refusal}' for refusal in self.refusals),
        ]


def _target_meta(meta: dict[str, Any], owner: TargetUser, members: dict[str, TargetUser]) -> dict[str, Any]:
    """META (already rewritten) with the target owner and only the members that resolved.

    The rewrite turned resolved members' keys into their target subs; an unresolved member
    still carries its source sub and is dropped here, as is the owner listed as a member.
    """
    target = {key: value for key, value in meta.items() if key not in DROPPED_META_ATTRIBUTES}
    target.update(owner_sub=owner.sub, owner_username=owner.username, owner_email=owner.email)
    found = meta.get('members')
    stored: dict[str, Any] = found if isinstance(found, dict) else {}
    target['members'] = {
        user.sub: {**stored[user.sub], 'username': user.username, 'email': user.email}
        for user in members.values() if user.sub != owner.sub and isinstance(stored.get(user.sub), dict)
    }
    return target


def _plan_object(record: ObjectRecord, rewrite: Rewriter, api: tuple[str | None, str | None]) -> PlannedObject:
    """The target key and metadata; the pin submit URL points at the TARGET API, or is dropped."""
    source_api, target_api = api
    metadata = {key: rewrite.text(value) for key, value in record.metadata.items()}
    url = metadata.get(PIN_SUBMIT_URL_METADATA_KEY)
    if url is not None:
        if source_api and target_api and url.startswith(f'{source_api}/'):
            metadata[PIN_SUBMIT_URL_METADATA_KEY] = target_api + url.removeprefix(source_api)
        else:
            del metadata[PIN_SUBMIT_URL_METADATA_KEY]  # no connect-src to an API this deployment does not run
    return PlannedObject(source=record, key=rewrite.text(record.key), metadata=metadata,
                         rewrite_body=record.key.startswith('prototypes/') and record.key.endswith('.html'))


class Importer:
    def __init__(self, session: Any, deployment: Deployment, bundle_root: Path,
                 source: dict[str, Any], target: Target = DEPLOYMENT) -> None:
        dynamodb = session.resource('dynamodb')
        self.tables = {'projects': dynamodb.Table(deployment.projects_table),
                       'aggregates': dynamodb.Table(deployment.aggregates_table)}
        self.s3 = session.client('s3')
        self.users = UserDirectory(session.client('cognito-idp'), deployment.user_pool_id)
        self.deployment = deployment
        self.root = bundle_root
        self.source = source
        self.target = target
        self.scope = target.scope

    def _meta_key(self, project_id: str) -> dict[str, str]:
        return {'pk': project_keys().project_pk(project_id, workspace=self.scope), 'sk': 'META'}

    def _id_refusal(self, project_id: str) -> str | None:
        """Why the project's id is taken on the target: its META in the target's scope (a tombstone too), or in a
        workspace its id claimed for another workspace (ids are unique across the deployment's workspaces)."""
        key, projects = self._meta_key(project_id), self.tables['projects']
        if self.scope is None:
            found = projects.get_item(Key=key, ConsistentRead=True)
        else:
            found = workspace_writes.view(self.scope, projects).get_item(key, ConsistentRead=True)
            if workspace_writes.claimed_elsewhere(projects, self.scope, project_id):
                return f'project id {project_id} is claimed by another workspace on the target; pass --new-ids'
        return f'project {project_id} already exists on the target; pass --new-ids' if 'Item' in found else None

    def _id_map(self, rows: list[dict[str, Any]], source_id: str, options: ImportOptions) -> dict[str, str]:
        """`--new-ids`' map; in a workspace without it, each pin form's id there (``pin_form_ids``)."""
        if options.new_ids:
            return new_id_map(rows, source_id, workspace=self.scope)
        return {} if self.scope is None else pin_form_ids(rows, source_id, {}, workspace=self.scope)

    def plan(self, project: ProjectBundle, options: ImportOptions) -> ProjectPlan:
        summary, source_id = project.summary, project.project_id
        id_map = self._id_map([item for _, item in project.rows], source_id, options)
        plan = ProjectPlan(source_id=source_id, project_id=id_map.get(source_id, source_id),
                           name=str(summary.get('name') or ''))
        if refusal := self._id_refusal(plan.project_id):
            plan.refusals.append(refusal)
        if refusal := reserved_id_refusal(plan.project_id):
            plan.refusals.append(refusal)
        plan.owner = resolve_owner(summary, self.users, options.owner_email, self.target, plan.notes, plan.refusals)
        members = resolve_members(summary, self.users, self.target, plan.notes)
        if plan.owner is None:
            return plan
        subs = {str(summary.get('owner_sub') or ''): plan.owner.sub} | {old: u.sub for old, u in members.items()}
        rewrite = Rewriter({str(self.source.get('bucket') or ''): self.deployment.bucket} | subs | id_map)
        plan.rows = [(table, fix_legacy_assignment(rewrite.value(item))) for table, item in project.rows]
        api = (self.source.get('api_base'), self.deployment.api_base)
        plan.objects = [_plan_object(record, rewrite, api) for record in project.objects]
        plan.rewrite = rewrite
        if self.scope is not None:
            try:
                self._place(plan, self.scope)
            except UnplacedError as error:
                plan.refusals.append(str(error))
                return plan
        meta_key = self._meta_key(plan.project_id)
        plan.rows = [(table, _target_meta(row, plan.owner, members)
                      if table == 'projects' and {'pk': row.get('pk'), 'sk': row.get('sk')} == meta_key else row)
                     for table, row in plan.rows]
        return plan

    def _place(self, plan: ProjectPlan, scope: WorkspaceScope) -> None:
        """The plan's rows and objects moved into the workspace (relocate.py), its series and pin forms noted for the
        registry writes (workspace_writes.py); UnplacedError for one with no place there."""
        keys = project_keys()
        plan.series = [ids[1] for table, row in plan.rows
                       if table == 'projects' and (ids := keys.comment_partition_ids(row.get('pk')))]
        placement = Placement(scope, plan.project_id, self.deployment.bucket)
        plan.forms = sorted(placement.form_ids(plan.rows))
        placed = placement.rows(plan.rows)
        rewrite_keys = placement.key_rewrite([planned.key for planned in plan.objects], [row for _, row in placed])
        plan.rows = [(table, rewrite_keys.value(row)) for table, row in placed]
        for planned in plan.objects:
            planned.key = rewrite_keys.text(planned.key)

    def _body(self, planned: PlannedObject, rewrite: Rewriter) -> bytes:
        body = object_path(self.root, planned.source.key).read_bytes()
        if not planned.rewrite_body:
            return body
        text = rewrite.text(body.decode('utf-8'))
        source_api, target_api = self.source.get('api_base'), self.deployment.api_base
        if source_api and target_api:
            text = text.replace(f'{source_api}/', f'{target_api}/')
        return text.encode('utf-8')

    def _table(self, name: str) -> Any:
        """The table the rows are written to: the deployment's, or seen through the workspace (``ws_table``)."""
        table = self.tables[name]
        return table if self.scope is None else workspace_writes.view(self.scope, table)

    def _register(self, plan: ProjectPlan, created_at: str) -> None:
        # The registry rows first, before any object or row (7.48.00): an import stopped later leaves a listed
        # project or series with nothing in it, which a walk reads as nothing, never an unlisted one.
        projects = self.tables['projects']
        if self.scope is None:
            list_imported_project(projects, plan.project_id, created_at)
            list_copied_series(projects, [item for table, item in plan.rows if table == 'projects'])
            return
        workspace_writes.register(projects, self.scope, plan.project_id, created_at, plan.series, _now())
        workspace_writes.hold_pin_forms(self.target.workspaces, self.scope, plan.forms, _now())

    def write(self, plan: ProjectPlan) -> None:
        meta_key = self._meta_key(plan.project_id)
        meta = next(item for table, item in plan.rows
                    if table == 'projects' and {'pk': item['pk'], 'sk': item['sk']} == meta_key)
        self._register(plan, str(meta.get('created_at') or _now()))
        for planned in plan.objects:
            extra = {key: value for key, value in (('ContentType', planned.source.content_type),
                                                    ('CacheControl', planned.source.cache_control)) if value}
            self.s3.put_object(Bucket=self.deployment.bucket, Key=planned.key, Body=self._body(planned, plan.rewrite),
                               Metadata=planned.metadata, **extra)
        for table in ('aggregates', 'projects'):  # aggregates first; META held back for the conditional put
            with self._table(table).batch_writer() as batch:
                for row_table, item in plan.rows:
                    if row_table == table and {'pk': item.get('pk'), 'sk': item.get('sk')} != meta_key:
                        batch.put_item(Item=item)
        if self.scope is None:
            self.tables['projects'].put_item(Item=meta, ConditionExpression=NEW_ROW)
        else:
            self._table('projects').put_item(meta, ConditionExpression=NEW_ROW)
