---
item: 7.526.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_runs_flag.py::TestTheJobRow::test_a_live_run_naming_the_person_leaves_the_ballots_complete_and_the_runs_not
digest: 693d2a95196ef6b6d8b20b0f60de24f374bf5fdde010915d59a1b2b0e9efa87e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 8df117e84
tree: 54ab55a5497343599c21fa03e3a821c7a916a453
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-r2 follow-up (7.526.00, kind fix; train 34's carry review): a live engineering run naming the person made
`board_ballots_complete` false, so the erasure panel said the prioritization ballots were not erased and asked for a
rerun for them. The fix gives the runs their own flag (`engineering_runs_complete`) and panel step; the ballots' flag
reads the ballots alone again. No route, grant or row kind is new.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_runs_flag.py::TestTheJobRow::test_a_live_run_naming_the_person_leaves_the_ballots_complete_and_the_runs_not
```

Every run below is this command, run from the root of a scratch tree checked out at ecf475a6b (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The fix reverted: its own production change undone (the retention job and the settings view), the code as it stood before 7.526.00 (8c3db52c0's for these files). In the scratch tree: (Refitted at train 57, to the code as 3g3-c slice 2b left it: the same break of the same rule; the 7.526.00 fix is still in today's code, but the runs.py constant hunk no longer applies because WORKSPACE_LINEAGE_PASSED now follows ENGINEERING_RUNS_COMPLETE; only the part of the revert that changes behaviour (board_ballots_fields' return) is refitted, leaving the now-unused constant and the settings_handler, board_ballots and engineering_actors hunks out, since these tests do not read them.)

```diff
--- a/voc-datalake/lambda/jobs/retention/runs.py
+++ b/voc-datalake/lambda/jobs/retention/runs.py
@@ -264,3 +264,3 @@
-    return {BOARD_BALLOTS_WALKED: walked,
-            BOARD_BALLOTS_COMPLETE: walked and not int(run.get(BOARD_BALLOTS_NOT_ERASED_COUNTER) or 0),
-            ENGINEERING_RUNS_COMPLETE: walked and not int(run.get(ENGINEERING_RUNS_UNDER_WAY_COUNTER) or 0)}
+    left = sum(int(run.get(counter) or 0) for counter in (BOARD_BALLOTS_NOT_ERASED_COUNTER,
+                                                         ENGINEERING_RUNS_UNDER_WAY_COUNTER))
+    return {BOARD_BALLOTS_WALKED: walked, BOARD_BALLOTS_COMPLETE: walked and not left}
```

## Red

```
E   assert (False, None) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_runs_flag.py::TestTheJobRow::test_a_live_run_naming_the_person_leaves_the_ballots_complete_and_the_runs_not
============================== 1 failed in 0.63s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_runs_flag.py::TestTheJobRow::test_a_live_run_naming_the_person_leaves_the_ballots_complete_and_the_runs_not
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

## Reasons

- **tests_item**: a live engineering run naming the person leaves `board_ballots_complete` true and `engineering_runs_complete` false.
- **real_path**: the retention worker's own erasure job (`lambda/jobs/retention/runs.py`, `board_ballots.py`, `engineering_actors.py`) and the settings API's job view (`lambda/api/settings_handler.py`), as the job writes its row.
- **fails_on_break**: with the fix reverted (the break above), the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 54ab55a5 at 8df117e84 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
