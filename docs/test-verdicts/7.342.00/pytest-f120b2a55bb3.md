---
item: 7.342.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_a_radar_field_that_names_nothing_is_copied_as_a_workspace_would_accept_it[none]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_a_radar_field_that_names_nothing_is_copied_as_a_workspace_would_accept_it[none]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

A copy step that ends with its walk done reports its outcome as a dry run's (`would_copy`), not `copied`. (A break of the rule itself, a blank Radar field refused, crashes this test with a KeyError on `report['outcome']`: voc-mp-d's nit.)

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -644,7 +644,7 @@
             return stopped_at(reason=stopped.reason, family=stopped.family)
         pages += 1
         if after is None:
-            return report(m1.READY, outcome=COPIED, workspace_id=ws, families=_shown(families), pages=pages,
+            return report(m1.READY, outcome=WOULD_COPY, workspace_id=ws, families=_shown(families), pages=pages,
                           **lock.shown())
         cursor = after
     return report(m1.READY, outcome=MORE_PAGES, workspace_id=ws, families=_shown(families), pages=pages,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py:110: in test_a_radar_field_that_names_nothing_is_copied_as_a_workspace_would_accept_it
E   AssertionError: assert ('ready', 'would_copy') == ('ready', 'copied')
E     
E     At index 1 diff: 'would_copy' != 'copied'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_a_radar_field_that_names_nothing_is_copied_as_a_workspace_would_accept_it[none]
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py .          [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py .          [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py .          [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A radar field that names nothing is copied as a workspace would accept it.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a copy step that ends with its walk done reports its outcome as a dry run's (`would_copy`), not `copied`. (A break of the rule itself, a blank Radar field refused, crashes this test with a KeyError on `report['outcome']`: voc-mp-d's nit.)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.342.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
