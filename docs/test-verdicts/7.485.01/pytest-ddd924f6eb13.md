---
item: 7.485.01
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_record_once_unresolved_is_stamped_once_and_keeps_its_stamp_when_settled
digest: 543f499201a3bc7327ffaea5c9f44e5d26c793310624a3005ede61caa811a241
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Option C part 2's settle, as the carry's review of 7.478.00 asked (voc-lead's 23:03): a delete's record names its marker, so a later run can take it off an upload it hid; a record a stop left open is…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_record_once_unresolved_is_stamped_once_and_keeps_its_stamp_when_settled
```

## Break

In `voc-datalake/scripts/workspaces/expire_processed.py`, `if state == expiry.UNRESOLVED and 'unresolved_at' not in row:` became `if state == expiry.UNRESOLVED:  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/expire_processed.py b/voc-datalake/scripts/workspaces/expire_processed.py
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -355,7 +355,7 @@
     holder, release, max_pages = run
     state, take_off = _judged_open(store, ws, row, name, max_pages)
     if state in (expiry.STILL_CURRENT, expiry.UNRESOLVED):
-        if state == expiry.UNRESOLVED and 'unresolved_at' not in row:
+        if state == expiry.UNRESOLVED:  # voc-eval3 break
             store.settle({**row, 'unresolved_at': now().isoformat()}, row)
         return state
     if take_off and name is not None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py F               [100%]
voc-datalake/lambda/shared/test/test_expire_processed.py:382: in test_a_record_once_unresolved_is_stamped_once_and_keeps_its_stamp_when_settled
E   AssertionError: assert [('pending', ...00:00+00:00')] == [('not_curren...00:00+00:00')]
E     
E     At index 0 diff: ('pending', '2026-12-08T12:00:00+00:00') != ('not_current', '2026-12-08T09:00:00+00:00')
E     Left contains one more item: ('not_current', '2026-12-08T09:00:00+00:00')
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_record_once_unresolved_is_stamped_once_and_keeps_its_stamp_when_settled
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `expire_processed.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

So a later not_current (its hidden upload aged out, or put back by hand) still says it was unresolved. Real path: the expiry's own pieces (scripts/workspaces/migration_processed_expiry.py) and the command's settle (scripts/workspaces/expire_processed.py) over moto's bucket and tables, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha, one per rule (a fix whose tests drive its new store).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
