---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_default_no_longer_migrating_keeps_the_copies
digest: d1f027b1546a45cf46b651c287e458e8f3412f3f2675d9da4baec99a4ba4b808
verdict: ACCEPT
evaluator: voc-eval/244
author: voc-mp-d/author
sha: de1b9b9d9
tree: ac79cf733585e7e2699cc942537962c962e6faa9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_default_no_longer_migrating_keeps_the_copies
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A default no longer migrating is still read as the migration's, so its copies are deleted.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -210,7 +210,7 @@
     if not isinstance(ws, str) or not is_workspace_id(ws):
         return None
     meta = consistent_item(table, {'pk': ws_key(ws), 'sk': 'META'}, tuple(STATUS_READ_ATTRIBUTES))
-    return ws if (meta or {}).get('status') == MIGRATING else None
+    return ws
 
 
 def _write_creation(table: Any, ws: str, items: list[dict[str, Any]]) -> None:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:146: in test_a_default_no_longer_migrating_keeps_the_copies
E   AssertionError: assert set() == {'ws/ws_01M95...a0b0c0d.json'}
E     
E     Extra items in the right set:
E     'ws/ws_01M95KKAWJSRS228BXGH0S75WC/raw/web/2026/01/01/f1.json'
E     'ws/ws_01M95KKAWJSRS228BXGH0S75WC/silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'
E     'ws/ws_01M95KKAWJSRS228BXGH0S75WC/raw/web/2026/01/01/f1/0123456789abcdef.json'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_default_no_longer_migrating_keeps_the_copies
========================= 1 failed, 1 warning in 0.59s =========================
```

## Green

After `platform_workspaces.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A default no longer migrating keeps the copies.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py`, its copies and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a default no longer migrating is still read as the migration's, so its copies are deleted), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.386.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.386.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
