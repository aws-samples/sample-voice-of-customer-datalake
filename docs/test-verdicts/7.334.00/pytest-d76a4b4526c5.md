---
item: 7.334.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_the_store_wires_the_release_the_names_the_lock_and_the_page_cap
digest: 5d7c8f69497e290c34018283915bf65c5871f20a7687069861daf917fd7cc9f8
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

Slice 3h-M2c of the migration into default (docs/multi-workspace.md, "The members"): the copy's member pass makes default's members from the deployment's groups, by an operator script, under the migr…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_the_store_wires_the_release_the_names_the_lock_and_the_page_cap
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migrate_copy.py` line 263, one condition changed: `return True` becomes `return False`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -446,7 +446,7 @@
         print(f'the run could not be recorded in the deployment ({m1.s0.error_code(error)}): keep this report',
               file=sys.stderr)
         return False
-    return True
+    return False
 
 
 def _release(store: Store, holder: str) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_members.py:686: in test_the_store_wires_the_release_the_names_the_lock_and_the_page_cap
E   AssertionError: assert False
E    +  where False = <function store_for.<locals>.<lambda> at 0xf6334e1096f0>('migration-m2-abc123', {'step': 'members', 'status': 'ready'})
E    +    where <function store_for.<locals>.<lambda> at 0xf6334e1096f0> = Store(default_holder=<function store_for.<locals>.<lambda> at 0xf6334e1090c0>, meta=<function store_for.<locals>.<lamb...n store_for.<locals>.<lambda> at 0xf6334e10a400>, copy_object=<function store_for.<locals>.<lambda> at 0xf6334e10a560>).record_run
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_the_store_wires_the_release_the_names_the_lock_and_the_page_cap
========================= 1 failed, 1 warning in 0.67s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The store wires the release the names the lock and the page cap.
- **Real path.** The real member pass (`scripts/workspaces/migrate_copy.py`, `shared/workspace_members.py`, `shared/migration_lock.py`) over moto tables and the suite's fake store, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected calls, counts and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break, the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
