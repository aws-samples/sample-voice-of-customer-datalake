---
item: 7.477.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_there_without_the_sources_date_stops_the_family_and_is_kept[unstamped]
proposed_by: voc-mp-h/author
reviewer: voc-eval3/1
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: 5f4804ab825faa83421cbbd97a6b4482f40a01e1
---

## Reasons

7.485.00 (voc-mp-h's 7.511.01, voc-eval2's 7.509.00 pre-judge nit: the registry takes one case per test) splits this parametrized test into three named tests with the same checks over one helper: test_a_copy_made_before_the_stamp_stops_the_family_by_its_own_name_and_is_kept (this case, its entry --replace'd), test_a_copy_stamped_with_another_date_is_never_taken_for_the_migrations and test_a_copy_of_other_bytes_without_a_stamp_is_never_taken_for_an_earlier_copy. This node, accepted at train 31, no longer exists. Proposed by voc-lead at train 32's carry, under voc-mp-h's author session.
