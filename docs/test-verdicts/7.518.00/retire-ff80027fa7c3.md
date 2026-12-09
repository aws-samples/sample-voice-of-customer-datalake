---
item: 7.518.00
change: retire voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_no_longer_migrating
proposed_by: voc-mp-j/author
reviewer: 
sha: 
tree: 
---

## Reasons

Renamed by 7.527.00 to test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_already_discarded, registered under 7.518.00: a rerun after a discard now reads already_discarded before not_migrating, so the second apply is refused by that name. The rule (a second apply of the same review is refused, nothing written) is unchanged.
