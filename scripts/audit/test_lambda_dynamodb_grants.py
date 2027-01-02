"""lambda_dynamodb_grants derives each Python Lambda role's DynamoDB actions per table from planted templates, and the
committed manifest equals the one derived from the real stacks (the pin strict_iam stands on)."""
from __future__ import annotations

import json

from audit_common import CDK_DIR
from lambda_dynamodb_grants import derive, main, manifest_path

from conftest import TreeMaker, assembly_of, lambda_function

COPY = 'cp /asset-input/api/orders_handler.py /asset-output/'
WATERMARKS_NAME = {'Fn::Join': ['', ['voc-watermarks-', {'Ref': 'AWS::AccountId'}, '-', {'Ref': 'AWS::Region'}]]}
WATERMARKS_ARN = {'Fn::Join': ['', ['arn:aws:dynamodb:us-east-1:', {'Ref': 'AWS::AccountId'}, ':table/voc-watermarks-',
                                    {'Ref': 'AWS::AccountId'}, '-', {'Ref': 'AWS::Region'}]]}


def _allow(actions: list[str], resource: object) -> dict:
    return {'Effect': 'Allow', 'Action': actions, 'Resource': resource}


def _policy(kind: str, roles: list[object] | None, *statements: dict) -> dict:
    props: dict[str, object] = {'PolicyDocument': {'Statement': list(statements)}}
    if roles is not None:
        props['Roles'] = roles
    return {'Type': kind, 'Properties': props}


TEMPLATES = {
    'Core': {'Resources': {
        'Shared': {'Type': 'AWS::DynamoDB::Table', 'Properties': {}},
        'Watermarks': {'Type': 'AWS::DynamoDB::Table', 'Properties': {'TableName': WATERMARKS_NAME}},
        'Reads': _policy('AWS::IAM::ManagedPolicy', None,
                         _allow(['dynamodb:Query'], {'Fn::GetAtt': ['Shared', 'Arn']})),
    }, 'Outputs': {
        'A': {'Value': {'Fn::GetAtt': ['Shared', 'Arn']}, 'Export': {'Name': 'Core:SharedArn'}},
        'B': {'Value': {'Ref': 'Shared'}, 'Export': {'Name': 'Core:SharedName'}},
        'C': {'Value': {'Ref': 'Reads'}, 'Export': {'Name': 'Core:Reads'}},
    }},
    'Api': {'Resources': {
        'Role1': {'Type': 'AWS::IAM::Role', 'Properties': {
            'ManagedPolicyArns': [{'Fn::ImportValue': 'Core:Reads'}],
            'Policies': [{'PolicyDocument': {'Statement': [_allow(['dynamodb:DeleteItem'], {'Ref': 'Orders'})]}}]}},
        'Orders': {'Type': 'AWS::DynamoDB::Table', 'Properties': {}},
        'Unnamed': {'Type': 'AWS::DynamoDB::Table', 'Properties': {}},
        'Policy': _policy(
            'AWS::IAM::Policy', [{'Ref': 'Role1'}],
            _allow(['dynamodb:GetItem'], {'Fn::Join': ['', [{'Fn::GetAtt': ['Orders', 'Arn']}, '/index/*']]}),
            _allow(['dynamodb:PutItem'], {'Fn::ImportValue': 'Core:SharedArn'}),
            _allow(['dynamodb:UpdateItem'], WATERMARKS_ARN),
            _allow(['dynamodb:ListTables', 's3:GetObject'], '*'),
            _allow(['dynamodb:Scan'], {'Fn::GetAtt': ['Unnamed', 'Arn']}),
            {'Effect': 'Deny', 'Action': ['dynamodb:PutItem'], 'Resource': {'Fn::GetAtt': ['Orders', 'Arn']}},
        ),
        'Other': _policy('AWS::IAM::ManagedPolicy', [{'Ref': 'Role1'}],
                         _allow(['dynamodb:BatchGetItem'], {'Fn::GetAtt': ['Orders', 'Arn']})),
    }},
}
#: A function's name, built as the tables' are: its pseudo parameters are no piece of any table's name.
ORDERS_FUNCTION_NAME = {'Fn::Join': ['', ['voc-orders-api-', {'Ref': 'AWS::AccountId'}, '-', {'Ref': 'AWS::Region'}]]}
ENV = {'ORDERS_TABLE': {'Ref': 'Orders'}, 'SHARED_TABLE': {'Fn::ImportValue': 'Core:SharedName'},
       'WATERMARKS_TABLE': WATERMARKS_NAME, 'LOG_LEVEL': 'INFO', 'ORDERS_FUNCTION': ORDERS_FUNCTION_NAME}


def test_a_roles_grants_are_read_from_every_policy_attached_to_it_and_placed_on_its_named_tables(make_tree: TreeMaker):
    root = make_tree({'lambda/api/orders_handler.py': 'def lambda_handler(event, context):\n    return None\n'})
    fn = lambda_function('Api/Fn', 'orders_handler.lambda_handler', COPY, role='Api/Role1', env=ENV)
    manifest = derive(assembly_of(fn, templates=TEMPLATES), root)

    assert manifest['roles'] == {'Api/Role1': {
        'entries': [{'file': 'lambda/api/orders_handler.py', 'handler': 'lambda_handler'}],
        # The env vars that name a table, by reference or by a piece of its name; LOG_LEVEL names none, nor
        # ORDERS_FUNCTION, whose name shares only the account and region every name holds.
        'tables': {'ORDERS_TABLE': ['Api/Orders'], 'SHARED_TABLE': ['Core/Shared'],
                   'WATERMARKS_TABLE': ['Core/Watermarks']},
        # Inline, attached, managed (its own stack and another's, by ARN), an index ARN, a table ARN by name; the
        # Deny and the table no env var names (Unnamed) are not in it.
        'grants': {'Api/Orders': ['dynamodb:BatchGetItem', 'dynamodb:DeleteItem', 'dynamodb:GetItem'],
                   'Core/Shared': ['dynamodb:PutItem', 'dynamodb:Query'],
                   'Core/Watermarks': ['dynamodb:UpdateItem']},
        # A `*` resource grants on every table; another service's action is never a DynamoDB grant.
        'any_table': ['dynamodb:ListTables'],
    }}


def test_a_function_with_no_entry_file_names_no_role(make_tree: TreeMaker):
    root = make_tree({'lambda/api/orders_handler.py': 'def lambda_handler(event, context):\n    return None\n'})
    missing = lambda_function('Api/Fn', 'gone_handler.lambda_handler', COPY, role='Api/Role1', env=ENV)
    roleless = lambda_function('Api/Fn2', 'orders_handler.lambda_handler', COPY, env=ENV)
    assert derive(assembly_of(missing, roleless, templates=TEMPLATES), root)['roles'] == {}


def test_the_committed_manifest_is_the_one_the_stacks_give():
    """The pin: a grant changed in the stacks without regenerating the manifest fails here (run the module with
    ``--write`` and review the diff); and the derivation is not vacuous on the real app."""
    assert main(['--cdk-dir', str(CDK_DIR)]) == 0
    roles = json.loads(manifest_path(CDK_DIR).read_text(encoding='utf-8'))['roles']
    entries = {entry['file'] for spec in roles.values() for entry in spec['entries']}
    assert len(roles) >= 40, len(roles)
    known = {'lambda/api/metrics_handler.py', 'lambda/memory/scanner/handler.py', 'lambda/processor/handler.py'}
    assert known <= entries
