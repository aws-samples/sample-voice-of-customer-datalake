"""What the operator scripts under ``scripts/`` share: ``lambda/`` on ``sys.path``, one CloudFormation output lookup,
one read of functions' configurations, the projects table setting a workspace claim is written under
(``projects_table_named``), a paged Scan (``scan_all``) and the command line of a one-table backfill
(``one_table_backfill``).

The backfill and retention scripts import ``shared.*`` from ``lambda/`` and read table names from the core
stack's outputs when the operator does not pass them. Each script puts ``scripts/`` on ``sys.path`` (it is
not a package) and imports this module first; importing it puts ``lambda/`` on the path for the
``shared.*`` imports that follow. ``scripts/audit/stack_outputs.py`` follows calls to ``stack_output``
across files, so every caller's output key is still checked against the ``CfnOutput`` ids the CDK app
declares.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from collections.abc import Callable, Generator, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lambda'))


def scan_all(table: Any, on_page: Callable[[], None] | None = None, **kwargs: Any) -> Iterator[dict]:
    """Every item a Scan returns, following LastEvaluatedKey; ``on_page`` called before each page (7.603.00)."""
    while True:
        if on_page is not None:
            on_page()
        response = table.scan(**kwargs)
        yield from response.get('Items', [])
        last_key = response.get('LastEvaluatedKey')
        if not last_key:
            return
        kwargs['ExclusiveStartKey'] = last_key


def workspace_arg(value: str) -> Any:
    """An argparse ``type``: a workspace id (``--workspace``) as its ``WorkspaceScope`` (shared/ws_repo.py);
    ``ArgumentTypeError`` for anything else."""
    from shared.workspace_ids import is_workspace_id
    from shared.ws_repo import WorkspaceScope

    if not is_workspace_id(value):
        raise argparse.ArgumentTypeError(f'{value!r} is not a workspace id (ws_ and 26 characters)')
    return WorkspaceScope(value)


def one_table_backfill(argv: list[str] | None, *, description: str, table: str, writes: str) -> tuple[Any, bool]:
    """A one-table backfill's command line: ``--<table>-table`` (required), ``--region``, ``--apply`` (writes
    ``writes``; a dry run without it). The table (boto3, imported here so a script imports without AWS config) and
    whether to apply."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(f'--{table}-table', required=True, help=f'the voc-{table} table name')
    parser.add_argument('--region', help='AWS region (default: the configured one)')
    parser.add_argument('--apply', action='store_true', help=f'write {writes} (default: dry run)')
    args = vars(parser.parse_args(argv))
    import boto3

    name = args[f'{table}_table']
    return boto3.session.Session(region_name=args['region']).resource('dynamodb').Table(name), bool(args['apply'])


@dataclass
class ListingCounts:
    """What a listing backfill counted (a script's report adds what it read): ``listed``, each row it put (or, dry,
    would put); ``present``, those already there (its conditional put refused); ``left``, those it does not list."""
    listed: int = 0
    present: int = 0
    left: int = 0

    def count_put(self, put: bool) -> None:
        """One row listed (``put``: the conditional put wrote it, or the run is dry) or found already there."""
        if put:
            self.listed += 1
        else:
            self.present += 1

    def summary(self, found: str, left: str, *, apply: bool) -> str:
        """The run's one line: ``found`` (what it read, counted), then the counts, ``left`` naming what it left."""
        verb = 'listed' if apply else 'would be listed'
        return (f'{found}; {self.listed} {verb}; {self.present} already listed; {self.left} {left}'
                + ('' if apply else '; dry run'))


@contextmanager
def projects_table_named(table_name: str, refusal: Callable[[str], BaseException]) -> Generator[None]:
    """For one write, the workspace layer's projects table setting (``shared/ws_repo.py`` ``PROJECTS_TABLE_ENV``, the
    Lambdas' setting, where the layer writes a project id's claim) names *table_name*, as it was after. A process that
    already names another table is refused with ``refusal(<the setting's name>)``: a claim is never written where its
    readers do not look. It sets the whole process's environment: single-threaded operator scripts only."""
    from shared.ws_repo import PROJECTS_TABLE_ENV

    before = os.environ.get(PROJECTS_TABLE_ENV)
    if before not in (None, table_name):
        raise refusal(PROJECTS_TABLE_ENV)
    os.environ[PROJECTS_TABLE_ENV] = table_name
    try:
        yield
    finally:
        if before is None:
            os.environ.pop(PROJECTS_TABLE_ENV, None)


def stack_output(cloudformation: Any, stack: str, key: str, hint: str) -> str:
    """The value of *stack*'s output *key* (read with ``describe_stacks`` on the *cloudformation* client).

    Raises ``SystemExit('<stack> has no <key> output; <hint>')`` when the stack has no such output or
    its value is empty; *hint* tells the operator which flag to pass instead.
    """
    outputs = cloudformation.describe_stacks(StackName=stack)['Stacks'][0].get('Outputs', [])
    for output in outputs:
        if output.get('OutputKey') == key and output.get('OutputValue'):
            return str(output['OutputValue'])
    raise SystemExit(f'{stack} has no {key} output; {hint}')


#: The core stack's voc-workspaces (lib/stacks/core-stack.ts `createEncryptedTable('WorkspacesTable', …)`): its
#: logical id is the construct's id and CloudFormation's eight-character hash. It has no stack output.
_WORKSPACES_TABLE_ID = re.compile(r'WorkspacesTable[0-9A-F]{8}')


def stack_workspaces_table(cloudformation: Any, stack: str) -> str | None:
    """The physical name of *stack*'s voc-workspaces table (read with ``list_stack_resources`` on the
    *cloudformation* client); None when the stack has none."""
    for page in cloudformation.get_paginator('list_stack_resources').paginate(StackName=stack):
        for resource in page.get('StackResourceSummaries', []):
            if (resource.get('ResourceType') == 'AWS::DynamoDB::Table'
                    and _WORKSPACES_TABLE_ID.fullmatch(str(resource.get('LogicalResourceId', '')))):
                return str(resource['PhysicalResourceId'])
    return None


def function_configs(lambda_client: Any, names: Iterable[str]) -> Iterator[tuple[str, dict[str, Any], dict[str, Any]]]:
    """Each of *names* with its ``get_function_configuration`` answer and its environment variables (``{}`` when it
    has none), in order, one call per function."""
    for name in names:
        config = lambda_client.get_function_configuration(FunctionName=name)
        yield name, config, (config.get('Environment') or {}).get('Variables') or {}
