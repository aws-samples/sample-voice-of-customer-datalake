---
item: 7.486.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_an_import_runs_summary_expires_with_its_detail
digest: ea7e7aebacc598af89b108193f9f1a18d2e9f6c4d2d71ed1789e5349bcfc0ab3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: e95dcaafd
tree: 4034907de5b3e6d5f5af6726b802980e64e93a5b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_an_import_runs_summary_expires_with_its_detail
```

## Break

A detail copy already expired with its summary on the same page is not skipped, so it is counted again.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3822,7 +3822,7 @@
     waiting = 0
     for copy in items:
         family = gone_family(table, copy)
-        if (str(copy.get('pk')), str(copy.get('sk'))) in taken:
+        if False:  # voc-eval break
             continue
         if family not in GONE_APPLIED or store.source_exists(table, copy[copier.MIGRATED_FROM]):
             continue
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:377: in test_an_import_runs_summary_expires_with_its_detail
E   AssertionError: assert ('ready', {'import_runs': 3}) == ('ready', {'import_runs': 2})
E     
E     At index 1 diff: {'import_runs': 3} != {'import_runs': 2}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_an_import_runs_summary_expires_with_its_detail
========================= 1 failed, 1 warning in 1.04s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.03s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.02s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.08s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The summary is how default's hard delete and export find the detail: both go, the detail first. Real path: M3's delta-gone step (scripts/workspaces/migrate_copy.py) over moto's tables through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 37 (at a4ac625fb) as 7.486.00, for its own evaluator, whose session has ended (voc-lead's split of train 37 gives 7.517.00's moved entries to voc-eval): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.486.00: a later carry edited this test's file or its chain, which moved its digest, and the earlier verdict's Break no longer applies to the code as it is now (break text found 0 times). The Break is that rule broken the same way at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.486.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.486.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
