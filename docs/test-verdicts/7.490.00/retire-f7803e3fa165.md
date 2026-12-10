---
item: 7.490.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_first_attempts_put_the_deployment_then_dropped_stops_as_gone_never_as_another_writers[plugin]
proposed_by: voc-mp-c/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.568.00 (the "mirror" decision, 2026-12-10 09:15) deletes a credential the deployment cleared from default while default's copy is the migration's own, so the stop this test pinned is gone by design; its scenario with the new outcome is test_a_first_attempts_put_the_deployment_then_dropped_whole_is_deleted_never_another_writers (test_migrate_copy_delta_mirror.py).
