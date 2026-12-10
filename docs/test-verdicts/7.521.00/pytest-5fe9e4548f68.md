---
item: 7.521.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py::test_a_page_that_stalls_between_two_writes_stops_at_the_next_once_its_hold_is_taken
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py::test_a_page_that_stalls_between_two_writes_stops_at_the_next_once_its_hold_is_taken
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

_paced_writes renews only when nothing renewed yet, never once the pace has passed, so a write after a stall is made without a renewal.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2771,7 +2771,7 @@
 
     def paced(write: Callable[..., Any]) -> Callable[..., Any]:
         def run(*args: Any, **kwargs: Any) -> Any:
-            if not renewed or now() - renewed[-1] >= PAGE_RENEW_PACE:
+            if not renewed:  # voc-eval break
                 renew()
             return write(*args, **kwargs)
         return run
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py:141: in test_a_page_that_stalls_between_two_writes_stops_at_the_next_once_its_hold_is_taken
E   AssertionError: assert 4 == 1
E    +  where 4 = len(['WS#ws_01M9FX675J43CQG3F7NSR2EGNK#PARTICIPANTS', 'WS#ws_01M9FX675J43CQG3F7NSR2EGNK#PARTICIPANTS', 'WS#ws_01M9FX675J43CQG3F7NSR2EGNK#ASK#ask_0000000000000000', 'WS#ws_01M9FX675J43CQG3F7NSR2EGNK#ASK#ask_0000000000000001'])
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py::test_a_page_that_stalls_between_two_writes_stops_at_the_next_once_its_hold_is_taken
========================= 1 failed, 1 warning in 0.91s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py .        [100%]
========================= 1 passed, 1 warning in 0.93s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py .        [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py .        [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A page that stalls between two writes stops at the next once its hold is taken.
- **Real path.** The real copy steps' row page (scripts/workspaces/migrate_copy.py) against moto's tables, the lock taken over for real; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (_paced_writes renews only when nothing renewed yet, never once the pace has passed, so a write after a stall is made without a renewal), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.521.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.521.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
