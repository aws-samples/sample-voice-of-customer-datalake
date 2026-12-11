---
item: 7.342.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_sources_is_copied_without_window_fields_and_with_default_pii_allow_when_absent
digest: 74b8ad69f0bc4cd6850873538f11e709d209da83eee48db73e32dfe041a04b0b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2e of the migration into default (docs/multi-workspace.md, the row families' "Settings"): the settings copy, by an operator script, under the migration lock.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_sources_is_copied_without_window_fields_and_with_default_pii_allow_when_absent
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

Where the deployment saved no default, the copy writes `redact`, not the deployment's `allow`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1680,7 +1680,7 @@
     listed = {'sources': profiles} if 'sources' in item else {}  # a row with no list keeps none: never one added
     if stored is not None:
         return {**item, **listed}
-    return {**item, **listed, 'default_pii': PII_ALLOW,
+    return {**item, **listed, 'default_pii': 'redact',
             # No time: the stamp is the same on every run, so a rerun compares equal (when: the item's migrated_at).
             'default_pii_set': {'by': {'kind': MIGRATION_ACTOR}, 'why': LEGACY_DEFAULT}}
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py:74: in test_sources_is_copied_without_window_fields_and_with_default_pii_allow_when_absent
E   AssertionError: assert 'redact' == 'allow'
E     
E     - allow
E     + redact
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_sources_is_copied_without_window_fields_and_with_default_pii_allow_when_absent
========================= 1 failed, 1 warning in 1.01s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py .          [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py .          [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py .          [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Sources is copied without window fields and with default pii allow when absent.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (where the deployment saved no default, the copy writes `redact`, not the deployment's `allow`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.342.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/235 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4040f1ff3): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.342.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.342.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.342.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.342.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.342.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
