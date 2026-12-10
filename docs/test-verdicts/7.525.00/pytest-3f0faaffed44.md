---
item: 7.525.00
test: voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_name_read_that_fails_is_the_runs_error_before_any_write
digest: de7682828aec727e19dc4da631abd47bb1f457461074f198284de7fa685f01d9
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: b00a9ee68
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_name_read_that_fails_is_the_runs_error_before_any_write
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A failed read of default's name is a refusal, not the run's error. (voc-eval2's own break: none of voc-eval3's turned this test red at its own assertion.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -778,1 +778,1 @@
-        return {'status': m1.ERROR, 'reason': DEFAULT_NAME_UNREAD, 'stopped_at': STEP_CLOSE,
+        return {'status': m1.REFUSED, 'reason': DEFAULT_NAME_UNREAD, 'stopped_at': STEP_CLOSE,
```

## Red

```
________ test_a_name_read_that_fails_is_the_runs_error_before_any_write ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py:188: in test_a_name_read_that_fails_is_the_runs_error_before_any_write
    assert (answer['status'], answer['reason'], answer['error_code']) == ('error', 'default_name_unread',
E   AssertionError: assert ('refused', '...ingException') == ('error', 'de...ingException')
E     
E     At index 0 diff: 'refused' != 'error'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_name_read_that_fails_is_the_runs_error_before_any_write
============================== 1 failed in 0.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_name_read_that_fails_is_the_runs_error_before_any_write
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

## Reasons

- **tests_item**: a name read that fails is the run's error, `default_name_unread` with its AWS code, before any write.
- **real_path**: the cut-over's own opening (`scripts/workspaces/migrate_opening.py`, `migrate_cutover.py`) and its steps, on its injected stand-ins or moto as each test runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 529f652d at b00a9ee68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
