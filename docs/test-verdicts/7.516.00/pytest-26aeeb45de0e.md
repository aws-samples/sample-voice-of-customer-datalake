---
item: 7.516.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py::test_the_apply_refuses_a_one_digest_record_by_the_steps_name_under_the_lock
digest: edbe67abd80d165fb4f152ca07b7c5afdcb3bb5765a7599e2c4309520ce82f14
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

The plugins step's named refusal for a one-digest record among its records (voc-lead's deferred finding on 7.510.00): M3's delta stops by the step's own refusal, never a bare ValueError.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py::test_the_apply_refuses_a_one_digest_record_by_the_steps_name_under_the_lock
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `raise copier.FamilyDiffers(PLUGINS)  # named by the step, as a stray name: the row's digest never echoed` became `rows = [row for row in rows if not row.get('digest')]  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1285,7 +1285,7 @@
     key = store.migration_key(ws, False)
     rows = _step_rows(store, ws, PLUGINS_RECORD_SK)
     if any(row.get('digest') for row in rows):
-        raise copier.FamilyDiffers(PLUGINS)  # named by the step, as a stray name: the row's digest never echoed
+        rows = [row for row in rows if not row.get('digest')]  # voc-eval3 break
     recorded, known = migration_digests(rows, single=None), migration_key_digests(rows)
     own_sk = record_key(ws, PLUGINS_RECORD_SK, store.delta)['sk']
     this_pass = next((row for row in rows if store.delta and row['sk'] == own_sk), {})
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py:56: in test_the_apply_refuses_a_one_digest_record_by_the_steps_name_under_the_lock
voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py:44: in _refused_by_name
E   AssertionError: assert ('ready', None, None) == ('refused', '...s', 'plugins')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py::test_the_apply_refuses_a_one_digest_record_by_the_steps_name_under_the_lock
========================= 1 failed, 1 warning in 1.38s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py . [100%]
========================= 1 passed, 1 warning in 1.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py . [100%]
========================= 1 passed, 1 warning in 1.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugins_one_digest.py . [100%]
========================= 1 passed, 1 warning in 1.25s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

Under the lock (``_held_or_stopped``'s ``differs``), before anything is written. Real path: M2's and M3's plugins step (scripts/workspaces/migrate_copy.py) over moto's tables and parameters through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as a fix: with its own change reverted (commit 03ee5260a in reverse) the two refusal tests fail on the bug itself, migration_digests' bare ValueError, inside the code; so each is also red at its own assertion on the break above (the refusal skipped quietly: the step goes on 'ready'). The guard (outside the delta) is green on the revert, as it must be, and red on a break of its own (M2 reading the step's records).
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.516.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.516.00: 7.559.00 (6c8e54508, the REJECT rewrites) edited this test's file (test_migrate_copy_plugins_one_digest.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
