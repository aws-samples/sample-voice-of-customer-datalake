---
item: 7.525.00
test: voc-datalake/lambda/shared/test/test_migrate_opening.py::test_open_writes_that_stops_ends_the_opening_at_its_step_before_the_close
digest: 14dc8210b8f64c3d6d115fda189d400e697711e37dc66882abff493c6e96353c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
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

3h-M3's cut-over, M3-5: the opening (7.525.00), and the three fixes its carries named: its steps in
order (the routes, the counters, the last check, open writes, then the close handed the check's answer), every page
renewing the run's hold, each stop named with its step, an injected step's own reason kept in the run's report and
record, an owner who left default leaving their agents off.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening.py::test_open_writes_that_stops_ends_the_opening_at_its_step_before_the_close
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A stopped open writes is named by its own step, not where it stopped. (voc-eval2's own break: none of voc-eval3's turned this test red at its own assertion.) (Refitted at train 39, 529f652d: 7.533.00's hold moved the opening's steps one block out, so each line of the break is 4 spaces less indented; the same lines otherwise.) In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_opening.py b/voc-datalake/scripts/workspaces/migrate_opening.py
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -224,7 +224,7 @@
         return _stop(OPENING_NOT_MARKED, STEP_OPENING_BEGUN)
     opened = writes.open_writes(steps.writes_store, default, apply=True, guard=guard, max_pages=steps.max_pages)
     if opened.get('status') != 'ready':
-        return _stop(opened.get('reason'), str(opened.get('stopped_at') or writes.OPEN_WRITES))
+        return _stop(opened.get('reason'), str(writes.OPEN_WRITES))
     # the check's answer handed to the close, never taken again after the saved links' delete
     closed = cutover.close_held(steps.store, held, holder, default, freeze_holder,
                                 last_check=lambda _held, _holder: checked, listing=listing)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening.py F                [100%]
voc-datalake/lambda/shared/test/test_migrate_opening.py:325: in test_open_writes_that_stops_ends_the_opening_at_its_step_before_the_close
E   AssertionError: assert ('lock_lost', 'open-writes') == ('lock_lost', 'clear-pending')
E     
E     At index 1 diff: 'open-writes' != 'clear-pending'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_opening.py::test_open_writes_that_stops_ends_the_opening_at_its_step_before_the_close
========================= 1 failed, 1 warning in 0.68s =========================
```

## Green

After `migrate_opening.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening.py .                [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening.py .                [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening.py .                [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: open writes that stops ends the opening at the step it stopped at, before the close.
- **real_path**: the cut-over's own opening (`scripts/workspaces/migrate_opening.py`, `migrate_cutover.py`) and its steps, on its injected stand-ins or moto as each test runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
