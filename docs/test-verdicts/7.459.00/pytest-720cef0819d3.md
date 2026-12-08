---
item: 7.459.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_the_deployments_run_record_keeps_why_the_delta_stopped
digest: 574a163ffb850ce87041e73a2a4aba7cef42dc64126dde3255a6eaba90a82b3e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-3, part 1: the cut-over's one process, scripts/workspaces/migrate_cutover.py run, the freeze, the delta and its counts' check under one hold of the migration lock.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_the_deployments_run_record_keeps_why_the_delta_stopped
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 833b482ac with voc-mp-e-merge's staged files copied in (the staged tree 67ef1d8f), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

The run's record keeps each field as its text, not as the report has it (the delta's `changed` map lost).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -558,7 +558,7 @@
                fields: Iterable[str] = RUN_FIELDS) -> dict[str, Any]:
     """The run's row: its key, the release the step ran from, and ``fields`` (M2's ``RUN_FIELDS``; M3's its own) as
     the report has them."""
-    kept = {name: report[name] for name in fields if report.get(name) is not None}
+    kept = {name: str(report[name]) for name in fields if report.get(name) is not None}
     return {'pk': MIGRATION_RUNS_PARTITION, 'sk': f'{at}#{holder}', 'holder': holder, 'release': release, 'at': at,
             **kept}
 
```

## Red

```
_________ test_the_deployments_run_record_keeps_why_the_delta_stopped __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py:256: in test_the_deployments_run_record_keeps_why_the_delta_stopped
    assert {key: row[key] for key in kept} == {key: report[key] for key in kept}
E   assert {'delta_step'...runs']}", ...} == {'delta_step'..._runs']}, ...}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'freeze_lifted': 'True'} != {'freeze_lifted': True}
E     {'changed': "{'runs': ['import_runs']}"} != {'changed': {'runs': ['import_runs']}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_the_deployments_run_record_keeps_why_the_delta_stopped
============================== 1 failed in 0.49s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_the_deployments_run_record_keeps_why_the_delta_stopped
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** The deployments run record keeps why the delta stopped.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py: the freeze, the delta inside one hold, the lift) with M2's real steps' store wiring (migrate_copy.py) and M1's lock check, driven through their own stores; only the clock, the sleep, M1's dry run and the steps' answers are injected.
- **Not a tautology.** The expected reasons, outcomes and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the run's record keeps each field as its text, not as the report has it (the delta's `changed` map lost)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on M3-3 part 1 rebased onto origin (833b482ac plus its staged files, tree 67ef1d8f): re-recorded on the new base: its earlier record's sha is no longer an ancestor. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree fd6b0120 at f8fa1920e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
