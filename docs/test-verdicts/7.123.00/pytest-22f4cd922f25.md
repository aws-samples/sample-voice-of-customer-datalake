---
item: 7.123.00
test: voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspaces_scoring_setup_is_its_own
digest: bfcede38de111dcb6e3c2a64820c6cc04bc64f703d1e9144dc3cdfb23338a103
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e47b74861
tree: aa1cb7fd51fd98c0428bf6f0d1922a75d80aa24d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The prioritization board takes the request's workspace through 7.103.00's seam (3h-S3c part 3): with the seam on, a workspace's rows, ballots and scoring setup live on its own board partition (`WS#{ws}#PRIORITIZATION`), its rows are filtered by the workspace's own roles (only its admin sees every row, never the deployment's `admins` group), only its admin saves its scoring setup, a workspace row's delete never closes the deployment's room vote, and the room votes (still the deployment's) refuse a request naming a workspace before any route. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspaces_scoring_setup_is_its_own
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree e9efc134 on voc-mp-d's 0b0356f7e, `git show :PATH`), on Python 3.15.2. Recorded at 31cd8ce0d
(7.116.00, on origin and an ancestor of the author's HEAD), as voc-lead asked. The author's tree was not edited.

## Break

The scoring setup is written to the deployment's partition again (`write_config`'s key), whatever the scope. (Breaking only the read leaves this case green: it pins where the setup is saved.)

```diff
diff --git a/voc-datalake/lambda/shared/prioritization_axes.py b/voc-datalake/lambda/shared/prioritization_axes.py
--- a/voc-datalake/lambda/shared/prioritization_axes.py
+++ b/voc-datalake/lambda/shared/prioritization_axes.py
@@ -433,7 +433,7 @@
     is told to reload), so no read-then-write window exists.
     """
     item = {
-        'pk': scoped_pk(workspace, PRIORITIZATION_PK), 'sk': CONFIG_SK, 'axes': wire_axes(axes),
+        'pk': scoped_pk(None, PRIORITIZATION_PK), 'sk': CONFIG_SK, 'axes': wire_axes(axes),
         'config_version': base_version + 1, 'updated_at': now, 'updated_by': updated_by,
         **({EDITOR_SUB_FIELD: updated_by_sub} if updated_by_sub else {}),
     }
```

## Red

```
__________________ test_a_workspaces_scoring_setup_is_its_own __________________
<scratch>/voc-datalake/lambda/api/test/test_board_routes_workspace.py:206: in test_a_workspaces_scoring_setup_is_its_own
    assert [item['sk'] for item in _board(world, BOARD_A)] == ['CONFIG']
E   AssertionError: assert [] == ['CONFIG']
E     
E     Right contains one more item: 'CONFIG'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspaces_scoring_setup_is_its_own
============================== 1 failed in 0.82s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspaces_scoring_setup_is_its_own
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

## Reasons

- **Tests the item.** A's admin saves A's scoring setup; it must be A's own CONFIG row, the deployment's untouched (version 0) and the cache counter bumped A's. Broken, A's board holds no CONFIG (line 206).
- **Real path.** The projects API (and the ballots API for the room votes) run end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own board rows; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 44 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
