---
item: 7.520.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_board_narrowed_since_its_copy_gives_the_narrower_row_in_m3s_delta[to-a-list]
digest: 4027eadbe1db883442d1d9b12f1662da1328e01366dcfbfca78c42dc142a9d75
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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

feedback_boards B5 (7.520.00): M2's `feature-boards` step moves the deployment's feedback boards into
default (each row under default's prefix with every attribute as it is, the listing index placed, the rate counters
never copied), rebuilds default's board audience from its copied boards, and M1 no longer refuses a deployment holding
boards; with B5's D5 test, a copied supports' rekey keeps no marker holding its old id.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_board_narrowed_since_its_copy_gives_the_narrower_row_in_m3s_delta[to-a-list]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The rebuild takes default's audience row as unchanged whenever one is there. (voc-eval2's own break: none of voc-eval3's turned this test red at its own assertion.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_feature_boards.py
+++ b/voc-datalake/scripts/workspaces/migration_feature_boards.py
@@ -292,1 +292,1 @@
-    if there is not None and {name: there.get(name) for name in AUDIENCE_FIELDS} == row:
+    if there is not None:
```

## Red

```
_ test_a_board_narrowed_since_its_copy_gives_the_narrower_row_in_m3s_delta[to-a-list] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py:413: in test_a_board_narrowed_since_its_copy_gives_the_narrower_row_in_m3s_delta
    assert (delta['families']['feedback_boards']['recopied'], delta['board_audience']) == (1, 'rebuilt')
E   AssertionError: assert (1, 'unchanged') == (1, 'rebuilt')
E     
E     At index 1 diff: 'unchanged' != 'rebuilt'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_board_narrowed_since_its_copy_gives_the_narrower_row_in_m3s_delta[to-a-list]
============================== 1 failed in 0.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_board_narrowed_since_its_copy_gives_the_narrower_row_in_m3s_delta[to-a-list]
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.91s ===============================
```

## Reasons

- **tests_item**: a board narrowed since its copy gives the narrower audience row in M3's delta, the old address no longer admitted.
- **real_path**: the migration copy's own `feature-boards` step (`scripts/workspaces/migration_feature_boards.py`, through `migrate_copy.py`) and retention's board rekey (`lambda/jobs/retention/boards_rekey.py`), on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 529f652d at b00a9ee68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
