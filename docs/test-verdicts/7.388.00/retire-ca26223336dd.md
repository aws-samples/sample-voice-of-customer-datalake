---
item: 7.388.00
change: retire voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_radars_filter_ignores_the_copy
proposed_by: voc-mp-g/author
reviewer: voc-eval/248
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
---

## Reasons

The test pinned 'M2 copies no Radar review: the deployment's Radar filter is as it was'. M2's radar-reviews step (working 7.435.00) now copies the deployment's Radar reviews into the migrating default, so an erasure that stays the deployment's must reach those copies (TENETS.md D5, the tenets review's violation). The behaviour it pinned is gone on purpose; test_radars_filter_takes_defaults_copied_reviews_with_a_copy and test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_radar_reviews (registered under 7.435.00) pin the new one.

Agreed. The test pinned that M2 copies no Radar review; M2's radar-reviews step (7.435.00) now copies them on purpose, so the behaviour it held is gone, and an erasure that stays the deployment's must reach the copies (TENETS.md D5). The new behaviour is pinned by 7.435.00's test_radars_filter_takes_defaults_copied_reviews_with_a_copy and test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_radar_reviews, both registered there.
