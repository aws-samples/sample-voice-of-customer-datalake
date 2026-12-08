---
item: 7.388.00
change: retire voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_radars_filter_ignores_the_copy
proposed_by: voc-mp-g/author
reviewer: 
sha: 
tree: 
---

## Reasons

The test pinned 'M2 copies no Radar review: the deployment's Radar filter is as it was'. M2's radar-reviews step (working 7.435.00) now copies the deployment's Radar reviews into the migrating default, so an erasure that stays the deployment's must reach those copies (TENETS.md D5, the tenets review's violation). The behaviour it pinned is gone on purpose; test_radars_filter_takes_defaults_copied_reviews_with_a_copy and test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_radar_reviews (registered under 7.435.00) pin the new one.
