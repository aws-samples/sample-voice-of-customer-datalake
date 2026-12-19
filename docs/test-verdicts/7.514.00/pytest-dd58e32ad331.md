---
item: 7.514.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_another_workspaces_board_or_request_is_never_reached_through_a_slug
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_another_workspaces_board_or_request_is_never_reached_through_a_slug
```

## Break

The Break of its REJECT record (`pytest-dd58e32ad331.reject-1.md`) (refitted to the changed line alone: its context moved with 7.557.00): the same rule broken, which the rewritten test now reports at its own assertion.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_access.py b/voc-datalake/lambda/shared/feature_boards_access.py
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -201,7 +201,7 @@
         raise NotFoundError(BOARD_NOT_FOUND)
     if not (public_read or public_write):
         raise ValidationError(NOT_ON_PUBLIC_BOARD, code=NOT_ON_PUBLIC_BOARD_CODE)
-    return scope_for(viewer, workspace, seeds=False,
+    return scope_for(viewer, None, seeds=False,  # voc-eval3 break
                      workspace_slug=request_header(event, BOARD_WORKSPACE_HEADER) or '')
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py F   [100%]
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:125: in test_another_workspaces_board_or_request_is_never_reached_through_a_slug
E   AssertionError: {'success': False, 'error': 'Board not found'}
E   assert (404, None) == (200, 'bramblewood roadmap')
E     
E     At index 0 diff: 404 != 200
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_another_workspaces_board_or_request_is_never_reached_through_a_slug
========================= 1 failed, 1 warning in 0.97s =========================
```

## Green

After `feature_boards_access.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

## Reasons

B's ids through A's slug, and A's through B's: the one 404, though each board admits anyone (each workspace's rows are its own); through B's slug B's open board answers. Real path: the engagement API through its handler (the boards' routes, shared/feature_boards_access.py and shared/workspace_routing.py's slug guard) over moto's tables with the cross-workspace suite's two seeded workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged by another evaluator on the helper's own patch; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test unchanged, its Break refitted (the same changed lines; their context moved). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.514.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval2: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
