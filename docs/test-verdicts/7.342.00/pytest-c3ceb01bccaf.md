---
item: 7.342.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_sources_is_copied_without_window_fields_and_with_default_pii_allow_when_absent
digest: a86622a1e3439c21d328b0f4cbd7f411697e0c3b1fa5066d549a30f8d50504b0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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
@@ -1893,7 +1893,7 @@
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
_ test_sources_is_copied_without_window_fields_and_with_default_pii_allow_when_absent _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_settings.py:74: in test_sources_is_copied_without_window_fields_and_with_default_pii_allow_when_absent
    assert sources['default_pii'] == 'allow'  # the deployment's legacy default, written: absent means redact here
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'redact' == 'allow'
E     
E     - allow
E     + redact
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_sources_is_copied_without_window_fields_and_with_default_pii_allow_when_absent
============================== 1 failed in 1.23s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_sources_is_copied_without_window_fields_and_with_default_pii_allow_when_absent
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 1.33s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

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
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
