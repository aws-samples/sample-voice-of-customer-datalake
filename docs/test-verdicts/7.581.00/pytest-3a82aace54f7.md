---
item: 7.581.00
test: voc-datalake/lambda/shared/test/test_migration_mark_branch.py::test_with_no_freeze_and_no_mark_the_branch_is_open_both_read_strongly_consistent
digest: 48399351a7f53d457d62a5bbf73e6bcd8594af89fadefe67005bf916820b9c04
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice C1 (7.581.00, voc-mp-d's working 7.598.00; docs/multi-workspace.md (e4), "The scheduled jobs"): after the cut-over's mark, every scheduled job leaves the deployment's branch, not only while frozen (the ingestion ticks, Radar, the memory scanner and retention, the brief dispatch, the heartbeat, the adoption rollup), through `shared/migration_mark.deployment_branch_closed` (the freeze, then the mark, uncached; any mark row is moved; a failed read raises); each role reads the mark; the cost rollup reads the freeze alone and keeps writing `DEPLOYMENT#COST`; the heartbeat's default pass runs only in the workspace the mark names.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark_branch.py::test_with_no_freeze_and_no_mark_the_branch_is_open_both_read_strongly_consistent
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

The mark is read without ConsistentRead and without its projection, so the read is no longer strongly consistent. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/migration_mark.py
+++ b/voc-datalake/lambda/shared/migration_mark.py
@@ -128,1 +128,1 @@
-    return 'moved' if consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES) is not None else None
+    return 'moved' if workspaces.get_item(Key=dict(MARK_KEY)).get('Item') is not None else None  # voc-eval2 break
```

## Red

```
_ test_with_no_freeze_and_no_mark_the_branch_is_open_both_read_strongly_consistent _
<scratch>/voc-datalake/lambda/shared/test/test_migration_mark_branch.py:45: in test_with_no_freeze_and_no_mark_the_branch_is_open_both_read_strongly_consistent
    assert _reads(table) == [FREEZE_READ, MARK_READ]
E   AssertionError: assert [{'Key': {'pk...sk': 'mark'}}] == [{'Key': {'pk...igrated_to'}}]
E     
E     At index 1 diff: {'Key': {'pk': 'MIGRATION#mark', 'sk': 'mark'}} != {'Key': {'pk': 'MIGRATION#mark', 'sk': 'mark'}, 'ConsistentRead': True, 'ProjectionExpression': '#a0, #a1, #a2', 'ExpressionAttributeNames': {'#a0': 'pk', '#a1': 'sk', '#a2': 'migrated_to'}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_mark_branch.py::test_with_no_freeze_and_no_mark_the_branch_is_open_both_read_strongly_consistent
============================== 1 failed in 1.27s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_mark_branch.py::test_with_no_freeze_and_no_mark_the_branch_is_open_both_read_strongly_consistent
============================== 1 passed in 1.30s ===============================
```

```
============================== 1 passed in 1.28s ===============================
```

```
============================== 1 passed in 1.26s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (migration_mark.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (a break of the rule) it fails at its own assertion: assert _reads(table) == [FREEZE_READ, MARK_READ] fails: the second GetItem's kwargs are only {'Key': MARK_KEY}.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
