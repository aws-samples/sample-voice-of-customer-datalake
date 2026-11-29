---
item: 7.172.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/73
sha: a5c3253c3
tree: b5fb145a15864d9d0768d5e310b2741ef82dba13
---

## Reasons

A bug fix (no new route, write or resource): the prioritization page offered the board admin's controls (the scoring setup's editor, a row's delete) by the deployment's Cognito admins group, while both routes use _require_board_admin, a two-path gate (the admins group on the deployment's board, only the workspace's admin role on a workspace's): a workspace admin outside the group got neither, and an admins member who does not administer the workspace got both, each answering 403. The board's read now answers board_admin from the routes' own gate (is_board_admin runs _require_board_admin) and the page follows it. Its regression tests in test_board_routes_workspace.py (the flag equals the setup save's verdict for five callers, and the row delete's for four, on both boards) fail on the code before it (no such field), as do Prioritization.boardAdmin.test.tsx and ScoringSetup.test.tsx's new cases.
