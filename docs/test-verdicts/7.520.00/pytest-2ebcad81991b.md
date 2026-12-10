---
item: 7.520.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_defaults_hard_delete_sweeps_every_copy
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_defaults_hard_delete_sweeps_every_copy
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The listing left the deployments. (voc-eval3's break, proven red at this test's own assertion by voc-eval2's run.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_feature_boards.py
+++ b/voc-datalake/scripts/workspaces/migration_feature_boards.py
@@ -144,2 +144,2 @@
-        raise Refused(UNKNOWN_BOARD_ROW)  # never a key default's stores would not build
-    return item
+        raise Refused(UNKNOWN_BOARD_ROW)  # never a key default's stores would not build
+    return {**item, 'gsi1pk': str(item['gsi1pk']).rsplit('#', 1)[-1]} if 'gsi1pk' in item else item
```

## Red

```
_________________ test_defaults_hard_delete_sweeps_every_copy __________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py:236: in test_defaults_hard_delete_sweeps_every_copy
    assert {pk for pk, _sk in _copies(deployment)} <= swept
E   AssertionError: assert {'WS#ws_01M9F...abbccdd', ...} <= {'WS#ws_01M9F...OARDS#SEEDED'}
E     
E     Extra items in the left set:
E     'WS#ws_01M9FX674ASSRRTMH22G2TSCCR#SLUG#closed-board'
E     'WS#ws_01M9FX674ASSRRTMH22G2TSCCR#SLUG#sales-feature-requests'
E     'WS#ws_01M9FX674ASSRRTMH22G2TSCCR#BOARD#brd_0a1b2c3d'
E     'WS#ws_01M9FX674ASSRRTMH22G2TSCCR#SLUG#beta-feedback'
E     'WS#ws_01M9FX674ASSRRTMH22G2TSCCR#BOARD#brd_sales'...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_defaults_hard_delete_sweeps_every_copy
============================== 1 failed in 0.98s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_defaults_hard_delete_sweeps_every_copy
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 1.07s ===============================
```

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: defaults hard delete sweeps every copy.
- **real_path**: the migration copy's own `feature-boards` step (`scripts/workspaces/migration_feature_boards.py`, through `migrate_copy.py`) and retention's board rekey (`lambda/jobs/retention/boards_rekey.py`), on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
