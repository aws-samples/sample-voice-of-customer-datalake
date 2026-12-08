---
item: 7.415.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py::test_the_bucket_is_the_stacks_engineering_workspace_bucket
digest: aefb616a22fe5ec100f913ab205ddbfebb3dfc0fce1bd88cb169001f9dab10e8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
@@ -673,7 +673,7 @@
 #: The buckets that hold only a blocker family's objects, when their feature is on (lib/stacks/email-intake.ts,
 #: core-buckets.ts): the inbound mail of email intake and the engineering agents' workspace. Any object refuses.
 BLOCKER_BUCKETS: Final[Mapping[str, str]] = {'inbound email': 'InboundEmailBucket',
-                                             'engineering workspace': 'EngineeringWorkspaceBucket'}
+                                             'engineering workspace': 'EngineeringWorkspace'}
 
 
 def blocker_bucket_count(s3: Any, bucket: str, max_pages: int) -> PrefixCount:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py:367: in test_the_bucket_is_the_stacks_engineering_workspace_bucket
E   AssertionError: assert None == 'eng'
E    +  where None = <function test_the_bucket_is_the_stacks_engineering_workspace_bucket.<locals>.found at 0xe7e3dc91d7a0>([{'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'RawDataBucket0A1B2C3D', 'PhysicalResourceId': 'raw'}, {'Res...ourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'EngineeringWorkspaceBucket0A1B2C3D', 'PhysicalResourceId': 'eng'}])
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py::test_the_bucket_is_the_stacks_engineering_workspace_bucket
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py . [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py . [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
