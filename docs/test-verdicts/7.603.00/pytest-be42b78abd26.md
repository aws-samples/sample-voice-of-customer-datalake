---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_runs_verify_reads_the_runs_clock_when_it_runs
digest: 11d1adbbf2c6293b10c044a50f0ecc5900a4da55b09f9f861f0198ed36875b5b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_runs_verify_reads_the_runs_clock_when_it_runs
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

applied_run hands run_step a verify built on the wall clock instead of the run's own clock, so verify_all's 'at' is not the run's time. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1366,1 +1366,1 @@
-verify=wiring.verify_for(now),
+verify=wiring.verify_for(m1.utc_now),  # voc-eval2 break
```

## Red

```
____________ test_the_runs_verify_reads_the_runs_clock_when_it_runs ____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py:122: in test_the_runs_verify_reads_the_runs_clock_when_it_runs
    assert world.log[-1] == ('verify', HOLDER, DEFAULT, NOW.isoformat())
E   AssertionError: assert ('verify', 'm...450261+00:00') == ('verify', 'm...:00:00+00:00')
E     
E     At index 3 diff: '2026-12-15T12:00:00.450261+00:00' != '2026-12-15T21:00:00+00:00'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_runs_verify_reads_the_runs_clock_when_it_runs
============================== 1 failed in 0.54s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_runs_verify_reads_the_runs_clock_when_it_runs
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (applied_run hands run_step a verify built on the wall clock instead of the run's own clock, so verify_all's 'at' is not the run's time.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert world.log[-1] == ('verify', HOLDER, DEFAULT, NOW.isoformat())  (in the test function)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
