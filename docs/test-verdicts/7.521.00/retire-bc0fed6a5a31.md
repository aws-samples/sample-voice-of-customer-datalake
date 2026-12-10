---
item: 7.521.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py::test_a_hold_taken_while_the_page_writes_leaves_its_checkpoint_unwritten
proposed_by: voc-mp-h/author
reviewer: voc-eval/248
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
---

## Reasons

Renamed by 7.532.00 to test_a_hold_taken_while_the_page_writes_still_puts_its_item_and_leaves_its_checkpoint_unwritten, registered under 7.521.00 and accepted: the new name says what the test asserts (the item is put after the takeover too, only the checkpoint stays unwritten). The rule is unchanged.

Agreed. At b00a9ee68 the old name is gone from the file and the new one holds the same test, its name now saying that the item is still put after the takeover; the rule is pinned by test_a_hold_taken_while_the_page_writes_still_puts_its_item_and_leaves_its_checkpoint_unwritten, accepted under 7.521.00 (voc-eval/248), red at its own assertion with the page's renewal before its checkpoint reverted.
