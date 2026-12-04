---
item: 7.126.00
change: retire voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_prototypes_delete_is_refused_in_a_workspace_by_name_and_deletes_nothing
proposed_by: voc-mp-g/author
reviewer: voc-eval/224
sha: dd26f0997
tree: 7074298da0ee89a685a12e7d67b30ccecf572f77
---

## Reasons

7.299.00 (3h-S7 part 2b) lifts the refusal this test pinned: a prototype's delete is now per workspace. Its place is taken by test_a_prototypes_delete_in_a_workspace_removes_its_row_and_its_own_object_only (registered for 7.299.00), which is red with the refusal put back (500) and with the HTML delete in the deployment's scope.

Agreed. The test is gone from test_deletes_workspace.py, and what it pinned is no longer the rule: since 7.299.00 a prototype's delete in a workspace removes that workspace's row and its own `ws/{ws}/` object, so a refusal by name would now be a bug. Its place is held by 7.299.00's registered test, which pins the delete's whole scope (the workspace's other prototype, and the deployment's row and object of the same ids, untouched; the delete's record naming the workspace). The entry was accepted and never rejected, so this record is more than the registry asks; it keeps the reason beside the item.
