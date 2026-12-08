---
item: 7.388.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_the_scan_filter_and_its_python_twin_agree_on_defaults_copies
digest: e58d5b6adad248d1e4e58849e03d3abe365bff21faaf4455f96727e997878ea4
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

Slice 3h-M2h1 of the migration into default: the erasure's reach to default's copies of the deployment's feedback items, built before the copy that makes them (M2h2), as 7.386.00 did for the objects.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_the_scan_filter_and_its_python_twin_agree_on_defaults_copies
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

The Python twin never accepts a copied item, unlike the Scan.

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -413,7 +413,7 @@
         if not _starts(pk, scope.prefix):
             return False
     elif not reaches_workspaces(field) and _starts(pk, WORKSPACE_KEY_PREFIX) and not (
-            copy is not None and _starts(pk, copy.prefix)):
+            False):
         return False
     if field == 'email':
         spellings = {value.strip().lower(), value}
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:193: in test_the_scan_filter_and_its_python_twin_agree_on_defaults_copies
E   AssertionError: ('author', WorkspaceScope(ws='ws_01M9ARCS0A27XV3VYHWGN7T6D3'))
E   assert {('SOURCE#web...FEEDBACK#c2')} == {('SOURCE#web...FEEDBACK#d1')}
E     
E     Extra items in the left set:
E     ('WS#ws_01M9ARCS0A27XV3VYHWGN7T6D3#SOURCE#web_shop', 'FEEDBACK#c2')
E     ('WS#ws_01M9ARCS0A27XV3VYHWGN7T6D3#SOURCE#web', 'FEEDBACK#c1')
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_the_scan_filter_and_its_python_twin_agree_on_defaults_copies
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `retention.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The scan filter and its python twin agree on defaults copies.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py` and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the Python twin never accepts a copied item, unlike the Scan), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.388.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.388.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
