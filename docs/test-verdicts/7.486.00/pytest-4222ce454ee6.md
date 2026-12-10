---
item: 7.486.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_ttl_that_is_no_epoch_is_never_taken_for_passed[not-a-number]
digest: f5490b387e45475c06c8b1333e0d824b82579af10fd30a973deb53b4be8fde57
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

3h-M3, slice M3-3b, part 3b-3a: M3's delta expires import_runs' copies whose source expired on its ttl, a run's summary only with its detail.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_ttl_that_is_no_epoch_is_never_taken_for_passed[not-a-number]'
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return False` became `return True  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3706,7 +3706,7 @@
     try:
         return int(item['ttl']) <= datetime.fromisoformat(at).timestamp()
     except (KeyError, TypeError, ValueError):  # no ttl, or one that is no epoch: never taken for passed
-        return False
+        return True  # voc-eval3 break
 
 
 def gone_apply_page(store: Store, ws: str, table: str, items: Iterable[Mapping[str, Any]], counts: dict[str, int],
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:538: in test_a_ttl_that_is_no_epoch_is_never_taken_for_passed
E   AssertionError: assert True is False
E    +  where True = <function _ttl_passed at 0xf406429b87d0>({'ttl': 'soon'}, '2026-12-08T00:00:00+00:00')
E    +    where <function _ttl_passed at 0xf406429b87d0> = <module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>._ttl_passed
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_ttl_that_is_no_epoch_is_never_taken_for_passed[not-a-number]
========================= 1 failed, 1 warning in 0.59s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_ttl_that_is_no_epoch_is_never_taken_for_passed`: as its name says. This case: `not-a-number`. Real path: M3's delta-gone step (scripts/workspaces/migrate_copy.py) over moto's tables through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 37 (at a4ac625fb) as 7.486.00, for its own evaluator, whose session has ended (voc-lead's split of train 37 gives 7.517.00's moved entries to voc-eval): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.486.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.486.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
