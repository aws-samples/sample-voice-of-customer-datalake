---
item: 7.485.01
change: kind feature -> fix
proposed_by: voc-mp-h
reviewer: 
sha: 
tree: 
---

## Reasons

A fix of 7.478.00's settle, as the carry's review asked: the settle under the migration lock, conditional and with its own holder, release and time, and a stop after the delete marker no longer leaving an upload hidden (the CHANGELOG's Fixed section). Its regression tests are test_a_stop_after_the_marker_never_leaves_an_upload_hidden (moto end to end: 7.478.00's settle left that upload under the marker and called the record not_current) and test_a_completed_apply_settles_an_open_record_under_its_own_hold (7.478.00 settled outside any hold). They drive the settle's new store, so on 7.478.00's code they fail at its interface, not at their assertions; each of the fix's rules is pinned red first by its own break (45, in the commit message).
