---
item: 7.595.00
test: voc-datalake/lambda/email_intake/test/test_freeze_deferral.py::test_a_freeze_row_that_cannot_be_read_fails_the_record_never_read_as_no_freeze
digest: 4dda013d55501480633816e97c8c3424ac4af2883fbb6f206558e29c17fdadd8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 53ac56bdd
tree: 156bc207b8307b5dcab8925d7a012e1310d7d884
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's follow-up 1 (12-14, "Yes, all four"): the email intake holds its own mail while M3's freeze row stands, so no email is decided for the deployment after the delta and no operator ho…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_freeze_deferral.py::test_a_freeze_row_that_cannot_be_read_fails_the_record_never_read_as_no_freeze
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 63's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3659d1933.

## Break

shared/migration_freeze.deployment_frozen swallows a failed GetItem and reads it as no freeze row.

```diff
diff --git a/voc-datalake/lambda/shared/migration_freeze.py b/voc-datalake/lambda/shared/migration_freeze.py
--- a/voc-datalake/lambda/shared/migration_freeze.py
+++ b/voc-datalake/lambda/shared/migration_freeze.py
@@ -63,8 +63,11 @@
 def deployment_frozen(workspaces: Any) -> bool:
     """Whether M3's freeze row is set: one strongly consistent GetItem of its key, its keys only. A failed read raises
     (never read as not frozen: a job that cannot tell skips nothing silently, it fails and is retried)."""
-    response = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,
-                                   ProjectionExpression=', '.join(FREEZE_READ_ATTRIBUTES))
+    try:
+        response = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,
+                                       ProjectionExpression=', '.join(FREEZE_READ_ATTRIBUTES))
+    except Exception:  # voc-eval break
+        response = {}
     return bool(response.get('Item'))
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py F          [100%]
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py:143: in test_a_freeze_row_that_cannot_be_read_fails_the_record_never_read_as_no_freeze
E   AssertionError: assert {'batchItemFailures': []} == {'batchItemFa...fier': 'm0'}]}
E     
E     Differing items:
E     {'batchItemFailures': []} != {'batchItemFailures': [{'itemIdentifier': 'm0'}]}
E     Use -v to get more diff
FAILED voc-datalake/lambda/email_intake/test/test_freeze_deferral.py::test_a_freeze_row_that_cannot_be_read_fails_the_record_never_read_as_no_freeze
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `migration_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py .          [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py .          [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_freeze_deferral.py .          [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A freeze row that cannot be read fails the record never read as no freeze.
- **Real path.** Drives the real email intake worker (handler.lambda_handler, intake.deployment_context and shared/migration_freeze) on moto's DynamoDB, S3 and SQS; only the queue's visibility change and the metrics are recorded.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (shared/migration_freeze.deployment_frozen swallows a failed GetItem and reads it as no freeze row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 63 as 7.595.00 (at 3659d1933, tree 0201ea9e), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at a58e37060, tree 7f82ff69): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 53ac56bdd, tree 156bc207): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
