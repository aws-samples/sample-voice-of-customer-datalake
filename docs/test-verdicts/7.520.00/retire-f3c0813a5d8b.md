---
item: 7.520.00
change: retire voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_a_copied_supports_rekey_keeps_no_marker_holding_its_old_id
proposed_by: voc-mp-g/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.535.00's shared key replaces 7.520.00's D5 fix on purpose: the re-key no longer drops migrated_from but points its sk at the new contentless key, so the rule is now that no marker names the old support id. It is held by test_a_copied_supports_rekey_points_its_marker_at_the_new_key, registered under 7.520.00, and by 7.535.00's test_defaults_rekeyed_copy_names_the_new_key_and_never_the_old_id.
