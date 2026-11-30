---
item: 7.123.00
test: voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspaces_board_reads_its_own_rows_only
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspaces_board_reads_its_own_rows_only
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree e9efc134 on voc-mp-d's 0b0356f7e, `git show :PATH`), on Python 3.15.2. Recorded at 31cd8ce0d
(7.116.00, on origin and an ancestor of the author's HEAD), as voc-lead asked. The author's tree was not edited.

## Break

The board's listing query reads the deployment's partition again (the writes stay A's). Moving every read and write to the deployment's (`_board_pk`) leaves this case green, since the visibility filter then hides the other projects' rows from A's editor; the write side is caught by `test_a_members_row_lands_on_their_workspaces_board_only`.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -2288,7 +2288,7 @@
         raise ConfigurationError('Aggregates table not configured')
     items: list[dict] = []
     query_kwargs: dict[str, Any] = {
-        'KeyConditionExpression': Key('pk').eq(_board_pk()),
+        'KeyConditionExpression': Key('pk').eq(PRIORITIZATION_PK),
     }
     for _ in range(MAX_PRIORITIZATION_PAGES):
         response = table.query(**query_kwargs)
```

## Red

```
_______________ test_a_workspaces_board_reads_its_own_rows_only ________________
<scratch>/voc-datalake/lambda/api/test/test_board_routes_workspace.py:179: in test_a_workspaces_board_reads_its_own_rows_only
    assert set(answer['rows']) == {mine}
E   AssertionError: assert set() == {'row_proj_20...0000_default'}
E     
E     Extra items in the right set:
E     'row_proj_20261127090000_aaaa0000_default'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspaces_board_reads_its_own_rows_only
============================== 1 failed in 0.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspaces_board_reads_its_own_rows_only
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

## Reasons

- **Tests the item.** The same project ids have rows on the deployment's board and B's; A's board listing must hold A's row only. Broken, A's own row is missing (line 179).
- **Real path.** The projects API (and the ballots API for the room votes) run end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own board rows; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 44 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
