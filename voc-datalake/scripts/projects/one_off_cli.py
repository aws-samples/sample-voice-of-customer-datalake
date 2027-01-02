"""The command line the one-off project scripts share (scripts/projects/sweep_deleted_project_reviews.py,
backfill_project_delete_audit.py): a dry run unless ``--apply``, which needs ``--operator`` (who runs it, the rows'
actor: an id, never an email), and voc-projects named by a flag, the environment or the core stack's output.

Each script is run from voc-datalake/ with ``.venv/bin/python scripts/projects/<script>.py`` (a dry run), then with
``--apply --operator ID``; the table name is ``--projects-table``, else the PROJECTS_TABLE environment, else the core
stack's ProjectsTableName output (``--stack``, ``--region``). Importing this module puts ``lambda/`` on the path, so a
script's keys, lookups and rows are the ones the API uses."""
from __future__ import annotations

import argparse
import os
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

# `scripts/`, for `operator_common` (the one CloudFormation output lookup the operator scripts share), which puts
# `lambda/` on the path for the scripts' `shared.*` imports.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from operator_common import stack_output

#: An operator's id: a user sub (a UUID) or a role's name, no spaces and no ``@`` (never a person's name or address).
OPERATOR_ID_RE: Final = re.compile(r'[A-Za-z0-9._:/-]{1,128}')


def operator_actor(operator: object) -> dict[str, str]:
    """The ``actor`` of a row a one-off script writes with ``--apply``: who ran it, by an id (a user sub or a role's
    name), never an email (lambda/shared/delete_audit.py: an audit row never holds one). Raises ValueError for an empty
    one, or anything shaped otherwise than an id (``OPERATOR_ID_RE``: an address, a name with spaces)."""
    if not isinstance(operator, str) or not OPERATOR_ID_RE.fullmatch(operator):
        raise ValueError('--operator takes the id of who runs --apply (a user sub or a role name), never an email')
    # Its own kind: an id the operator gave, not a signed-in admin's sub (lambda/shared/delete_audit.py's kinds).
    return {'sub': operator, 'kind': 'operator'}


#: The core stack's output naming voc-projects (core-stack.ts).
TABLE_OUTPUT: Final = 'ProjectsTableName'
#: Every one-off script's options; a script adds its own after them.
COMMON_OPTIONS: Final[tuple[tuple[str, dict[str, Any]], ...]] = (
    ('--region', {'help': 'the AWS region (else the configured one)'}),
    ('--stack', {'default': 'VocCoreStack', 'help': f'the core stack, whose {TABLE_OUTPUT} names the table'}),
    ('--projects-table', {'help': 'the voc-projects table (else PROJECTS_TABLE, else the stack output)'}),
    ('--operator', {'help': 'with --apply: who runs it, the rows\' actor (an id: a user sub or a role name, never an '
                            'email)'}),
)


#: voc-workspaces, where a workspace's delete records are copied (its ``AUDIT#WS#{ws}``, lambda/shared/delete_audit.py
#: ``_put_twin``, which finds the table by the ``WORKSPACES_TABLE`` environment): a script that deletes a workspace's
#: rows takes it, and its ``--apply`` refuses to delete one without it (``require_workspace_copies``).
WORKSPACES_TABLE_OPTION: Final[tuple[str, dict[str, Any]]] = (
    '--workspaces-table', {'help': "voc-workspaces, where a workspace's delete records are copied (else the "
                                   'WORKSPACES_TABLE environment, read when the run starts)'})

#: Why a workspace's delete is refused without voc-workspaces named.
WORKSPACE_COPIES_NEEDED: Final = ("a workspace's delete records are copied into its own audit (voc-workspaces "
                                  'AUDIT#WS#{ws}, its export\'s): pass --workspaces-table')


def name_workspaces_table(name: object) -> bool:
    """Point the delete records' workspace copy at voc-workspaces ``name`` (the ``WORKSPACES_TABLE`` environment
    lambda/shared/delete_audit.py reads), when one is named; answers whether a table is named now (the flag or the
    environment)."""
    if isinstance(name, str) and name:
        os.environ['WORKSPACES_TABLE'] = name
    return bool(os.environ.get('WORKSPACES_TABLE'))


def require_workspace_copies(deletes_in_a_workspace: bool) -> None:
    """Stop, before any delete, a run that would delete a workspace's rows while no voc-workspaces is named: its
    records would land in the deployment's ``AUDIT#delete`` only, never the workspace's own audit (the copy is best
    effort, its failure only logged), so the workspace's export would not show them (TENETS.md D4, D5)."""
    if deletes_in_a_workspace and not os.environ.get('WORKSPACES_TABLE'):
        raise SystemExit(WORKSPACE_COPIES_NEEDED)


def apply_option(help_text: str) -> tuple[str, dict[str, Any]]:
    """A script's ``--apply`` (its options name it: ``parse`` reads it), a flag whose ``help_text`` says what it
    writes; without it the script is a dry run."""
    return '--apply', {'action': 'store_true', 'help': help_text}


def parse(description: str, options: tuple[tuple[str, dict[str, Any]], ...], argv: list[str] | None) -> argparse.Namespace:
    """``COMMON_OPTIONS`` and ``options`` (one of them ``--apply``) read from ``argv``; the table name defaults to the
    ``PROJECTS_TABLE`` environment; ``--apply`` without a valid ``--operator`` stops here, before any read."""
    parser = argparse.ArgumentParser(description=description)
    for flag, settings in (*COMMON_OPTIONS, *options):
        parser.add_argument(flag, **settings)
    parser.set_defaults(projects_table=os.environ.get('PROJECTS_TABLE'))
    parsed = parser.parse_args(argv)
    if parsed.apply:
        try:
            operator_actor(parsed.operator)
        except ValueError as error:
            parser.error(str(error))
    return parsed


def table_name(args: argparse.Namespace, cloudformation: Any) -> str:
    """voc-projects' name: ``--projects-table`` (or ``PROJECTS_TABLE``), else the core stack's output."""
    return str(args.projects_table or stack_output(cloudformation, args.stack, TABLE_OUTPUT, 'pass --projects-table'))


def main(description: str, options: tuple[tuple[str, dict[str, Any]], ...], argv: list[str] | None,
         act: Callable[[Any, argparse.Namespace], str]) -> int:
    """A one-off script's run: its command line read (``parse``), then ``act`` on voc-projects (it finds, and with
    ``--apply`` writes) and its summary printed."""
    parsed = parse(description, options, argv)
    print(act(projects_table(parsed), parsed))
    return 0


def projects_table(options: argparse.Namespace) -> Any:
    """voc-projects, with the operator's own credentials."""
    import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

    session = boto3.session.Session(region_name=options.region)
    return session.resource('dynamodb').Table(table_name(options, session.client('cloudformation')))
