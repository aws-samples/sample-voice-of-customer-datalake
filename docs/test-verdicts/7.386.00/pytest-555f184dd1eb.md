---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_an_own_object_outside_the_deployments_roots_is_refused
digest: 78458b4af62c7dd6c808e69650fdcab08fd608b3bde640c125f9dcba8c3a808c
verdict: ACCEPT
evaluator: voc-eval/243
author: voc-mp-d/author
sha: 98abe1c11
tree: 4e627c849a6d1de034618ed492ec5762aad55473
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2g1 of the migration into default: the erasure's reach to default's object copies, built before the copy that makes them (docs/multi-workspace.md, M2).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_an_own_object_outside_the_deployments_roots_is_refused
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A deployment item's own object outside the raw and Silver roots is taken as having no copy, not refused.

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -557,7 +557,7 @@
 def _copy_of(key: str, copy: WorkspaceScope) -> str:
     """``migration_copy_key`` of a key this module built under the deployment's own roots; ValueError otherwise."""
     copied = migration_copy_key(key, copy)
-    if copied is None:
+    if False:
         raise ValueError("a deployment item's own object is outside the deployment's raw and Silver roots")
     return copied
 
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:521: in test_an_own_object_outside_the_deployments_roots_is_refused
E   Failed: DID NOT RAISE ValueError
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_an_own_object_outside_the_deployments_roots_is_refused
========================= 1 failed, 1 warning in 0.25s =========================
```

## Green

After `retention.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.19s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.19s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An own object outside the deployments roots is refused.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py`, its copies and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a deployment item's own object outside the raw and Silver roots is taken as having no copy, not refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.386.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
