---
item: 7.487.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_settings_the_deployment_no_longer_holds_stop_the_delta_and_are_kept
proposed_by: voc-mp-c/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.568.00 (the "mirror" decision, 2026-12-10 09:15) deletes a credential the deployment cleared from default while default's copy is the migration's own, so the stop this test pinned is gone by design; its scenario with the new outcome is test_a_plugins_settings_the_deployment_cleared_are_deleted_from_default (test_migrate_copy_delta_mirror.py).
