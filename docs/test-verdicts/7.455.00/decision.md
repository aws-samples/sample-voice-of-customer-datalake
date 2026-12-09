---
item: 7.455.00
change: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_workspaces_board_has_no_share_link_the_deployments_has: no test test_a_workspaces_board_has_no_share_link_the_deployments_has in voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py
proposed_by: voc-mp-g/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.515.00 gives a workspace's board its own public page, /board/{workspace slug}/{board slug}, so the rule this test held (a workspace's board has no share link, B3 to come) is replaced on purpose: the test is rewritten as test_a_workspaces_board_shares_its_own_public_page_the_deployments_its_own, which holds the new links (registered under 7.515.00); the deployment's link is checked as before.
