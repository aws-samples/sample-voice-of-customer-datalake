---
item: 7.345.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_the_step_walks_voc_aggregates_for_the_forms_and_the_pins
digest: 12c671e7479b5e4038f0256aa8cd870ac4679e363e88f562fa85c7e57b2cb376
verdict: ACCEPT
evaluator: voc-eval/243
author: voc-mp-d/author
sha: 98abe1c11
tree: 4e627c849a6d1de034618ed492ec5762aad55473
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2f of the migration into default (docs/multi-workspace.md, the row families' "Feedback forms" and "Prototype pins"): the forms copy, by an operator script, under the migration lock per page…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_the_step_walks_voc_aggregates_for_the_forms_and_the_pins
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

The forms step walks the feedback forms only, never the prototypes' pins.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -774,7 +774,7 @@
 COPY_STEPS: Final[Mapping[str, tuple[str, tuple[str, ...]]]] = {
     'runs': ('voc-aggregates', ('source_runs', 'scraper_runs', 'import_runs', 'circuits', 'web_review_methods')),
     'settings': ('voc-aggregates', ('settings',)),
-    'forms': ('voc-aggregates', ('feedback_forms', 'prototype_pins')),
+    'forms': ('voc-aggregates', ('feedback_forms',)),
     # M2 #5: a person's own objectives (``USERCTX#{sub}`` / ``config`` only: the onboarding and briefing rows stay the
     # person's, deployment-wide), each listed in ``WS#{d}#USERCTX_SUBS`` (migration_copy.py ``LISTINGS``).
     'objectives': ('voc-aggregates', ('user_contexts',)),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_forms.py F             [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_forms.py:71: in test_the_step_walks_voc_aggregates_for_the_forms_and_the_pins
E   AssertionError: assert ('voc-aggrega...back_forms',)) == ('voc-aggrega...totype_pins'))
E     
E     At index 1 diff: ('feedback_forms',) != ('feedback_forms', 'prototype_pins')
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_the_step_walks_voc_aggregates_for_the_forms_and_the_pins
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_forms.py .             [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_forms.py .             [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_forms.py .             [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The step walks voc aggregates for the forms and the pins.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the forms step walks the feedback forms only, never the prototypes' pins), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
