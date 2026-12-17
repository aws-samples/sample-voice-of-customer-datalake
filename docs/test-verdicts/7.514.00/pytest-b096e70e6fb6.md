---
item: 7.514.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_promote_refuses_the_public_header_as_it_refuses_the_member_one
digest: b0f1980807963ce78a727f594938c12f3e87aa011c06ccbaaecbd96ec8d4de30
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 1745a8fdfcb99795c833856f5bb036d979acc1d7
tree: 091c182ff00887fee02750d2e6244799a5db9e7d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_promote_refuses_the_public_header_as_it_refuses_the_member_one
```

## Break

In `voc-datalake/lambda/shared/feature_boards_access.py`, `if names_a_workspace(event) or names_a_board_page(event):` became `if names_a_workspace(event):  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte. (Refitted at train 47's last records, 7bbe541a2: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -248,5 +248,5 @@
     not, reads the same 400, which says nothing of the workspace, and the route stays pending in the cross-workspace
     suite (it resolves none) until B2b-4 moves it. A public board page's ``X-Board-Workspace`` names one too
     (7.514.00), so it gets the same 400, never the deployment's Promote."""
-    if names_a_workspace(event) or names_a_board_page(event):
+    if names_a_workspace(event):  # voc-eval3 break
         raise ValidationError(NOT_IN_WORKSPACE_YET, code=NOT_PER_WORKSPACE_YET_CODE)
```

## Red

```
_____ test_promote_refuses_the_public_header_as_it_refuses_the_member_one ______
<scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:301: in test_promote_refuses_the_public_header_as_it_refuses_the_member_one
    assert (status, body['error']) == (400, NOT_IN_WORKSPACE_YET)
E   assert (500, 'Could ...lease retry.') == (400, "Promot...articipants.")
E     
E     At index 0 diff: 500 != 400
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_promote_refuses_the_public_header_as_it_refuses_the_member_one
============================== 1 failed in 1.99s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_promote_refuses_the_public_header_as_it_refuses_the_member_one
============================== 1 passed in 2.17s ===============================
```

```
============================== 1 passed in 2.28s ===============================
```

```
============================== 1 passed in 1.93s ===============================
```

## Reasons

Promote still acts only on the deployment's requests: the public header is its 400 (the one a member header to default gets), never the deployment's run, for the deployment's admin too. Real path: the engagement API through its handler (the boards' routes, shared/feature_boards_access.py and shared/workspace_routing.py's slug guard) over moto's tables with the cross-workspace suite's two seeded workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged by another evaluator on the helper's own patch; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.514.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.514.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
