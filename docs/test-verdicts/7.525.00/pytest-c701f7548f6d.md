---
item: 7.525.00
test: voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_last_check_runs_before_open_writes_and_the_close_is_handed_its_answer
digest: c5460a556debf87995bde879068ce90a1202d35a77b865f431090cc69d864238
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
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

The close checks again. (voc-eval3's break, proven red at this test's own assertion by voc-eval2's run.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -156,1 +156,1 @@
-                                  last_check=lambda _held, _holder: checked, listing=listing)
+                                  last_check=steps.last_check, listing=listing)
```

## Red

```
_ test_the_last_check_runs_before_open_writes_and_the_close_is_handed_its_answer _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py:142: in test_the_last_check_runs_before_open_writes_and_the_close_is_handed_its_answer
    assert run.count(f'last-check:{HOLDER}') == 1   # never taken again after the delete
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 2 == 1
E    +  where 2 = <built-in method count of list object at 0xe960fde7cc80>('last-check:migration-m3-run777')
E    +    where <built-in method count of list object at 0xe960fde7cc80> = ['listing-name', 'tokens', 'voice-sessions', 'deleted-projects', 'forms', 'plugins', ...].count
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_last_check_runs_before_open_writes_and_the_close_is_handed_its_answer
============================== 1 failed in 0.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_last_check_runs_before_open_writes_and_the_close_is_handed_its_answer
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: the last check runs before open writes and the close is handed its answer.
- **real_path**: the cut-over's own opening (`scripts/workspaces/migrate_opening.py`, `migrate_cutover.py`) and its steps, on its injected stand-ins or moto as each test runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
