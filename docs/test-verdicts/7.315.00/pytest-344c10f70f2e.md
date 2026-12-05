---
item: 7.315.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_8_refuses_on_the_steps_own_decision_not_on_its_constant[active-only]
digest: e4ad95b74178afec397817cccff4587bf1996e7ef75cba31ac42ec064312955a
verdict: ACCEPT
evaluator: voc-eval/229
author: voc-mp-d/author
sha: 7b9add4b5
tree: e67ee2501c24e17224e6f4dd6911d43a613133f7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Precondition 8 of the migration into default: the erasure reaches a migrating workspace as an active one (its exports step and the export lock it takes), never one being deleted, and the dry run judges the precondition from the checkout's own erasure, reading nothing from AWS; an erasure with no decision is a setup error, never a pass.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_8_refuses_on_the_steps_own_decision_not_on_its_constant[active-only]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7b9add4b5, the carry's HEAD.

## Break

In `migrate_default.py` line 321, one condition changed: `'the erasure reaches a migrating workspace as an active one' if reached` becomes `'the erasure reaches a migrating workspace as an active one' if not reached`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -318,7 +318,7 @@
     reached = all(decide(_StatusOnly(status), scope) is expected
                   for status, expected in ((ACTIVE, True), (MIGRATING, True), (DELETING, False)))
     return Check(8, 'erasure_migrating', reached,
-                 'the erasure reaches a migrating workspace as an active one' if reached
+                 'the erasure reaches a migrating workspace as an active one' if not reached
                  else "the erasure's exports step does not reach a 'migrating' workspace")
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:723: in test_precondition_8_refuses_on_the_steps_own_decision_not_on_its_constant
E   assert (False, 'the ...n active one') == (False, "the ...g' workspace")
E     
E     At index 1 diff: 'the erasure reaches a migrating workspace as an active one' != "the erasure's exports step does not reach a 'migrating' workspace"
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_8_refuses_on_the_steps_own_decision_not_on_its_constant[active-only]
========================= 1 failed, 1 warning in 0.66s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Precondition 8 refuses on the steps own decision not on its constant.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`, `migration_families.py`), the migration lock (`shared/migration_lock.py`) and the retention erasure (`jobs/retention`: its handler, runs and migration hold) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_default.py` line 321, one condition changed: `'the erasure reaches a migrating workspace as an active one' if reached` becomes `'the erasure reaches a migrating workspace as an active one' if not reached`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/229 on voc-lead's carry of voc-mp-d's M1b-4 and preconditions 8 and 7 as 7.315.00 (at 7b9add4b5, tree e67ee250), the first record of this test: the Break, Red and Green above are this run's.
