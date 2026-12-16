---
item: 7.525.00
test: voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_last_check_runs_before_open_writes_and_the_close_is_handed_its_answer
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_last_check_runs_before_open_writes_and_the_close_is_handed_its_answer
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The close is handed a lambda that runs the injected last check again instead of the answer already taken before open_writes.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_opening.py b/voc-datalake/scripts/workspaces/migrate_opening.py
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -227,7 +227,7 @@
         return _stop(opened.get('reason'), str(opened.get('stopped_at') or writes.OPEN_WRITES))
     # the check's answer handed to the close, never taken again after the saved links' delete
     closed = cutover.close_held(steps.store, held, holder, default, freeze_holder,
-                                last_check=lambda _held, _holder: checked, listing=listing)
+                                last_check=lambda _held, _holder: steps.last_check(_held, _holder, default), listing=listing)  # voc-eval break
     # 7.603.00: the counters' note of the deployment's drift, kept for the run's report (never a stop)
     drift = {'counters_drift': counted['drift'], 'counters_drift_rows': counted.get('drift_rows')} if counted.get(
         'drift') else {}
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening.py F                [100%]
voc-datalake/lambda/shared/test/test_migrate_opening.py:227: in test_the_last_check_runs_before_open_writes_and_the_close_is_handed_its_answer
E   AssertionError: assert 2 == 1
E    +  where 2 = <built-in method count of list object at 0xf8bde7c0ba80>('last-check:migration-m3-run777:ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E    +    where <built-in method count of list object at 0xf8bde7c0ba80> = ['listing-name', 'tokens', 'participant-tokens', 'voice-sessions', 'deleted-projects', 'forms', ...].count
FAILED voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_last_check_runs_before_open_writes_and_the_close_is_handed_its_answer
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `migrate_opening.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening.py .                [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening.py .                [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening.py .                [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: the last check runs before open writes and the close is handed its answer.
- **real_path**: the cut-over's own opening (`scripts/workspaces/migrate_opening.py`, `migrate_cutover.py`) and its steps, on its injected stand-ins or moto as each test runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own rule, refitted to today's code (its line moved or was rewritten); the Red and Green above are this run's.
