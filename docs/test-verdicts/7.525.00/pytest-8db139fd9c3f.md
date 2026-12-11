---
item: 7.525.00
test: voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_last_check_that_refuses_leaves_the_saved_links_for_the_rollback
digest: d2f6ba1fcb2209de7259a60a44e748aa18b40327452865d9cf5fe1782712f00f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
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

3h-M3's cut-over, M3-5: the opening (7.525.00), and the three fixes its carries named: its steps in
order (the routes, the counters, the last check, open writes, then the close handed the check's answer), every page
renewing the run's hold, each stop named with its step, an injected step's own reason kept in the run's report and
record, an owner who left default leaving their agents off.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_last_check_that_refuses_leaves_the_saved_links_for_the_rollback
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

No step reason. (voc-eval3's break, proven red at this test's own assertion by voc-eval2's run.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -135,1 +135,1 @@
-            **({'step_reason': own} if own is not None else {})}
+            }
```

## Red

```
____ test_a_last_check_that_refuses_leaves_the_saved_links_for_the_rollback ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py:162: in test_a_last_check_that_refuses_leaves_the_saved_links_for_the_rollback
    assert answer == {'status': 'refused', 'reason': 'last_check_refused', 'stopped_at': 'last_check',
E   AssertionError: assert {'status': 'r...ifted': False} == {'status': 'r...': False, ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Right contains 1 more item:
E     {'step_reason': 'digests_differ'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_last_check_that_refuses_leaves_the_saved_links_for_the_rollback
============================== 1 failed in 0.87s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_last_check_that_refuses_leaves_the_saved_links_for_the_rollback
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: a last check that refuses leaves the saved links for the rollback.
- **real_path**: the cut-over's own opening (`scripts/workspaces/migrate_opening.py`, `migrate_cutover.py`) and its steps, on its injected stand-ins or moto as each test runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
