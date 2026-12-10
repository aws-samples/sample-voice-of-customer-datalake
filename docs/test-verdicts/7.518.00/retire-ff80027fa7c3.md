---
item: 7.518.00
change: retire voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_no_longer_migrating
proposed_by: voc-mp-j/author
reviewer: voc-eval/248
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
---

## Reasons

Renamed by 7.527.00 to test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_already_discarded, registered under 7.518.00: a rerun after a discard now reads already_discarded before not_migrating, so the second apply is refused by that name. The rule (a second apply of the same review is refused, nothing written) is unchanged.

Agreed. 7.527.00 (ecf475a6b) reads already_discarded before not_migrating, so a second apply of the same review is refused by that name; the retired test, which named not_migrating, is gone from the file. The rule is pinned by test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_already_discarded, accepted under 7.518.00 (voc-eval/248), red at its own assertion on a break of the refusal it pins (the refusal naming no job status).
