---
item: 7.388.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_the_filter_takes_defaults_items_only_with_a_copy
digest: 44a5bc0aa29b01241a0083fed61c5caf06d8e8de7f784cea1f92863d6d7f1f87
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

Slice 3h-M2h1 of the migration into default: the erasure's reach to default's copies of the deployment's feedback items, built before the copy that makes them (M2h2), as 7.386.00 did for the objects.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_the_filter_takes_defaults_items_only_with_a_copy
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

While default migrates, an erasure by email reaches the deployment's items only, no longer every workspace's (default's copies among them).

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -379,7 +379,7 @@
         items = _workspace_items(scope, field, store)
     else:
         reached = reaches_workspaces(field)
-        items = _store_items(store, workspaces=reached)
+        items = _store_items(store, workspaces=reached and copy is None)
         if copy is not None and not reached and store == STORE_FEEDBACK:
             items = items | (Attr('sk').begins_with(FEEDBACK_SK_PREFIX) & Attr('pk').begins_with(copy.prefix))
     condition = items & match
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:289: in test_the_filter_takes_defaults_items_only_with_a_copy
E   AssertionError: assert <boto3.dynamodb.conditions.And object at 0xf5f2a1b74050> == <boto3.dynamodb.conditions.And object at 0xf5f2a1b75150>
E    +  where <boto3.dynamodb.conditions.And object at 0xf5f2a1b74050> = <function erase_filter at 0xf5f2a2c33530>('email', 'jane@example.com', None, copy=WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'))
E    +    where <function erase_filter at 0xf5f2a2c33530> = retention.erase_filter
E    +  and   <boto3.dynamodb.conditions.And object at 0xf5f2a1b75150> = <function erase_filter at 0xf5f2a2c33530>('email', 'jane@example.com', None)
E    +    where <function erase_filter at 0xf5f2a2c33530> = retention.erase_filter
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_the_filter_takes_defaults_items_only_with_a_copy
========================= 1 failed, 1 warning in 0.24s =========================
```

## Green

After `retention.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The filter takes defaults items only with a copy.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py` and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (while default migrates, an erasure by email reaches the deployment's items only, no longer every workspace's (default's copies among them)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.388.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
