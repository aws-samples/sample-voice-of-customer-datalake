---
item: 7.334.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_the_store_wires_the_release_the_names_the_lock_and_the_page_cap
digest: 5278f9359f5f4ce23ae7ef330c70b92d7cb72f83f5c23836c7ea28eebe01e4ae
verdict: ACCEPT
evaluator: voc-eval/233
author: voc-mp-d/author
sha: 4346cfeed
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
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
@@ -326,7 +326,7 @@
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
E    +  where False = <function store_for.<locals>.<lambda> at 0xe3f0b1d6e090>('migration-m2-abc123', {'step': 'members', 'status': 'ready'})
E    +    where <function store_for.<locals>.<lambda> at 0xe3f0b1d6e090> = Store(default_holder=<function store_for.<locals>.<lambda> at 0xe3f0b1d34ca0>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xe3f0b1d347d0>, put_checkpoint=<function store_for.<locals>.<lambda> at 0xe3f0b1d6e560>).record_run
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_the_store_wires_the_release_the_names_the_lock_and_the_page_cap
========================= 1 failed, 1 warning in 0.62s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.58s =========================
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
