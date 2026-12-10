---
item: 7.487.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_settings_a_delta_first_copied_and_the_deployment_then_cleared_stop_a_later_delta
proposed_by: voc-mp-c/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.568.00 (the "mirror" decision, 2026-12-10 09:15) deletes a credential the deployment cleared from default while default's copy is the migration's own, so the stop this test pinned is gone by design; its scenario with the new outcome is test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta (test_migrate_copy_delta_mirror.py).
