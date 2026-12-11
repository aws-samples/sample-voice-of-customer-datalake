---
item: 7.551.00
change: retire voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_with_no_freeze_and_a_mark_a_write_naming_no_workspace_goes_on_and_the_mark_is_not_read
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/248
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
---

## Reasons

Slice B's first half (7.567.00, 9b39c653f) removed it: with no freeze the cache now reads the move state (FreezeCache._moved), which is what slice B is for, so a write naming no workspace with a mark no longer goes on unread. 7.551.00 stays covered by its other accepted tests, and the new rule by 7.567.00's move-state tests.
