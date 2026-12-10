---
item: 7.521.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py::test_the_pace_renews_only_once_it_has_passed
digest: 99d7a1b6858b3d83bc8435c82afe392cd3d53e6cf59a53b37ad8a27a37ee4861
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2/M3: a copy step's row page renews its hold before its first write and before its checkpoint, every page (a correctness fix found in review).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py::test_the_pace_renews_only_once_it_has_passed
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

The pace renews only strictly after PAGE_RENEW_PACE, not at it.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2771,7 +2771,7 @@
 
     def paced(write: Callable[..., Any]) -> Callable[..., Any]:
         def run(*args: Any, **kwargs: Any) -> Any:
-            if not renewed or now() - renewed[-1] >= PAGE_RENEW_PACE:
+            if not renewed or now() - renewed[-1] > PAGE_RENEW_PACE:  # voc-eval break
                 renew()
             return write(*args, **kwargs)
         return run
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py:164: in test_the_pace_renews_only_once_it_has_passed
E   AssertionError: assert ['put', 'put', 'put', 'put'] == ['put', 'put'... 'put', 'put']
E     
E     At index 2 diff: 'put' != 'renew'
E     Right contains one more item: 'put'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py::test_the_pace_renews_only_once_it_has_passed
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py .        [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py .        [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py .        [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The pace renews only once it has passed.
- **Real path.** The real copy steps' row page (scripts/workspaces/migrate_copy.py) against moto's tables, the lock taken over for real; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the pace renews only strictly after PAGE_RENEW_PACE, not at it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.521.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.521.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
