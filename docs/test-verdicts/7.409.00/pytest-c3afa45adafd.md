---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
digest: 5a33eb52188163ec287c26583a8769ab59b029da2b299463a5ca94f5aa0492b8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

3h-M2's copy of the projects' objects (the voc-projects wave, P2): each object a project's rows name is copied under default's ws/{d}/ prefix before the row, and the row rewritten to name the copy, e…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.target, copied))` became `return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.source, copied))`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -297,4 +297,4 @@
         return outcome, missing_digest(data_key, move, outcome)
     copied = engine.copy_object(s3, bucket, ws, move.family, listed, renew, target=move.target, changed_ok=True,
                                 recopy=recopy)
-    return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.target, copied))
+    return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.source, copied))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:247: in test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
E   AssertionError: assert (Decimal('4')...1d00e4a0250']) == (4, ['0f5c82f...8bb16b7c96d'])
E     
E     At index 1 diff: ['31b92435d697752c15987286beccf1f6f539da997adc6f0149d636f473067552', '3c2fb890c86076b4609ac7d36844d3eb22887ddddcbcd55aa9f994f9afdc7fcc', '7f697fc5fe0af5a3809c1d5cd4094c55ce089ec850298dc07a44e80409e10958', 'b016c3fde8cb0370ba60e9b894e418d91c2803db56421e672539d1d00e4a0250'] != ['0f5c82f072a62d25c377b86c9eaa3f80319bebd305da7b08997efefd97e3cd3c', '4f9234ea869607ba22f83b3b23aa6f5
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
========================= 1 failed, 1 warning in 1.07s =========================
```

## Green

After `migration_row_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.95s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.00s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.409.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
