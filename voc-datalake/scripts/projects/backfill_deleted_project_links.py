"""Remove the participant links of each project whose delete finished before 7.558.00 or left some (TENETS.md D5;
CHANGELOG 7.558.00).

Since 7.558.00 a project's delete removes its links to lists and people in voc-participants (``PROJECT#{id}`` /
``LIST#…`` and ``PERSON#…``) and the project from each linked list's and person's ``project_ids``
(lambda/shared/participants_lists.py ``delete_project_links``). A delete finished before then left both, and a
finished delete is never reopened, so this script, for one deployment:

1. reads the deployment's project registry (``PROJECT_IDS`` / ``{id}``, which a delete never removes: a strongly
   consistent Query of its partition, paged) and each listed project's ``META``, as
   scripts/projects/backfill_project_delete_audit.py does (run scripts/projects/backfill_review_registries.py first on
   a deployment with projects made before 7.48.00);
2. for each finished delete (``status: deleted``) reads its links' keys (``PROJECT_LINKS_READ``: strongly consistent,
   keys only) and counts them;
3. with ``--apply`` (and ``--operator``, who runs it, named in the summary), removes them as the delete now does,
   each list's or person's ``project_ids`` first, then the link, and writes no row of its own: the links are part
   of the project's delete, which its ``AUDIT#delete`` row records. So ``--apply`` is refused, removing nothing,
   while any finished delete with links has no such row (a delete finished before 7.199.00 whose write failed):
   run scripts/projects/backfill_project_delete_audit.py ``--apply`` first. A delete still under way is left to
   its own retry, which removes them.

DRY RUN BY DEFAULT: it reads, then prints the count of deleted projects with links, of their links and of those
with no audit row, never an id of a project, a list or a person. Idempotent: a second run finds none. It never
touches a live project's links, a list or a person beyond its ``project_ids``, or a workspace's rows: every link
route writes the deployment's (``workspace=None``), so a workspace holds links only as M2's copies, which M3's
delta deletes once their source is gone. Run it before the cut-over's flip (its last delta; best before M3's first
real run): the delta then deletes the links' copies in default (scripts/workspaces/migrate_copy.py, the projects
family's gone rule); after the flip nothing would remove them. Running ``--apply`` on a real deployment is the
owner's call; the dry run is read-only. Both tables are the one core stack's (``--stack``): voc-participants its
``ParticipantsTableName`` output, and voc-projects, however named, must be its ``ProjectsTableName``; the rest of
the command line is scripts/projects/one_off_cli.py's. It may be rerun at any time: it acts on every finished
delete with links. Run it once 7.558.00 is deployed to every writer (the projects API and the engagement API): a
delete an older function finished during the rollout, or a link an older writer put during a delete, is found only by
a run after that. Since 8.00.00 a link writer puts each link in one transaction with its project's check
(shared/participants_lists.py ``link_while_project_stands``), so a writer killed mid-call leaves none: once 8.00.00
is deployed to the engagement API, a run that finds nothing need not be repeated.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))  # one_off_cli is here; it puts lambda/ on the path too

import one_off_cli
from backfill_project_delete_audit import recorded_projects
from boto3.dynamodb.conditions import Key

from shared.company_personas import is_company_container
from shared.dynamo_paging import iter_query
from shared.participants_lists import PROJECT_LINKS_READ, delete_project_links, is_project_link
from shared.project_keys import DEPLOYMENT_PROJECT_REGISTRY_PK, project_pk
from shared.project_writes import PROJECT_DELETED_STATUS, project_meta_key


def finished_deletes(projects: Any) -> list[str]:
    """The ids of the projects the registry lists whose delete has finished (``status: deleted``; reads only)."""
    registry = iter_query(projects, {'KeyConditionExpression': Key('pk').eq(DEPLOYMENT_PROJECT_REGISTRY_PK),
                                     'ConsistentRead': True, 'ProjectionExpression': 'sk'})
    found = []
    for project_id in sorted({str(row.get('sk') or '') for row in registry}):
        if not project_id or '#' in project_id or is_company_container(project_id):
            continue
        meta = projects.get_item(Key=project_meta_key(project_id, workspace=None), ConsistentRead=True,
                                 ProjectionExpression='#status', ExpressionAttributeNames={'#status': 'status'})
        if (meta.get('Item') or {}).get('status') == PROJECT_DELETED_STATUS:
            found.append(project_id)
    return found


def link_count(participants: Any, project_id: str) -> int:
    """How many links the project's partition in voc-participants holds, read and judged as the delete reads and
    judges them (``PROJECT_LINKS_READ``, ``is_project_link``), so a dry run counts what ``--apply`` removes."""
    rows = iter_query(participants, {'KeyConditionExpression': Key('pk').eq(project_pk(project_id, workspace=None)),
                                     **PROJECT_LINKS_READ})
    return sum(1 for row in rows if is_project_link(row.get('sk')))


@dataclass(frozen=True)
class Found:
    """What a run found and did: the finished deletes with links, their links, those of them with no audit row,
    and the links removed."""

    with_links: int
    links: int
    unrecorded: int
    removed: int


def run(projects: Any, participants: Any, *, apply: bool) -> Found:
    """Find, and with ``apply`` remove. Refused (SystemExit, nothing removed) while any finished delete with links
    has no ``AUDIT#delete`` row: the links are part of that delete, so its record comes first
    (scripts/projects/backfill_project_delete_audit.py ``--apply``)."""
    recorded = recorded_projects(projects)
    pending = [(project_id, count) for project_id in finished_deletes(projects)
               if (count := link_count(participants, project_id))]
    unrecorded = sum(1 for project_id, _count in pending if project_id not in recorded)
    if apply and unrecorded:
        raise SystemExit(f'{unrecorded} finished delete(s) with links have no audit row: run '
                         'scripts/projects/backfill_project_delete_audit.py --apply first; nothing removed')
    removed = sum(delete_project_links(participants, project_id, workspace=None) for project_id, _count in pending) \
        if apply else 0
    return Found(len(pending), sum(count for _project, count in pending), unrecorded, removed)


def summary(found: Found, apply: bool, operator: str | None = None) -> str:
    """Counts only, and with ``apply`` the operator's id: never a project's, a list's or a person's id."""
    outcome = (f'{found.removed} removed (run by {operator})' if apply
               else 'none removed (dry run; --apply --operator ID removes them)')
    unrecorded = f', {found.unrecorded} with no audit row' if found.unrecorded else ''
    return f'{found.with_links} finished delete(s) with {found.links} participant link(s){unrecorded}; {outcome}'


#: The core stack's output naming voc-participants (core-stack.ts).
PARTICIPANTS_OUTPUT: Final = 'ParticipantsTableName'
#: The options the script adds to one_off_cli.COMMON_OPTIONS.
OPTIONS: Final = (
    ('--apply', {'action': 'store_true', 'help': 'remove the links, each list\'s or person\'s project_ids first'}),
)


def participants_name(options: argparse.Namespace, cloudformation: Any, projects_name: str) -> str:
    """voc-participants' name: the core stack's ``ParticipantsTableName`` output, and only when voc-projects is that
    same stack's (``ProjectsTableName``). A table named any other way (a flag, a ``PROJECTS_TABLE`` left over from
    another deployment) could pair one deployment's deletes with another's links, where a project id may be live (an
    export keeps its ids), so there is no flag for voc-participants and a voc-projects not the stack's is refused."""
    outputs = {str(output.get('OutputKey')): str(output.get('OutputValue') or '')
               for output in cloudformation.describe_stacks(StackName=options.stack)['Stacks'][0].get('Outputs', [])}
    if not outputs.get(PARTICIPANTS_OUTPUT):
        raise SystemExit(f'{options.stack} has no {PARTICIPANTS_OUTPUT} output')
    if outputs.get(one_off_cli.TABLE_OUTPUT) != projects_name:
        raise SystemExit(f'voc-projects is not {options.stack}\'s {one_off_cli.TABLE_OUTPUT}: both tables come from '
                         'the one stack (pass --stack, unset PROJECTS_TABLE)')
    return outputs[PARTICIPANTS_OUTPUT]


def participants_table(options: argparse.Namespace, projects_name: str) -> Any:
    """voc-participants, with the operator's own credentials, paired with voc-projects (``participants_name``)."""
    import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

    session = boto3.session.Session(region_name=options.region)
    return session.resource('dynamodb').Table(participants_name(options, session.client('cloudformation'),
                                                                projects_name))


def _act(projects: Any, options: argparse.Namespace) -> str:
    found = run(projects, participants_table(options, str(projects.name)), apply=options.apply)
    return summary(found, options.apply, options.operator)


#: What the command line's help says.
DESCRIPTION: Final = 'Remove the participant links of projects whose delete finished before 7.558.00.'
#: The command line (one_off_cli ``parse``: ``--apply`` needs a valid ``--operator``): the tests' handle on it.
parse_args = partial(one_off_cli.parse, DESCRIPTION, OPTIONS)


def main(argv: list[str] | None = None) -> int:
    """Find, and with ``--apply`` remove, on the tables the options name (one_off_cli ``main``)."""
    return one_off_cli.main(DESCRIPTION, OPTIONS, argv, _act)


if __name__ == '__main__':
    raise SystemExit(main())
