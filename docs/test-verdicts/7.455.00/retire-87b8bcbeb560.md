---
item: 7.455.00
change: retire voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before
proposed_by: voc-mp-g
reviewer: voc-eval/248
sha: 7bbe541a2a70d25292f1d425c61d7c692f5636e2
tree: 4f6aa2cb36c470314b848f34248af0b4ae202b96
---

## Reasons

F3 (a) lifted the refusal it pinned. Now covered by 7.557.00's test_feature_boards_workspace_routes.py::test_a_member_and_a_viewer_file_and_plus_one_in_a_workspace_stored_and_enriched_there (a member and a viewer file and +1 in A, archived and enriched there, the deployment's boards untouched) and the cross-workspace suite's two filing routes (201 in A); 7.455.00 keeps test_promote_is_refused_in_default_whose_requests_are_its_own
