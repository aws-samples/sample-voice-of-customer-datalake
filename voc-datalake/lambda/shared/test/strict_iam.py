"""Teach the backend suite the IAM grants of every Python Lambda role.

moto authorizes every call, so ``voc-memory-scanner`` passed all its tests while
production answered ``AccessDeniedException ... dynamodb:BatchGetItem`` on every
run: the role (``lib/stacks/memory-workers.ts``) lacked the action its code used.

``install`` wraps ``botocore``'s ``BaseClient._make_api_call``. For a DynamoDB call
it finds the INNERMOST Lambda entry module on the Python stack, maps the table
name back to its table through the environment variable the Lambda reads it from,
and expands the call into the IAM actions DynamoDB checks (``TransactWriteItems``
is authorized per item: Put -> PutItem, Update -> UpdateItem, ...; ``BatchGetItem``
per table). An action the role does not hold answers the ``AccessDeniedException``
IAM would. Two manifests name the roles:

* ``lib/stacks/memory-agents-dynamodb-grants.json``, hand-written for the memory,
  agents and brief roles and pinned against the synthesized roles by
  ``lib/stacks/memory-agents-stack.test.ts`` (``manifest``, ``check_call``); a file
  it names is judged by it alone;
* ``lib/stacks/lambda-dynamodb-grants.json`` (8.00.00), every other Python Lambda
  role, derived from the synthesized templates by
  ``scripts/audit/lambda_dynamodb_grants.py`` and pinned against them by
  ``scripts/audit/test_lambda_dynamodb_grants.py`` (``generated``,
  ``check_generated``): its role ids are the templates', its tables the env vars
  each role's functions read. An entry file shared by several roles is judged as
  the role whose handler function is on the stack, else as any of them.

So the code, the tests and the stacks cannot drift apart. Calls with no entry
module on the stack (unit tests of shared helpers) or on a table the Lambda names
by no env var are not judged.

Set ``VOC_IAM_OBSERVE=<file>`` to append every judged call as a JSON line
(``role table action``) — how the grants were audited down to what is used.
"""
from __future__ import annotations

import json
import os
import sys
from collections.abc import Iterator, Mapping
from fnmatch import fnmatchcase
from functools import cache
from pathlib import Path
from types import FrameType
from typing import Any

from botocore.client import BaseClient
from botocore.exceptions import ClientError

CDK_ROOT = Path(__file__).resolve().parents[3]
MANIFEST_PATH = CDK_ROOT / 'lib' / 'stacks' / 'memory-agents-dynamodb-grants.json'
GENERATED_PATH = CDK_ROOT / 'lib' / 'stacks' / 'lambda-dynamodb-grants.json'
OBSERVE_ENV = 'VOC_IAM_OBSERVE'
LAMBDA_ROOT = Path(__file__).resolve().parents[2]
_TRANSACT_ACTIONS = {'Put': 'PutItem', 'Update': 'UpdateItem', 'Delete': 'DeleteItem',
                     'ConditionCheck': 'ConditionCheckItem', 'Get': 'GetItem'}


@cache
def manifest() -> dict[str, Any]:
    loaded = json.loads(MANIFEST_PATH.read_text())
    if not isinstance(loaded, dict):
        raise TypeError(f'{MANIFEST_PATH} is not a JSON object')
    return loaded


@cache
def generated() -> dict[str, Any]:
    """The derived manifest of every Python Lambda role (no role until it is first written)."""
    if not GENERATED_PATH.exists():
        return {'roles': {}}
    loaded = json.loads(GENERATED_PATH.read_text())
    if not isinstance(loaded, dict) or not isinstance(loaded.get('roles'), dict):
        raise TypeError(f'{GENERATED_PATH} is not a manifest of roles')
    return loaded


@cache
def _roles_by_entry() -> dict[str, str]:
    roles = manifest()['roles']
    return {str((LAMBDA_ROOT / spec['entry']).resolve()): role for role, spec in roles.items()}


@cache
def _generated_by_entry() -> dict[str, tuple[str, ...]]:
    """Each entry file of the derived manifest (resolved) -> its roles; a file the hand-written manifest names is not
    in it (its role is judged by that manifest, as before)."""
    hand = set(_roles_by_entry())
    found: dict[str, set[str]] = {}
    for role, spec in generated()['roles'].items():
        for entry in spec['entries']:
            path = str((CDK_ROOT / entry['file']).resolve())
            if path not in hand:
                found.setdefault(path, set()).add(role)
    return {path: tuple(sorted(roles)) for path, roles in found.items()}


@cache
def _resolved(filename: str) -> str:
    return str(Path(filename).resolve())


def entry_role(frame: FrameType | None) -> str | None:
    """The role of the innermost Lambda entry module on the stack, if any."""
    entries = _roles_by_entry()
    while frame is not None:
        role = entries.get(_resolved(frame.f_code.co_filename))
        if role is not None:
            return role
        frame = frame.f_back
    return None


