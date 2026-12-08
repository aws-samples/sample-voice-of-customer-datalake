---
item: 7.459.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_main_refuses_run_apply_before_reading_the_stacks_until_m3_2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_main_refuses_run_apply_before_reading_the_stacks_until_m3_2
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 833b482ac with voc-mp-e-merge's staged files copied in (the staged tree 67ef1d8f), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

The command line reads the stacks before refusing `run --apply`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -602,8 +602,6 @@
     def run(aws: Any) -> dict[str, Any]:
         if options.step == FREEZE and options.apply:  # refused before any read: no AWS error can stand in its place
             return freeze_apply_refused(m1.utc_now)
-        if options.step == RUN and options.apply:
-            return run_apply_refused(m1.utc_now)
         deployment = m1.read_deployment(aws, options.prefix)
         store = store_for(aws, deployment)
         if options.step == RUN:
```

## Red

```
_______ test_main_refuses_run_apply_before_reading_the_stacks_until_m3_2 _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py:227: in test_main_refuses_run_apply_before_reading_the_stacks_until_m3_2
    assert script.main(['run', '--apply', '--region', 'us-west-2', '--report', str(path)]) == 1
E   AssertionError: assert 2 == 1
E    +  where 2 = <function main at 0xe5f2cc914f60>(['run', '--apply', '--region', 'us-west-2', '--report', '<tmp>'])
E    +    where <function main at 0xe5f2cc914f60> = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.main
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_main_refuses_run_apply_before_reading_the_stacks_until_m3_2
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_main_refuses_run_apply_before_reading_the_stacks_until_m3_2
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** Main refuses run apply before reading the stacks until m3 2.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py: the freeze, the delta inside one hold, the lift) with M2's real steps' store wiring (migrate_copy.py) and M1's lock check, driven through their own stores; only the clock, the sleep, M1's dry run and the steps' answers are injected.
- **Not a tautology.** The expected reasons, outcomes and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the command line reads the stacks before refusing `run --apply`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on M3-3 part 1 rebased onto origin (833b482ac plus its staged files, tree 67ef1d8f): re-recorded on the new base: its earlier record's sha is no longer an ancestor. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree fd6b0120 at f8fa1920e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
