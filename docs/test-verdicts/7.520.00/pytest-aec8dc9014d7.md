---
item: 7.520.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_rerun_writes_nothing_twice
digest: a2acf1c5ea6aea81bcb17ce8b9d662807a5917c219780332897d8e5abec930de
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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

feedback_boards B5 (7.520.00): M2's `feature-boards` step moves the deployment's feedback boards into
default (each row under default's prefix with every attribute as it is, the listing index placed, the rate counters
never copied), rebuilds default's board audience from its copied boards, and M1 no longer refuses a deployment holding
boards; with B5's D5 test, a copied supports' rekey keeps no marker holding its old id.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_rerun_writes_nothing_twice
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

An unchanged row written again. (voc-eval3's break, proven red at this test's own assertion by voc-eval2's run.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_feature_boards.py
+++ b/voc-datalake/scripts/workspaces/migration_feature_boards.py
@@ -265,1 +265,1 @@
-    if there is not None and {name: there.get(name) for name in AUDIENCE_FIELDS} == row:
+    if False:
```

## Red

```
______________________ test_a_rerun_writes_nothing_twice _______________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py:212: in test_a_rerun_writes_nothing_twice
    assert (first['board_audience'], again['board_audience']) == ('rebuilt', 'unchanged')
E   AssertionError: assert ('rebuilt', 'rebuilt') == ('rebuilt', 'unchanged')
E     
E     At index 1 diff: 'rebuilt' != 'unchanged'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_rerun_writes_nothing_twice
============================== 1 failed in 1.15s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_rerun_writes_nothing_twice
============================== 1 passed in 1.13s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

```
============================== 1 passed in 1.28s ===============================
```

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: a rerun writes nothing twice.
- **real_path**: the migration copy's own `feature-boards` step (`scripts/workspaces/migration_feature_boards.py`, through `migrate_copy.py`) and retention's board rekey (`lambda/jobs/retention/boards_rekey.py`), on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
