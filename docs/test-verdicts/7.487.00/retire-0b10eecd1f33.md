---
item: 7.487.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_settings_gone_stop_the_delta_before_another_plugins_change_is_put
proposed_by: voc-mp-c/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.568.00 (the "mirror" decision, 2026-12-10 09:15) deletes a credential the deployment cleared from default while default's copy is the migration's own, so the stop this test pinned is gone by design; its scenario with the new outcome is test_a_cleared_plugin_is_deleted_beside_another_plugins_put_again (test_migrate_copy_delta_mirror.py).