def generated_roles(frame: FrameType | None) -> tuple[str, ...]:
    """The derived manifest's roles of the innermost entry file on the stack: the one whose handler function is on
    the stack when the file starts several roles' functions, else every role of the file; none off every entry."""
    entries = _generated_by_entry()
    while frame is not None and _resolved(frame.f_code.co_filename) not in entries:
        frame = frame.f_back
    if frame is None:
        return ()
    file = _resolved(frame.f_code.co_filename)
    roles = entries[file]
    if len(roles) == 1:
        return roles
    on_stack: set[str] = set()
    while frame is not None:
        if _resolved(frame.f_code.co_filename) == file:
            on_stack.add(frame.f_code.co_name)
        frame = frame.f_back
    picked = tuple(role for role in roles for entry in generated()['roles'][role]['entries']
                   if _resolved(str(CDK_ROOT / entry['file'])) == file and entry['handler'] in on_stack)
    return tuple(dict.fromkeys(picked)) or roles


def logical_table(table_name: object) -> str | None:
    if not isinstance(table_name, str):
        return None
    for logical, env_name in manifest()['tables'].items():
        if os.environ.get(env_name) == table_name:
            return str(logical)
    return None


def required_actions(operation: str, params: Mapping[str, Any]) -> Iterator[tuple[object, str]]:
    """``(table name, IAM action)`` pairs DynamoDB authorizes for one API call."""
    if operation in ('BatchGetItem', 'BatchWriteItem'):
        for table_name in params.get('RequestItems') or {}:
            yield table_name, f'dynamodb:{operation}'
    elif operation in ('TransactWriteItems', 'TransactGetItems'):
        for entry in params.get('TransactItems') or []:
            for kind, body in entry.items():
                yield body.get('TableName'), f'dynamodb:{_TRANSACT_ACTIONS.get(kind, kind)}'
    else:
        yield params.get('TableName'), f'dynamodb:{operation}'


def _access_denied(role: str, action: str, table_name: object, operation: str) -> ClientError:
    message = (f'User: arn:aws:sts::123456789012:assumed-role/{role}/test is not authorized to perform: '
               f'{action} on resource: table/{table_name} because no identity-based policy allows the '
               f'{action} action')
    return ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': message}}, operation)


def _observe(role: str, table: object, action: str) -> None:
    observe = os.environ.get(OBSERVE_ENV)
    if observe:
        with open(observe, 'a', encoding='utf-8') as sink:
            sink.write(json.dumps({'role': role, 'table': table, 'action': action}) + '\n')


def check_call(role: str, operation: str, params: Mapping[str, Any]) -> None:
    grants = manifest()['roles'][role]['grants']
    for table_name, action in required_actions(operation, params):
        logical = logical_table(table_name)
        if logical is None:
            continue
        _observe(role, logical, action)
        if action not in grants.get(logical, []):
            raise _access_denied(role, action, table_name, operation)


def _generated_allows(spec: Mapping[str, Any], var: str, action: str) -> bool:
    """Whether a derived role holds ``action`` on the table(s) env var ``var`` names (an IAM action pattern, ``*``
    included, matched as IAM does: case-sensitive here, as the manifest spells them)."""
    patterns = [*spec.get('any_table', []),
                *(granted for rid in spec['tables'][var] for granted in spec['grants'].get(rid, []))]
    return any(fnmatchcase(action, pattern) for pattern in patterns)


def check_generated(roles: tuple[str, ...], operation: str, params: Mapping[str, Any]) -> None:
    """Judge one call against the derived manifest's ``roles`` (any of them allowing it is enough): a table no env var
    of theirs names (in this test's environment) is not judged."""
    specs = [generated()['roles'][role] for role in roles]
    for table_name, action in required_actions(operation, params):
        if not isinstance(table_name, str):
            continue
        named = [(spec, var) for spec in specs for var in spec['tables'] if os.environ.get(var) == table_name]
        if not named:
            continue
        _observe(','.join(roles), table_name, action)
        if not any(_generated_allows(spec, var, action) for spec, var in named):
            raise _access_denied(roles[0], action, table_name, operation)


def install(monkeypatch) -> None:
    """Enforce both manifests' DynamoDB grants on every botocore call for one test."""
    # vars(): the private method is untyped in botocore's stubs.
    original = vars(BaseClient)['_make_api_call']

    def judged_call(self: BaseClient, operation_name: str, api_params: dict[str, Any]):
        if self.meta.service_model.service_name == 'dynamodb':
            frame = sys._getframe(1)
            role = entry_role(frame)
            if role is not None:
                check_call(role, operation_name, api_params)
            elif roles := generated_roles(frame):
                check_generated(roles, operation_name, api_params)
        return original(self, operation_name, api_params)

    monkeypatch.setattr(BaseClient, '_make_api_call', judged_call)
