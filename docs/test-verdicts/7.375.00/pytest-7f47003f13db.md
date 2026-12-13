---
item: 7.375.00
test: voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_row_is_read_strongly_consistent_its_keys_only
digest: ffe63a005010d6eda8a8afead4839b7ffaaca3523c650dd82b29e32b658a899d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The memory scanner and memory retention leave the deployment's sessions and memories while the migration's freeze is set (3h-M3s-3, "The scheduled jobs" in quiescence); each workspace's still go.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_row_is_read_strongly_consistent_its_keys_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

The freeze row is read eventually consistent.

```diff
diff --git a/voc-datalake/lambda/shared/migration_freeze.py b/voc-datalake/lambda/shared/migration_freeze.py
--- a/voc-datalake/lambda/shared/migration_freeze.py
+++ b/voc-datalake/lambda/shared/migration_freeze.py
@@ -63,7 +63,7 @@
 def deployment_frozen(workspaces: Any) -> bool:
     """Whether M3's freeze row is set: one strongly consistent GetItem of its key, its keys only. A failed read raises
     (never read as not frozen: a job that cannot tell skips nothing silently, it fails and is retried)."""
-    response = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,
+    response = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=False,
                                    ProjectionExpression=', '.join(FREEZE_READ_ATTRIBUTES))
     return bool(response.get('Item'))
 
```

## Red

```
_________ test_a_freeze_row_is_read_strongly_consistent_its_keys_only __________
<scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py:247: in test_a_freeze_row_is_read_strongly_consistent_its_keys_only
    assert json.dumps(spy.get_item.call_args.kwargs, sort_keys=True) == json.dumps(
E   assert '{"Consistent...n": "pk, sk"}' == '{"Consistent...n": "pk, sk"}'
E     
E     - {"ConsistentRead": true, "Key": {"pk": "MIGRATION#freeze", "sk": "freeze"}, "ProjectionExpression": "pk, sk"}
E     ?                    ^^^
E     + {"ConsistentRead": false, "Key": {"pk": "MIGRATION#freeze", "sk": "freeze"}, "ProjectionExpression": "pk, sk"}
E     ?                    ^^^^
FAILED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_row_is_read_strongly_consistent_its_keys_only
============================== 1 failed in 0.13s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_row_is_read_strongly_consistent_its_keys_only
============================== 1 passed in 0.10s ===============================
```

```
============================== 1 passed in 0.10s ===============================
```

```
============================== 1 passed in 0.10s ===============================
```

## Reasons

- **Tests the item.** A freeze row is read strongly consistent its keys only.
- **Real path.** The real memory scanner and retention handlers (`lambda/memory/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the freeze row is read eventually consistent), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.375.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.375.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.375.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
