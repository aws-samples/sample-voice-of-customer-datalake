---
item: 7.345.00
test: voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_an_erasure_by_name_reaches_the_migrations_copy_and_no_other_workspace
digest: 85189c58ebe65e374da54e877ec8bd4c911829c986324b9b72916018b299ea06
verdict: ACCEPT
evaluator: voc-eval/244
author: voc-mp-d/author
sha: de1b9b9d9
tree: ac79cf733585e7e2699cc942537962c962e6faa9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_an_erasure_by_name_reaches_the_migrations_copy_and_no_other_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

An erasure by name stays the deployment's alone: the migration's copy in default is never reached.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/form_tests.py b/voc-datalake/lambda/jobs/retention/form_tests.py
--- a/voc-datalake/lambda/jobs/retention/form_tests.py
+++ b/voc-datalake/lambda/jobs/retention/form_tests.py
@@ -202,7 +202,7 @@
         # A run that stays the deployment's (by name, a whole source) also reaches the migration's copy of it while
         # both exist (addition 1): default's test partition, while default is migrating, and no other workspace.
         copy = migrating_default(self._workspaces)
-        if copy is None:
+        if copy is not None:
             return None
         return {'ws': [copy], 'listing': None, 'listing_done': True, 'at': {}, DEPLOYMENT_DONE: True}
 
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_form_tests.py F             [100%]
voc-datalake/lambda/jobs/retention/test/test_form_tests.py:205: in test_an_erasure_by_name_reaches_the_migrations_copy_and_no_other_workspace
E   assert 1 == 2
FAILED voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_an_erasure_by_name_reaches_the_migrations_copy_and_no_other_workspace
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `form_tests.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_form_tests.py .             [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_form_tests.py .             [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_form_tests.py .             [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An erasure by name reaches the migrations copy and no other workspace.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (an erasure by name stays the deployment's alone: the migration's copy in default is never reached), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
