---
item: 7.521.00
change: kind feature -> fix
proposed_by: voc-mp-h
reviewer: voc-eval/248
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
---

## Reasons

A fix of the copy steps' row page (a correctness fix found in 7.503.00's review): a page renewed its hold only after copying an object inline, so a plain page run past the lock's stale window wrote its items and checkpoint under another holder. Its new regression tests (registered) are red against migrate_copy.py as it was before this release; the kept old case (test_a_hold_lost_after_the_first_object_a_rerun_finds_already_stops_the_page_there) holds the unchanged behaviour and passes on both.

Agreed. Read against 67119694e: it fixes a correctness bug 7.503.00's review found (a row page renewed its hold only after copying an object inline, so a plain page run past the stale window wrote under another holder); its 7 accepted unit tests go red at their own assertion with the hold's early renewals reverted. So fix.
