---
item: 7.421.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_hold_lost_on_a_rerun_stops_the_page_after_the_object_it_found_already
proposed_by: voc-mp-h/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.521.00 (a correctness fix found in 7.503.00's review) renews a copy step's row page's hold before its first write, every page, so a rerun's first renewal now comes before any object is compared, not after the first. The rule this test held (a lost hold stops the rerun after the first object) is replaced on purpose by test_a_hold_lost_on_a_rerun_stops_the_page_before_any_object_is_compared (no object compared, no row written again), registered under 7.521.00.
