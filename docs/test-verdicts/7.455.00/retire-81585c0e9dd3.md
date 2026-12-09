---
item: 7.455.00
change: retire voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_insights_and_search_are_refused_in_a_workspace_and_answer_outside[insights]
proposed_by: voc-mp-g/author
reviewer: 
sha: 
tree: 
---

## Reasons

B2b-1 (7.492.00) opens a board's insights and the search in the request's workspace, so the refusal this test pinned is gone; its successor is 7.492.00's test_insights_and_search_in_a_workspace_read_its_own_requests (and test_a_board_only_a_workspace_has_is_searched_there_and_unknown_outside).
