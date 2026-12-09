---
item: 7.491.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_request_is_recounted_with_its_own_boards_template
digest: bcabc525697ff5a248529527c2ec4b81f4b4ec498c45d8714802370084a0894d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 418943abe
tree: f3ee30ba10b1e049c94ba42b1178cd2fe9b64d9b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B4a (voc-mp-g's design, voc-lead.md 21:15; after B2a, 7.455.00): an erasure by email reaches every workspace's feedback boards.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_request_is_recounted_with_its_own_boards_template
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

recount reads the board in the deployment's partition: no board there, template '' reads as blank, totals lose 'affected': (1, False) != (1, True)

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards_rekey.py b/voc-datalake/lambda/jobs/retention/boards_rekey.py
--- a/voc-datalake/lambda/jobs/retention/boards_rekey.py
+++ b/voc-datalake/lambda/jobs/retention/boards_rekey.py
@@ -142,7 +142,7 @@
     request = get_request(table, request_id, workspace=workspace)
     if request is None:
         return
-    board = get_board(table, board_id_of(request), workspace=workspace)
+    board = get_board(table, board_id_of(request), workspace=None)  # voc-eval break
     template = str((board or {}).get('template', ''))
     try:
         recompute_totals(table, request_id, template, workspace=workspace)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:108: in test_a_workspaces_request_is_recounted_with_its_own_boards_template
E   assert (1, False) == (1, True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_request_is_recounted_with_its_own_boards_template
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `boards_rekey.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces request is recounted with its own boards template.
- **Real path.** The real retention worker's board erasure (lambda/jobs/retention/boards.py, boards_rekey.py, shared/retention.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (recount reads the board in the deployment's partition: no board there, template '' reads as blank, totals lose 'affected': (1, False) != (1, True)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.491.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
