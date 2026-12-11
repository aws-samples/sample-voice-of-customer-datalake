---
item: 7.514.00
change: retire voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_every_write_from_a_public_board_page_is_refused_until_f3_and_changes_nothing[own-request-edit]
proposed_by: voc-mp-g
reviewer: voc-eval/248
sha: 7bbe541a2a70d25292f1d425c61d7c692f5636e2
tree: 4f6aa2cb36c470314b848f34248af0b4ae202b96
---

## Reasons

F3 (a) lifted the refusal it pinned. Now covered by 7.557.00's test_feature_boards_public_workspace.py::test_the_reporter_edits_and_removes_her_own_on_the_public_page (the reporter edits her own request there; another visitor gets 403) and test_no_admin_write_is_made_from_a_public_board_page_and_it_changes_nothing (every admin write a 400, no row changed); 7.514.00 keeps test_promote_refuses_the_public_header_as_it_refuses_the_member_one and its read tests
