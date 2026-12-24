"""What the operator scripts under ``scripts/`` share: ``lambda/`` on ``sys.path``, one CloudFormation output lookup
and one read of functions' configurations.

The backfill and retention scripts import ``shared.*`` from ``lambda/`` and read table names from the core
stack's outputs when the operator does not pass them. Each script puts ``scripts/`` on ``sys.path`` (it is
not a package) and imports this module first; importing it puts ``lambda/`` on the path for the
``shared.*`` imports that follow. ``scripts/audit/stack_outputs.py`` follows calls to ``stack_output``
across files, so every caller's output key is still checked against the ``CfnOutput`` ids the CDK app
declares.
"""
from __future__ import annotations

import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lambda'))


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
