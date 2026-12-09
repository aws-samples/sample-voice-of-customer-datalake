---
item: 7.454.00
change: retire voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspace_ask_naming_a_token_refuses_its_delete_before_anything_goes
proposed_by: voc-mp-b/author
reviewer: voc-eval/248
sha: 698db5706
tree: 24e83fc53cad32a17c126eb4da1c7d847a208ec9
---

## Reasons

7.480.00 (voc-mp-b's 7.483.00, the participants' tokens get their workspace form) deleted this test on purpose: a workspace ask naming a token is no longer refused, it is deleted whole with its token (release_token's condition keeps the release to the workspace's own). The rule that replaces it is pinned by test_a_workspace_ask_naming_a_token_is_deleted_whole_with_it, registered under 7.454.00. Proposed by voc-lead at train 31's carry, under voc-mp-b's author session.

Agreed. 7.480.00 (4347a4e30) made the participants' tokens per workspace: `delete_ask` no longer refuses a workspace ask naming a token (NotPerWorkspaceError is gone from participants_asks.py) and releases each token through `release_token` instead, and the retired test was deleted with that refusal. The rule that replaces it is pinned by test_a_workspace_ask_naming_a_token_is_deleted_whole_with_it, accepted (voc-eval3/1), red at its own assertion on a break of that rule.
