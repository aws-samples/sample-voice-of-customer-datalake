"""stack_outputs reports an output a script reads that no stack declares, and every legitimate read shape passes."""
from __future__ import annotations

import pytest
from audit_common import REPO, AuditError
from stack_outputs import declared_outputs, findings, main, reads_in

from conftest import TreeMaker

STACK = '''
new cdk.CfnOutput(this, 'ApiEndpoint', { value: url });
new cdk.CfnOutput(scope, 'FeedbackTableName', { value: t });
new cdk.CfnOutput(scope, `InboundEmailDkimRecord${index + 1}`, { value: r });
new cdk.CfnOutput(this, 'WebsiteURLOut', { value: w });
'''
SHELL = '''
output() {
  aws cloudformation describe-stacks --stack-name "$STACK" \\
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue | [0]" --output text
}
API=$(output ApiEndpoint)
GONE=$(output ChatStreamUrl)
ALSO=$(echo "$OUT" | jq -r '.[] | select(.OutputKey=="ApiEndpoint") | .OutputValue')
URL=$(echo "$OUT" | jq -r '.[] | select(.OutputKey | contains("WebsiteURL")) | .OutputValue')
DKIM=$(echo "$OUT" | jq -r '.[] | select(.OutputKey=="InboundEmailDkimRecord2") | .OutputValue')
'''
PYTHON = '''
def _stack_output(cloudformation, stack, key):
    for output in cloudformation.describe_stacks(StackName=stack)['Stacks'][0]['Outputs']:
        if output.get('OutputKey') == key:
            return output['OutputValue']

name = _stack_output(cf, 'VocCoreStack', 'FeedbackTableName')
gone = _stack_output(cf, 'VocCoreStack', 'OldTableName')
'''
DOC = "aws cloudformation describe-stacks --query 'Stacks[0].Outputs[?OutputKey==`ApiEndpoint`].OutputValue'\n"


def _tree(make_tree: TreeMaker, extra: dict[str, str] | None = None):
    return make_tree({'voc-datalake/lib/stacks/x-stack.ts': STACK, 'voc-datalake/scripts/x.sh': SHELL,
                      'voc-datalake/scripts/x.py': PYTHON, 'docs/x.md': DOC, **(extra or {})})


def test_reads_no_stack_declares_are_found(make_tree: TreeMaker) -> None:
    root = _tree(make_tree, {'voc-datalake/scripts/test_x.py': PYTHON.replace('OldTableName', 'TestOnlyName')})
    exact, prefixes = declared_outputs(root)
    reads, _ = reads_in(root)
    assert [f.key for f in findings(reads, exact, prefixes)] == ['ChatStreamUrl', 'OldTableName']


def test_every_read_shape_is_seen(make_tree: TreeMaker) -> None:
    reads, scanned = reads_in(_tree(make_tree))
    assert scanned == 3
    assert sorted({r.key for r in reads}) == [
        'ApiEndpoint', 'ChatStreamUrl', 'FeedbackTableName', 'InboundEmailDkimRecord2', 'OldTableName', 'WebsiteURL']


def test_an_option_named_like_the_helper_is_not_a_call(make_tree: TreeMaker) -> None:
    root = make_tree({'s.sh': SHELL.split('API=', maxsplit=1)[0] + 'aws x --output text\n'})
    assert reads_in(root)[0] == []


SHARED_HELPER = '''
def stack_output(cloudformation, stack, key, hint):
    for output in cloudformation.describe_stacks(StackName=stack)['Stacks'][0].get('Outputs', []):
        if output.get('OutputKey') == key and output.get('OutputValue'):
            return output['OutputValue']
    raise SystemExit(hint)
'''
CALLER = '''
import sys
sys.path.insert(0, '..')
from operator_common import stack_output
import operator_common as lookups

table = stack_output(cf, 'VocCoreStack', 'FeedbackTableName', 'pass --table')
wrong = stack_output(cf, 'VocCoreStack', 'FeedbakTableName', 'pass --table')
by_module = lookups.stack_output(cf, 'VocCoreStack', key='ApiEndpoint', hint='h')
gone = lookups.stack_output(cf, 'VocCoreStack', key='ChatStreamUrl', hint='h')
'''
UNRELATED = '''
from other_module import stack_output

value = stack_output(cf, 'VocCoreStack', 'NotAnOutputRead', 'h')
'''


def _shared_helper_tree(make_tree: TreeMaker):
    return make_tree({'voc-datalake/lib/stacks/x-stack.ts': STACK,
                      'voc-datalake/scripts/operator_common.py': SHARED_HELPER,
                      'voc-datalake/scripts/retention/caller.py': CALLER,
                      'voc-datalake/scripts/other/unrelated.py': UNRELATED})


def test_a_shared_helper_is_followed_into_the_files_that_import_it(make_tree: TreeMaker) -> None:
    """The caller holds no `OutputKey` of its own: its keys are reads only through the imported helper."""
    reads, scanned = reads_in(_shared_helper_tree(make_tree))
    assert scanned == 1   # the helper; the caller is read for its imports alone
    assert sorted((r.key, r.where) for r in reads) == [
        ('ApiEndpoint', 'voc-datalake/scripts/retention/caller.py:9'),
        ('ChatStreamUrl', 'voc-datalake/scripts/retention/caller.py:10'),
        ('FeedbackTableName', 'voc-datalake/scripts/retention/caller.py:7'),
        ('FeedbakTableName', 'voc-datalake/scripts/retention/caller.py:8'),
    ]


def test_a_wrong_key_passed_to_the_shared_helper_still_fails(make_tree: TreeMaker) -> None:
    root = _shared_helper_tree(make_tree)
    exact, prefixes = declared_outputs(root)
    reads, _ = reads_in(root)
    reported = findings(reads, exact, prefixes)
    assert [f.key for f in reported] == ['ChatStreamUrl', 'FeedbakTableName']
    assert 'voc-datalake/scripts/retention/caller.py:8' in reported[1].detail


def test_a_same_named_function_from_another_module_is_not_a_read(make_tree: TreeMaker) -> None:
    """Control: only an import of the module that DEFINES the helper counts, so an unrelated
    `stack_output` (here from `other_module`) is never taken for an output read."""
    reads, _ = reads_in(_shared_helper_tree(make_tree))
    assert 'NotAnOutputRead' not in {r.key for r in reads}


def test_a_tree_with_no_stacks_trips_the_vacuity_guard(make_tree: TreeMaker) -> None:
    root = _tree(make_tree)
    with pytest.raises(AuditError, match='vacuity'):
        main(['--root', str(root)])


def test_the_real_tree_is_clean() -> None:
    assert main(['--root', str(REPO)]) == 0


def test_the_operator_scripts_keys_are_read_through_the_shared_lookup() -> None:
    """Non-vacuity on the real tree: the three operator scripts read their table names only through
    `voc-datalake/scripts/operator_common.py`, and every one of those keys is still seen as a read."""
    reads, _ = reads_in(REPO)
    seen = {(r.where.split(':')[0], r.key) for r in reads}
    assert {
        ('voc-datalake/scripts/mcp_tokens/backfill_creator_index.py', 'ProjectsTableName'),
        ('voc-datalake/scripts/memory/backfill_categories.py', 'MemoryTableName'),
        ('voc-datalake/scripts/memory/backfill_categories.py', 'AggregatesTableName'),
        ('voc-datalake/scripts/retention/retention_common.py', 'FeedbackTableName'),
        ('voc-datalake/scripts/retention/retention_common.py', 'AggregatesTableName'),
    } <= seen
