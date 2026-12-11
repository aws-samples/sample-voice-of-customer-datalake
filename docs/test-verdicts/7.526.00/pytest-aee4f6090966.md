---
item: 7.526.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_runs_flag.py::TestTheJobRow::test_a_live_run_naming_the_person_leaves_the_ballots_complete_and_the_runs_not
digest: 48071dcd1b94d0b2b2c4b233a7b7149fe066cdebc7ba3ed5e453ded3d02ac490
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

The fix reverted: its own production change undone (the retention job and the settings view), the code as it stood before 7.526.00 (8c3db52c0's for these files). In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2703,9 +2703,6 @@
     # prioritization boards' ballots (jobs/retention/runs.py `board_ballots_fields`) and left no account holding the
     # address unverified (`board_ballots_accounts_not_erased` 0): `board_ballots_complete`, the field its rerun rule reads.
     'board_ballots_walked', 'board_ballots_complete',
-    # 7.526.00: whether that walk's engineering runs part ended with no run under way naming the person
-    # (`engineering_runs_under_way` 0): `engineering_runs_complete`, the field its own rerun rule reads.
-    'engineering_runs_complete',
     # 7.93.00 (3g-d2): the run's review registries check (`complete`, `not_backfilled`, `incomplete`), and whether it
     # owed its deployment lineage marks (with why, and what happens next) or replayed what an earlier run owed
     # (jobs/retention/registries.py `fields`).
--- a/voc-datalake/lambda/jobs/retention/board_ballots.py
+++ b/voc-datalake/lambda/jobs/retention/board_ballots.py
@@ -52,8 +52,7 @@
 ``persona_copiers_cleared``) and, in the deployment's scope, the plans they approved (``plans``) and (7.499.00) the
 ended engineering runs they started or acted on (``engineering``, ``engineering_actors_cleared``; a run under way left,
 ``engineering_runs_under_way``): person_walks.py, engineering_actors.py.
-``board_ballots_walked`` and ``board_ballots_complete`` cover those rows too, but for the engineering runs under way
-naming the person: their own flag, ``engineering_runs_complete`` (7.526.00, runs.py ``board_ballots_fields``).
+``board_ballots_walked`` and ``board_ballots_complete`` cover those rows too.
 
 Not reached: a room vote (``BALLOT#{row_id}#anon:{ballot_id}``, api/ballots_handler.py): it holds no person key, and
 its optional ``display_name`` is the voter's own free text (TENETS.md D5's gap; the voter's device keeps the vote's
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -37,9 +37,8 @@
 person on its next rows all the same. How long that lasts has no bound of its own: a run waits at a person's decision
 point (a budget, a failed checkout, a flow step) until someone decides, and 30 days after its start the supervisor
 holds it at the ``thirty_days`` point, which only a Stop ends. While the counter is above 0 the erasure is not complete
-for that person: the job's row says ``engineering_runs_complete: false`` (runs.py ``board_ballots_fields``: this walk
-is part of that phase; its own flag since 7.526.00), which asks for the runs to end and a rerun, and the job's details
-show the count; stop or finish those runs (the run
+for that person: the job's row says ``board_ballots_complete: false`` (runs.py ``board_ballots_fields``: this walk is
+part of that phase), which asks for a rerun, and the job's details show the count; stop or finish those runs (the run
 monitor's Stop), then run the erasure again. An ended run whose Stop is still closing its tasks as the walk passes
 keeps the person on those few rows (a rerun reaches them). Two races are left (7.500.00): a run under way read clean
 on which the person then acts on a prefix the walk has passed, before the job ends, is not counted (7.499.00 counted
--- a/voc-datalake/lambda/jobs/retention/runs.py
+++ b/voc-datalake/lambda/jobs/retention/runs.py
@@ -114,9 +114,6 @@
 BOARD_BALLOTS_DUE: Final = 'board_ballots_due'
 BOARD_BALLOTS_WALKED: Final = 'board_ballots_walked'
 BOARD_BALLOTS_COMPLETE: Final = 'board_ballots_complete'
-#: (7.526.00) Whether that walk's engineering runs part (engineering_actors.py, in the same phase) ended with no run under
-#: way naming the person (``engineering_runs_under_way`` 0): on the same rows, its own flag and its own rerun rule.
-ENGINEERING_RUNS_COMPLETE: Final = 'engineering_runs_complete'
 _CARRIED_FLAGS: Final = (LINEAGE_ALL, _UNCHECKED_MORE, DEPLOYMENT_WALKED, PINS_WALKED, PARTICIPANTS_WALKED,
                          AGENT_MEMORY_DUE, AGENT_MEMORY_WALKED, BOARD_BALLOTS_DUE, BOARD_BALLOTS_WALKED)
 #: The field of an erasure by email (boards.py ``ERASE_FIELD``; that module imports this one).
@@ -244,17 +244,17 @@
 
 def board_ballots_fields(run: Mapping[str, Any]) -> dict[str, Any]:
     """What a run that walks the prioritization boards' ballots (7.170.00) says of them on its job and audit rows:
-    ``BOARD_BALLOTS_WALKED``, ``BOARD_BALLOTS_COMPLETE`` (walked, no account holding the address unverified) and
-    (7.526.00) ``ENGINEERING_RUNS_COMPLETE`` (walked, no engineering run naming the person left as it was because it was
-    still under way, ``engineering_runs_under_way``: engineering_actors.py, in the same walk); nothing for any other
-    run. From 7.499.00 to 7.525.00 such a run made the ballots' flag false too, so the panel asked for the ballots'
-    rerun; each now has its own flag and step."""
+    ``BOARD_BALLOTS_WALKED`` and ``BOARD_BALLOTS_COMPLETE``; nothing for any other run. Since 7.499.00 an engineering
+    run naming the person left as it was because it was still under way (``engineering_runs_under_way``, 7.500.00:
+    another person's live run is not counted; engineering_actors.py, in the
+    same walk) makes it not complete too: the person is still on that run, and the rerun rule asks for the erasure
+    again (once the run has ended)."""
     if run.get(BOARD_BALLOTS_DUE) is not True:
         return {}
     walked = run.get(BOARD_BALLOTS_WALKED) is True
-    return {BOARD_BALLOTS_WALKED: walked,
-            BOARD_BALLOTS_COMPLETE: walked and not int(run.get(BOARD_BALLOTS_NOT_ERASED_COUNTER) or 0),
-            ENGINEERING_RUNS_COMPLETE: walked and not int(run.get(ENGINEERING_RUNS_UNDER_WAY_COUNTER) or 0)}
+    left = sum(int(run.get(counter) or 0) for counter in (BOARD_BALLOTS_NOT_ERASED_COUNTER,
+                                                         ENGINEERING_RUNS_UNDER_WAY_COUNTER))
+    return {BOARD_BALLOTS_WALKED: walked, BOARD_BALLOTS_COMPLETE: walked and not left}
 
 
 def _job_fields(run: Mapping[str, Any]) -> dict[str, Any]:
```

## Red

```
E   assert (False, None) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_runs_flag.py::TestTheJobRow::test_a_live_run_naming_the_person_leaves_the_ballots_complete_and_the_runs_not
============================== 1 failed in 0.78s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_runs_flag.py::TestTheJobRow::test_a_live_run_naming_the_person_leaves_the_ballots_complete_and_the_runs_not
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.73s ===============================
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
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
