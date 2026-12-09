---
item: 7.455.00
change: retire voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_insights_and_search_are_refused_in_a_workspace_and_answer_outside[insights]
proposed_by: voc-mp-g/author
reviewer: voc-eval/248
sha: 418943abe
tree: f3ee30ba10b1e049c94ba42b1178cd2fe9b64d9b
---

## Reasons

B2b-1 (7.492.00) opens a board's insights and the search in the request's workspace, so the refusal this test pinned is gone; its successor is 7.492.00's test_insights_and_search_in_a_workspace_read_its_own_requests (and test_a_board_only_a_workspace_has_is_searched_there_and_unknown_outside).

Agreed. Read against 47a35cfaa: B2b-1 (7.492.00) opens a board's Insights and the search in the request's workspace, so the refusal the retired case pinned is gone on purpose. Its successor, test_insights_and_search_in_a_workspace_read_its_own_requests, is accepted (voc-eval/248), red at its own assertion on a break of the new rule.
