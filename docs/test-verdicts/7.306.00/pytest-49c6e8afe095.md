---
item: 7.306.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_reading_past_its_cap_refuses_its_check_never_the_whole_run
digest: 4409a86e4b35264f0744657f7dc1a6a07f9f6f379bed09a27d722864e9b738be
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: f55325f6b
tree: dae0178fbcc7b4c3f49eac9b22cf5d94697199da
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M1b-2 of the migration into default: the dry run's families placed by every form the code writes (a sweep holds the forms to the writers), the deployment's quiet judged by every kind of work read from its own table and re-read before quiet is judged (each reading bounded by its cap, never quiet on an old zero), the schedules and state machines named as the stacks name them, the raw and import buckets' prefixes counted by their kinds, and the report a new file its operator alone can read.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_reading_past_its_cap_refuses_its_check_never_the_whole_run
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migrate_default.py` line 326, one condition changed: `return Check(6, 'schedules', False, f'not listed: {bound}: raise --max-pages')` becomes `return Check(6, 'schedules', True, f'not listed: {bound}: raise --max-pages')`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -323,7 +323,7 @@
     try:
         schedules = list(read(max_pages))
     except quiet.CapReached as bound:
-        return Check(6, 'schedules', False, f'not listed: {bound}: raise --max-pages')
+        return Check(6, 'schedules', True, f'not listed: {bound}: raise --max-pages')
     passed, detail = quiet.schedules_verdict(schedules)
     return Check(6, 'schedules', passed, detail)
 
```

## Red

```
______ test_a_reading_past_its_cap_refuses_its_check_never_the_whole_run _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:195: in test_a_reading_past_its_cap_refuses_its_check_never_the_whole_run
    assert script.schedules_check(capped, 2) == script.Check(
E   AssertionError: assert Check(precond... --max-pages') == Check(precond... --max-pages')
E     
E     Omitting 3 identical items, use -vv to show
E     Differing attributes:
E     ['passed']
E     
E     Drill down into differing attribute passed:
E       passed: True != False
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_reading_past_its_cap_refuses_its_check_never_the_whole_run
============================== 1 failed in 0.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_reading_past_its_cap_refuses_its_check_never_the_whole_run
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

## Reasons

- **Tests the item.** A reading past its cap refuses its check never the whole run.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_default.py` line 326, one condition changed: `return Check(6, 'schedules', False, f'not listed: {bound}: raise --max-pages')` becomes `return Check(6, 'schedules', True, f'not listed: {bound}: raise --max-pages')`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.306.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree dae0178f at f55325f6b (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
