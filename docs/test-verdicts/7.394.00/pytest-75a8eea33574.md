---
item: 7.394.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_family_that_moves_with_no_m2_step_yet_refuses_precondition_2_named[row4-False]
digest: a40bc6b12bd24b9dc58b578e62ba28c3f3eb15c7c3399ea73de28b18b97c581e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 78db8383a
tree: fec66c024745b916069af4747e3ebaeb56e71661
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M1's precondition 2 refuses a family M2 has no step for (voc-mp-e's finding 1, a trust gap, D5).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_family_that_moves_with_no_m2_step_yet_refuses_precondition_2_named[row4-False]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

family_checks refuses blockers only again, whatever awaiting_step says.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -766,7 +766,7 @@
     unplaced = {name: entry for name, entry in sorted(counts.items()) if entry.kind == families.UNPLACED}
     # A family M1 places ``moves`` but no M2 step copies yet is refused as a blocker is (families.py ``awaiting_step``)
     blocked = {name: entry for name, entry in sorted(counts.items())
-               if entry.kind == families.BLOCKER or families.awaiting_step(name, entry.kind, entry.tables)}
+               if entry.kind == families.BLOCKER}
     placed = ('every row placed' if not unplaced else 'forms no family claims: ' + ', '.join(
         f"{name.split(':', 2)[1]} {name.split(':', 2)[2]} ({entry.rows} rows)" for name, entry in unplaced.items()))
     forms = ('none' if not blocked else 'rows of families with no workspace form or no M2 step yet: ' + ', '.join(
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:2203: in test_a_family_that_moves_with_no_m2_step_yet_refuses_precondition_2_named
E   AssertionError: assert True is False
E    +  where True = Check(precondition=2, name='families_have_workspace_forms', passed=True, detail='none').passed
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_family_that_moves_with_no_m2_step_yet_refuses_precondition_2_named[row4-False]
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
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A family that moves with no m2 step yet refuses precondition 2 named.
- **Real path.** The real dry run's checks (`scripts/workspaces/migrate_default.py`, `migration_families.py`, `migration_quiet.py`), loaded by path; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (family_checks refuses blockers only again, whatever awaiting_step says), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.394.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 19 (at c9289346d) as 7.394.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 24 (at 78db8383a) as 7.394.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
