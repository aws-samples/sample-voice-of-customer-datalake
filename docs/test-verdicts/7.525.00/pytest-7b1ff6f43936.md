---
item: 7.525.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_read_back.py::test_a_read_back_that_saw_the_row_standing_keeps_the_freeze_and_says_so
digest: 5461f05261b1309e17ad4b63f98a031dd72044372c517c627035b4878ddc4cf0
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_read_back.py::test_a_read_back_that_saw_the_row_standing_keeps_the_freeze_and_says_so
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Standing said unread. (voc-eval3's break, proven red at this test's own assertion by voc-eval2's run.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -741,1 +741,1 @@
-    return {'freeze_lifted': gone, 'freeze_state': FREEZE_GONE if gone else FREEZE_STANDING}
+    return {'freeze_lifted': gone, 'freeze_state': FREEZE_GONE if gone else 'unread'}
```

## Red

```
___ test_a_read_back_that_saw_the_row_standing_keeps_the_freeze_and_says_so ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_read_back.py:58: in test_a_read_back_that_saw_the_row_standing_keeps_the_freeze_and_says_so
    assert (report['opening_freeze_state'], report.get('freeze_lifted'), report.get('freeze_kept')) == (
E   AssertionError: assert ('unread', False, 'marked') == ('standing', False, 'marked')
E     
E     At index 0 diff: 'unread' != 'standing'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_read_back.py::test_a_read_back_that_saw_the_row_standing_keeps_the_freeze_and_says_so
============================== 1 failed in 0.49s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_read_back.py::test_a_read_back_that_saw_the_row_standing_keeps_the_freeze_and_says_so
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: a read back that saw the row standing keeps the freeze and says so.
- **real_path**: the cut-over's own opening (`scripts/workspaces/migrate_opening.py`, `migrate_cutover.py`) and its steps, on its injected stand-ins or moto as each test runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
