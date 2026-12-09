---
item: 7.521.00
change: kind feature -> fix
proposed_by: voc-mp-h
reviewer: 
sha: 
tree: 
---

## Reasons

A fix of the copy steps' row page (a correctness fix found in 7.503.00's review): a page renewed its hold only after copying an object inline, so a plain page run past the lock's stale window wrote its items and checkpoint under another holder. Its new regression tests (registered) are red against migrate_copy.py as it was before this release; the kept old case (test_a_hold_lost_after_the_first_object_a_rerun_finds_already_stops_the_page_there) holds the unchanged behaviour and passes on both.
