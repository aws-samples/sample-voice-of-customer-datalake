---
item: 7.415.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py::test_the_bucket_is_the_stacks_engineering_workspace_bucket
digest: 9638dd11759273d73fce1f5715454716904a5da1f97edf253a1da6aaae928cde
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A, E2, rebuilt on the current object copy: M2's engineering-objects step copies the engineering workspace bucket's ws/default/… objects to default's ws/{d}/… in the same bucket.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py::test_the_bucket_is_the_stacks_engineering_workspace_bucket
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

M1 looks for the engineering bucket under another logical id.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -718,7 +718,7 @@
 #: core-buckets.ts): the inbound mail of email intake, a blocker's (any object refuses), and the engineering agents'
 #: workspace, counted by key since 3g3-c Option A (``ENGINEERING_BUCKET``, ``engineering_bucket_counts``).
 BLOCKER_BUCKETS: Final[Mapping[str, str]] = {'inbound email': 'InboundEmailBucket',
-                                             'engineering workspace': 'EngineeringWorkspaceBucket'}
+                                             'engineering workspace': 'EngineeringWorkspace'}
 #: The engineering workspace bucket's name in M1's counts (and M2's, migrate_copy.py ``ENGINEERING_BUCKET``), and the
 #: inbound mail's.
 ENGINEERING_BUCKET: Final = 'engineering workspace'
```

## Red

```
__________ test_the_bucket_is_the_stacks_engineering_workspace_bucket __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py:390: in test_the_bucket_is_the_stacks_engineering_workspace_bucket
    assert found([*resources, bucket('EngineeringWorkspaceBucket', 'eng')]) == 'eng'
E   AssertionError: assert None == 'eng'
E    +  where None = <function test_the_bucket_is_the_stacks_engineering_workspace_bucket.<locals>.found at 0xf6a3c6369d20>([{'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'RawDataBucket0A1B2C3D', 'PhysicalResourceId': 'raw'}, {'Res...ourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'EngineeringWorkspaceBucket0A1B2C3D', 'PhysicalResourceId': 'eng'}])
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py::test_the_bucket_is_the_stacks_engineering_workspace_bucket
============================== 1 failed in 0.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py::test_the_bucket_is_the_stacks_engineering_workspace_bucket
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

## Reasons

- **Tests the item.** The bucket is the stacks engineering workspace bucket.
- **Real path.** The real operator step (`migrate_copy.py`'s engineering objects plan) and its engine (`migration_engineering_objects.py`, `migration_objects.py`), loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (m1 looks for the engineering bucket under another logical id), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.415.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.415.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.415.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.415.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.415.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
