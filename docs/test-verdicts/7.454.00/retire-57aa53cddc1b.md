---
item: 7.454.00
change: retire voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspace_person_holding_a_token_is_still_refused
proposed_by: voc-mp-b/author
reviewer: voc-eval/248
sha: 698db5706
tree: 24e83fc53cad32a17c126eb4da1c7d847a208ec9
---

## Reasons

7.480.00 (voc-mp-b's 7.483.00) deleted this test on purpose: a workspace person holding a token is no longer refused by the erasure, the token is released for that workspace only. The rule that replaces it is pinned by test_a_workspace_persons_erasure_never_releases_a_token_naming_another_scope, registered under 7.454.00. Proposed by voc-lead at train 31's carry, under voc-mp-b's author session.

Agreed. 7.480.00 (4347a4e30) made the participants' tokens per workspace: `_erase_workspace` (participants_erasure.py) no longer refuses a person holding tokens and releases them, only those naming the workspace, and the retired test was deleted with that refusal. The rule that replaces it is pinned by test_a_workspace_persons_erasure_never_releases_a_token_naming_another_scope, accepted (voc-eval3/1), red at its own assertion on a break of that rule.
