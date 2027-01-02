"""``copy_deployment`` with voc-retention in the stacks, for M2's two engineering row steps only (3g3-c slice 2b;
TENETS.md D5): ``engineering`` and ``engineering-agents`` refuse ``erasure_not_ready`` until voc-retention's
configuration names default's id (migrate_copy.py ``erasure_reach``, read lazily by those two steps alone), so only
their tests need the function and its configuration. Kept apart from migrate_scripts.py, which every copy test imports,
so no other copy test changes: none of their steps reads it."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterable, Iterator, Mapping
from types import ModuleType, SimpleNamespace
from typing import Any

from shared.test.migrate_scripts import copy_deployment

#: voc-retention as the stacks list it (lib/utils/naming.ts ``uniqueName``'s form).
RETENTION_FUNCTION: str = 'voc-retention-111122223333-us-east-1'
#: ``migration_default``'s value for -c migrationDefault naming the migration's own default (the deploy M2's
#: engineering steps ask for).
DEFAULTS_ID: str = 'default-id'
RETENTION_RESOURCE: dict[str, str] = {'ResourceType': 'AWS::Lambda::Function',
                                      'LogicalResourceId': 'RetentionWorker1A2B3C4D',
                                      'PhysicalResourceId': RETENTION_FUNCTION}


def _lambda_answering(variables: Mapping[str, str]) -> SimpleNamespace:
    """A Lambda client answering voc-retention's configuration with ``variables`` (any other function: KeyError)."""
    def configuration(FunctionName: str) -> dict[str, Any]:
        if FunctionName != RETENTION_FUNCTION:
            raise KeyError(FunctionName)
        return {'FunctionName': FunctionName, 'Environment': {'Variables': dict(variables)}}
    return SimpleNamespace(get_function_configuration=configuration)


def copy_deployment_with_retention(script: ModuleType, rows: Iterable[Mapping[str, Any]], *,
                                   tables: Mapping[str, Iterable[Mapping[str, Any]]] | None = None,
                                   migration_default: str | None = DEFAULTS_ID,
                                   retention: bool = True) -> Iterator[SimpleNamespace]:
    """``copy_deployment``, its store's ``erasure_reach`` wired by migrate_copy.py's own ``store_for`` to a Lambda
    client answering voc-retention's configuration: voc-retention in the stacks (unless ``retention`` is false), its
    ``MIGRATION_DEFAULT_WORKSPACE`` set to ``migration_default`` (``DEFAULTS_ID``: default's id; None: unset)."""
    for found in copy_deployment(script, rows, tables=tables):
        named = found.ws if migration_default == DEFAULTS_ID else migration_default
        variables = {} if named is None else {script.MIGRATION_DEFAULT_ENV: named}
        # store_for reads nothing until a step calls one of its parts (its tables are only named here): only its
        # lookup is taken.
        aws = SimpleNamespace(resource=lambda _name: SimpleNamespace(Table=lambda name: SimpleNamespace(name=name)),
                              client={'lambda': _lambda_answering(variables)}.__getitem__)
        stacks = script.m1.Deployment(
            resources=[RETENTION_RESOURCE] if retention else [], tables={'workspaces': 'voc-workspaces'},
            family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'})
        reach = script.store_for(aws, stacks).erasure_reach
        found.store = dataclasses.replace(found.store, erasure_reach=reach)
        yield found


def table_deployment_with_retention(script: ModuleType, table: str,
                                    rows: Iterable[Mapping[str, Any]]) -> Iterator[SimpleNamespace]:
    """migrate_scripts.py ``table_deployment`` with voc-retention in the stacks (``copy_deployment_with_retention``'s
    defaults: the flag naming default's id), for the two engineering steps' fixtures."""
    deployments = copy_deployment_with_retention(script, (), tables={table: list(rows)})
    yield next(deployments)
    next(deployments, None)  # runs the shared fixture to its end: out of moto
