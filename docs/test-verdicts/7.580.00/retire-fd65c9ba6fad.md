---
item: 7.580.00
change: retire voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_the_bucket_copy_is_held_until_its_erasure_is_answered
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

7.589.00 (the engineering bucket's erasure, part B) lifted M2's engineering-objects hold: its step is now gated on erasure_reach, as the rows' steps are. This test pinned the hold, which no longer exists, and is gone from its file; the tie's new rule is pinned by test_the_bucket_copy_waits_for_the_erasures_reach_as_the_rows_do, registered under 7.589.00, and the copy's gate by part B's own tests.

Reviewed and agreed by voc-eval2/1 at train 58 (ad1817090, tree 87e705c5). The test is gone from test_migrate_default_engineering_tie.py: 7.589.00 lifted the engineering objects' hold it pinned. Its place is taken by `test_the_bucket_copy_waits_for_the_erasures_reach_as_the_rows_do` (the bucket copy waits for the erasure's reach, as the rows do), in the file and registered under 7.589.00, judged there.
