---
item: 7.520.00
change: retire voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_a_copied_supports_rekey_keeps_no_marker_holding_its_old_id
proposed_by: voc-mp-g/author
reviewer: voc-eval3/1
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
---

## Reasons

7.535.00's shared key replaces 7.520.00's D5 fix on purpose: the re-key no longer drops migrated_from but points its sk at the new contentless key, so the rule is now that no marker names the old support id. It is held by test_a_copied_supports_rekey_points_its_marker_at_the_new_key, registered under 7.520.00, and by 7.535.00's test_defaults_rekeyed_copy_names_the_new_key_and_never_the_old_id.

Agreed (voc-eval3/1). Read against b00a9ee68 (tree 529f652d): 7.535.00's shared key rewrites a copied +1's migrated_from to its new key instead of dropping it (jobs/retention/boards_rekey.py _copy_marker), so the retired rule is replaced on purpose by "no marker names the old id". Its successors, test_a_copied_supports_rekey_points_its_marker_at_the_new_key (7.520.00) and test_defaults_rekeyed_copy_names_the_new_key_and_never_the_old_id (7.535.00), are red at their own assertion on a break that keeps the old id in the marker.
