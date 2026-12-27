"""Every attribute a project's ``META`` row in ``voc-projects`` may store (8.00.00, G140; TENETS.md D7).

The row a project is: its name, purpose, filters, sharing and counters. Its personas, documents and other rows share
its partition (the documents: shared/catalogue_documents.py). shared/test/test_data_catalogues.py runs the REST
writers (create, edit, visibility, a member's add) and fails when one stores an attribute that has no entry here.
Allowed values are read from the code that enforces them.
"""
from __future__ import annotations

from typing import Final

from shared.catalogue_kit import Dataset, field
from shared.project_access import MEMBER_ROLES, VISIBILITIES

#: The writers, in a project's life order (the served catalogue's ``steps``).
STEPS: Final[dict[str, str]] = {
    'create': 'POST /projects (api/projects.py create_project; in a workspace with its registry row and id claim, '
              'shared/project_writes.py)',
    'edit': 'PUT /projects/{id}: name, description, purpose, status, filters',
    'sharing': 'PUT /projects/{id}/visibility, the members routes and POST /projects/{id}/owner',
    'counters': "A persona's or a document's create or delete, in the same transaction as the child row",
    'validation': 'The Validate step (shared/project_validation.py)',
    'delete': 'DELETE /projects/{id}: the fence, then the tombstone (api/projects.py delete_project)',
    'retention': "voc-retention's erasure by email: a person's address removed (jobs/retention/project_people.py)",
}

#: ``status``: a project's states (api/projects.py ``update_project`` accepts the first two; the delete sets the rest).
PROJECT_STATUSES: Final = ('active', 'archived', 'deleting', 'deleted')

_C: Final = ('create',)

FIELDS: Final = (
    # keys and indexes
    field('pk', 'string', _C, '`PROJECT#{project_id}` (a workspace project: `WS#{ws}#PROJECT#{project_id}`): the '
          "project's partition, its personas and documents beside this row", always=True, key=True),
    field('sk', 'string', _C, "`META`: the project's own row", always=True, key=True),
    field('gsi1pk', 'string', ('create', 'delete'), '`TYPE#PROJECT` (a workspace: `WS#{ws}#TYPE#PROJECT`; index '
          'gsi1-by-type, the project list); removed when its delete begins', key=True),
    field('gsi1sk', 'string', ('create', 'delete'), 'When it was created (gsi1-by-type); removed with gsi1pk',
          key=True),
    # the project
    field('project_id', 'string', _C, '`proj_{stamp}_{suffix}`: unique in the deployment (a workspace project '
          'claims it, `PROJECT_ID#{id}`)', always=True),
    field('name', 'string', ('create', 'edit'), "The project's name, as a person typed it", pii='derived_text'),
    field('description', 'string', ('create', 'edit'), 'What it is about, as a person typed it', pii='derived_text'),
    field('purpose', 'string', ('create', 'edit'), 'What it is for (at most 2,000 characters): how a later agent '
          'run matches an issue to it', pii='derived_text'),
    field('status', 'string', ('create', 'edit', 'delete'), "The project's state: a person archives it, its "
          'delete marks it `deleting`, then `deleted`', always=True, values=PROJECT_STATUSES),
    field('filters', 'map', ('create', 'edit'), "The feedback its generations read: `sources`, `categories`, "
          '`sentiments` and `days` (api/projects.py validated_project_filters)'),
    field('created_at', 'string', _C, 'When it was created (ISO 8601)'),
    field('updated_at', 'string', ('create', 'edit', 'sharing', 'counters'), 'When it last changed (ISO 8601)'),
    field('persona_count', 'number', ('create', 'counters'), 'How many personas it holds'),
    field('document_count', 'number', ('create', 'counters'), 'How many documents it holds'),
    # sharing
    field('visibility', 'string', ('create', 'sharing'), '`private` (the default): its owner, members and the '
          "scope's admins; `public`: every signed-in member of the scope", values=tuple(sorted(VISIBILITIES))),
    field('owner_sub', 'string', ('create', 'sharing'), "The owner's Cognito sub", pii='personal'),
    field('owner_username', 'string', ('create', 'sharing', 'retention'), "The owner's username", pii='personal'),
    field('owner_email', 'string', ('create', 'sharing', 'retention'), "The owner's email address", pii='personal'),
    field('members', 'map', ('create', 'sharing', 'retention'), '`{sub: {role, username, email, added_by, '
          'added_at}}`: the invited members and their role', pii='personal', values=tuple(sorted(MEMBER_ROLES))),
    field('created_by_agent', 'string', _C, 'The agent that created it for its owner (an agent run)'),
    # the Validate step
    field('validation', 'map', ('validation',), 'The Validate step: its criteria, the testers card and its '
          'revision (shared/project_validation.py)'),
    # the delete
    field('deletion_started_at', 'string', ('delete',), 'When its delete began (the fence): from then on it is '
          'read as gone, and a stopped delete is resumed from it'),
    field('deleted_at', 'string', ('delete',), 'When its delete finished: the row stays, as its tombstone'),
)

DATASET: Final = Dataset('projects', 'voc-projects', STEPS, FIELDS)
