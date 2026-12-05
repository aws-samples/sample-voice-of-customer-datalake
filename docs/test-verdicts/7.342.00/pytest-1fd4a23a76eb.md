---
item: 7.342.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_a_stored_default_pii_is_kept_as_it_is_with_its_own_setter[redact]
digest: 3bdb23755b0df1d2868d3103b46336bf91188d77be3ad383600c6ae7febb59c2
verdict: ACCEPT
evaluator: voc-eval/233
author: voc-mp-d/author
sha: 4346cfeed
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_a_stored_default_pii_is_kept_as_it_is_with_its_own_setter[redact]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migrate_copy.py` line 496, one condition changed: `if stored is not None:` becomes `if not stored is not None:`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -493,7 +493,7 @@
     if workspace_profiles_problem(profiles) is not None:
         raise copier.ItemRefused('settings', RADAR_SOURCE_PROFILE)
     listed = {'sources': profiles} if 'sources' in item else {}  # a row with no list keeps none: never one added
-    if stored is not None:
+    if not stored is not None:
         return {**item, **listed}
     return {**item, **listed, 'default_pii': PII_ALLOW,
             # No time: the stamp is the same on every run, so a rerun compares equal (when: the item's migrated_at).
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py:86: in test_a_stored_default_pii_is_kept_as_it_is_with_its_own_setter
E   AssertionError: assert ('allow', {'b...acy_default'}) == ('redact', {'...': '7.122.0'})
E     
E     At index 0 diff: 'allow' != 'redact'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_a_stored_default_pii_is_kept_as_it_is_with_its_own_setter[redact]
========================= 1 failed, 1 warning in 0.70s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py .          [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py .          [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py .          [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A stored default pii is kept as it is with its own setter.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 496, one condition changed: `if stored is not None:` becomes `if not stored is not None:`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.342.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
