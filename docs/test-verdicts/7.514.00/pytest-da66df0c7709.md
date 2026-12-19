---
item: 7.514.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_visitors_read_never_seeds_a_workspaces_boards
digest: 911e98e94b4fba95fa14fffc67dc0388bb1b03bcedbf0e02fbd202f08b83d3c3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B3c-1 (voc-mp-g's B3 design, ~/reports/voc-mp-g-b3-design.md, Q1 and Q3 as recommended; on 7.513.00): the board routes' public way into a workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_visitors_read_never_seeds_a_workspaces_boards
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/lambda/shared/feature_boards_access.py`, `return scope_for(viewer, workspace, seeds=False,` became `return scope_for(viewer, workspace, seeds=True,  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte. (Refitted at train 47's last records, 7bbe541a2: the same changed lines, the context lines around them that later carries reworded left out.).

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_access.py b/voc-datalake/lambda/shared/feature_boards_access.py
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -201,7 +201,7 @@
         raise NotFoundError(BOARD_NOT_FOUND)
     if not (public_read or public_write):
         raise ValidationError(NOT_ON_PUBLIC_BOARD, code=NOT_ON_PUBLIC_BOARD_CODE)
-    return scope_for(viewer, workspace, seeds=False,
+    return scope_for(viewer, workspace, seeds=True,  # voc-eval3 break
                      workspace_slug=request_header(event, BOARD_WORKSPACE_HEADER) or '')
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py F   [100%]
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:313: in test_a_visitors_read_never_seeds_a_workspaces_boards
E   AssertionError: assert [{'pk': 'WS#w...: False, ...}] == []
E     
E     Left contains 4 more items, first extra item: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DE#BOARD#brd_sales', 'sk': 'META', 'board_id': 'brd_sales', 'slug': 'sales-feature-requests', ...}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_visitors_read_never_seeds_a_workspaces_boards
========================= 1 failed, 1 warning in 0.81s =========================
```

## Green

After `feature_boards_access.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.94s =========================
```

## Reasons

A non-member's call writes nothing there: no board, so the listing is empty and the default board is the one 404; the workspace's partition stays empty (no Sales board, slug guard, seeded marker or audience row). Real path: the engagement API through its handler (the boards' routes, shared/feature_boards_access.py and shared/workspace_routing.py's slug guard) over moto's tables with the cross-workspace suite's two seeded workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged by another evaluator on the helper's own patch; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test unchanged, its Break refitted (the same changed lines; their context moved). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.514.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval2: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
