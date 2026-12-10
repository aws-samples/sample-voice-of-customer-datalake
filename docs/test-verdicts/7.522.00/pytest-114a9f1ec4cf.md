---
item: 7.522.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_stops_by_name_on_a_file_archived_to_glacier_since_m2_writing_nothing
digest: 58599a87d78af092fd41266c27f5d924a544d72798dc39f6127bfc9ddc33d35a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3: a trigger never imports an archived processed/ file, and M3's delta copies the import bucket's processed/.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_stops_by_name_on_a_file_archived_to_glacier_since_m2_writing_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

the delta drops archived (GLACIER) entries from its page silently instead of stopping by object_archived

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3167,6 +3167,7 @@
         if not store.renew_lock(holder):
             raise PageLockHeld(MIGRATION_LOCK)
 
+    listed = [entry for entry in listed if not (store.delta and plan.archived(entry))]  # voc-eval break
     _refuse_archived(plan, family, listed)  # an archived object stops the page before it writes anything
     if plan.rewrite is not None:
         for entry in listed:  # the rules first: an object they refuse stops the page before it writes anything
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:382: in test_the_delta_stops_by_name_on_a_file_archived_to_glacier_since_m2_writing_nothing
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:372: in _stops_archived
E   AssertionError: assert ('ready', None) == ('refused', 'object_archived')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_stops_by_name_on_a_file_archived_to_glacier_since_m2_writing_nothing
========================= 1 failed, 1 warning in 0.92s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 1.09s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The delta stops by name on a file archived to glacier since m2 writing nothing.
- **Real path.** The real ingestor handler (plugins/s3_import/ingestor/handler.py) driven with the trigger's own event shape, and the real M3 delta (scripts/workspaces/migrate_copy.py) against moto's buckets and tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the delta drops archived (GLACIER) entries from its page silently instead of stopping by object_archived), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.522.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
