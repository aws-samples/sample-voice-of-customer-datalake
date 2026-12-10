---
item: 7.489.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_a_key_the_deployment_removed_stops_the_delta_and_is_kept
proposed_by: voc-mp-c/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.568.00 (the "mirror" decision, 2026-12-10 09:15) deletes a credential the deployment cleared from default while default's copy is the migration's own, so the stop this test pinned is gone by design; its scenario with the new outcome is test_a_key_the_deployment_removed_is_deleted_from_default (test_migrate_copy_delta_mirror.py).
