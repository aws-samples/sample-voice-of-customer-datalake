"""What the operator scripts under ``scripts/`` share: ``lambda/`` on ``sys.path``, one CloudFormation output lookup,
one read of functions' configurations, and the projects table setting a workspace claim is written under
(``projects_table_named``).

The backfill and retention scripts import ``shared.*`` from ``lambda/`` and read table names from the core
stack's outputs when the operator does not pass them. Each script puts ``scripts/`` on ``sys.path`` (it is
not a package) and imports this module first; importing it puts ``lambda/`` on the path for the
``shared.*`` imports that follow. ``scripts/audit/stack_outputs.py`` follows calls to ``stack_output``
across files, so every caller's output key is still checked against the ``CfnOutput`` ids the CDK app
declares.
"""
from __future__ import annotations

import os
import sys
from collections.abc import Callable, Generator, Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lambda'))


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


def function_configs(lambda_client: Any, names: Iterable[str]) -> Iterator[tuple[str, dict[str, Any], dict[str, Any]]]:
    """Each of *names* with its ``get_function_configuration`` answer and its environment variables (``{}`` when it
    has none), in order, one call per function."""
    for name in names:
        config = lambda_client.get_function_configuration(FunctionName=name)
        yield name, config, (config.get('Environment') or {}).get('Variables') or {}
