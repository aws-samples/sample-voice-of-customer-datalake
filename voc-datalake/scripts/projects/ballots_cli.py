"""The command line the two prioritization ballots scripts share (scripts/projects/move_ballots.py,
remove_orphan_ballots.py): voc-aggregates named by ``--aggregates-table``, else the core stack's
``AggregatesTableName`` output (``--stack``, ``--region``); one board by ``--workspace`` (a workspace's id, else the
deployment's); a dry run unless ``--apply``, which needs ``--operator`` (who runs it, the delete records' actor: an
id, never an email; one_off_cli ``operator_actor``).

A script builds its parser with ``parser`` (adding its own options), reads the board and the actor with
``board_and_actor`` (both refused before any read) and opens the table with ``aggregates_session``. Importing this
module puts ``scripts/`` and ``lambda/`` on the path (through one_off_cli, beside it)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Final

# one_off_cli (beside this module), which puts `scripts/` and `lambda/` on the path for the imports below.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import one_off_cli

from operator_common import stack_output, workspace_arg
from shared.ws_repo import WorkspaceScope

#: The core stack's output naming voc-aggregates (core-stack.ts).
TABLE_OUTPUT: Final = 'AggregatesTableName'


def parser(description: str, *, apply_help: str) -> argparse.ArgumentParser:
    """The options both scripts take; ``apply_help`` says what ``--apply`` writes. A script adds its own after."""
    built = argparse.ArgumentParser(description=description)
    built.add_argument('--region', help='the AWS region (else the configured one)')
    built.add_argument('--stack', default='VocCoreStack', help=f'the core stack, whose {TABLE_OUTPUT} names the table')
    built.add_argument('--aggregates-table', help='the voc-aggregates table (else the stack output)')
    built.add_argument('--apply', action='store_true', help=f'{apply_help} (default: dry run)')
    built.add_argument('--operator', help='with --apply: who runs it, the records\' actor (an id, never an email)')
    flag, settings = one_off_cli.WORKSPACES_TABLE_OPTION
    built.add_argument(flag, **settings)
    return built


def board_and_actor(built: argparse.ArgumentParser,
                    args: argparse.Namespace) -> tuple[WorkspaceScope | None, dict[str, str] | None]:
    """The board ``--workspace`` names (None: the deployment's) and, with ``--apply``, the actor ``--operator`` names
    (None for a dry run); a malformed one stops the script here (``parser.error``, exit 2), before any read, and so
    does ``--apply`` on a workspace's board without ``--workspaces-table`` (its delete records' copy into the
    workspace's own audit, one_off_cli ``require_workspace_copies``). A named table is where the records are copied."""
    try:
        workspace = None if args.workspace is None else workspace_arg(args.workspace)
        actor = one_off_cli.operator_actor(args.operator) if args.apply else None
    except (argparse.ArgumentTypeError, ValueError) as error:
        built.error(str(error))
        raise   # (parser.error exits 2 first: this only says no refused read reaches the return)
    if not one_off_cli.name_workspaces_table(args.workspaces_table) and actor is not None and workspace is not None:
        built.error(one_off_cli.WORKSPACE_COPIES_NEEDED)
    return workspace, actor


def aggregates_session(args: argparse.Namespace) -> tuple[Any, Any]:
    """The boto3 session of ``--region`` and voc-aggregates in it, with the operator's own credentials."""
    import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

    session = boto3.session.Session(region_name=args.region)
    name = args.aggregates_table or stack_output(
        session.client('cloudformation'), args.stack, TABLE_OUTPUT, 'pass --aggregates-table')
    return session, session.resource('dynamodb').Table(name)
